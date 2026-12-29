"""Bounded per-task path memory for an agent loop that already calls ctxslim.
Only observations are inputs. The next action and benchmark probes are unavailable.
"""
from collections import OrderedDict
import re

# Relative paths, optionally rooted at /testbed. Ignore host-absolute paths,
# dot-dot escapes and non-filenames. The order of observations matters.
PATH = re.compile(r'(?<![\w./-])(?:/testbed/|\./)?((?:[\w.-]+/)+[\w.-]+\.[A-Za-z][\w-]{0,9})(?![\w./-])')
GROUP = re.compile(r'^((?:\./)?[\w./-]+/) \(\d+\): (.+)$', re.M)

def extract(text):
    for p in PATH.findall(text):
        if not set(p.split('/')) & {'.','..'}:
            yield p

def visible(text):
    """Recognize both literal paths and ctxslim's directory/name grouping."""
    out = set(extract(text))
    for d, names in GROUP.findall(text):
        for name in names.split():
            if not name.startswith('…'):
                out.update(extract(d+name))
    return out

class PathMemory:
    """One instance per task. No disk writes or model calls."""
    def __init__(self, capacity=256):
        if capacity < 1:
            raise ValueError('capacity must be positive')
        self.capacity=capacity
        self.cache=OrderedDict()

    def observe(self, output):
        # Touch an item at most once per tool call, so long repeated logs
        # do not outweigh independent mentions in different calls.
        for p in dict.fromkeys(extract(output)):
            self.cache[p]=1+self.cache.pop(p,0)
            if len(self.cache)>self.capacity:
                self.cache.popitem(last=False)

    def recall(self, context, k=8, mode='frequency'):
        if k<0 or mode not in ('frequency','recent'):
            raise ValueError('invalid memory settings')
        seen=visible(context)
        choices=[p for p in reversed(self.cache) if p not in seen]
        if mode=='frequency':
            choices.sort(key=lambda p:-self.cache[p])
        return choices[:k]

    def supplement(self, context, k=8, mode='frequency'):
        paths=self.recall(context,k,mode)
        return ('[Historical file paths; verify before use]\n'+'\n'.join(paths)) if paths else ''

class Context:
    """Harness adapter. Pass original text and the actual hook output after each tool call.
    Render once at the next decision. Never share an instance across agents or sessions.
    """
    def __init__(self, window=2, k=8, mode='frequency'):
        from collections import deque
        if window is not None and window<1:
            raise ValueError('window must be positive or None')
        self.recent=deque(maxlen=window)
        self.memory=PathMemory()
        self.k,self.mode=k,mode
    def push(self, original, delivered):
        self.memory.observe(original)
        self.recent.append(delivered)
    def render(self):
        context='\n'.join(self.recent)
        extra=self.memory.supplement(context,self.k,self.mode) if self.k else ''
        return context+('\n'+extra if extra else '')

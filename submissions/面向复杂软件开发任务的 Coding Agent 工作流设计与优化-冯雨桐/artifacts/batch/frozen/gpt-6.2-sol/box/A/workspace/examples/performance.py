"""Measure creation, lookup, serialization, and peak Python allocation."""

import timeit
import tracemalloc

from box import Box


def benchmark(repeats=5_000):
    data = {'user': {'name': 'admin', 'settings': {'theme': 'dark'}}}
    box = Box(data)
    operations = {
        'creation': lambda: Box(data),
        'attribute lookup': lambda: box.user.name,
        'JSON output': box.to_json,
    }
    return {name: timeit.timeit(operation, number=repeats) / repeats for name, operation in operations.items()}


def peak_allocation(count=1_000):
    tracemalloc.start()
    try:
        boxes = [Box({'id': index, 'data': {'level': 1}}) for index in range(count)]
        _, peak = tracemalloc.get_traced_memory()
        return len(boxes), peak
    finally:
        tracemalloc.stop()


def optimization_suggestions(config):
    for option in ('conversion_box', 'camel_killer_box', 'default_box', 'box_dots'):
        if config.get(option):
            yield f'Disable {option} when that behavior is unnecessary.'


if __name__ == '__main__':
    for operation, seconds in benchmark().items():
        print(f'{operation:>18} {seconds * 1_000_000:8.2f} us per call')
    count, peak = peak_allocation()
    print(f'Peak allocation for {count} boxes was {peak:,} bytes.')

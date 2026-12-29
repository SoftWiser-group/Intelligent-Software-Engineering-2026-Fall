from ctxslim.path_memory import Context,PathMemory,visible

def test_memory_eviction():
    m=PathMemory(2)
    m.observe('pkg/a.py pkg/b.py pkg/a.py')
    m.observe('pkg/a.py pkg/c.py')
    assert m.recall('')==['pkg/a.py','pkg/c.py']
    assert m.recall('',mode='recent')==['pkg/c.py','pkg/a.py']

def test_normalized_and_unique():
    m=PathMemory()
    m.observe('/testbed/code/one.py ./code/one.py code/one.py')
    assert m.cache=={'code/one.py':1}
    assert m.recall('code/ (1): one.py')==[]
    assert m.recall('/testbed/code/one.py')==[]

def test_distinct_directories():
    m=PathMemory()
    m.observe('x/one.py y/one.py')
    assert m.recall('y/one.py')==['x/one.py']

def test_capacity_and_isolation():
    first=Context(1,1)
    first.push('x/a.py x/b.py','digest')
    first.push('new output','new output')
    assert 'x/b.py' in first.render() and 'x/a.py' not in first.render()
    assert Context(1,1).render()==''

def test_disable():
    ctx=Context(1,0)
    ctx.push('x/one.py','digest')
    ctx.push('data','data')
    assert ctx.render()=='data'

def test_no_disk_paths():
    assert not visible('/Users/demo/project/file.py ../outside/a.py /etc/x.cfg')

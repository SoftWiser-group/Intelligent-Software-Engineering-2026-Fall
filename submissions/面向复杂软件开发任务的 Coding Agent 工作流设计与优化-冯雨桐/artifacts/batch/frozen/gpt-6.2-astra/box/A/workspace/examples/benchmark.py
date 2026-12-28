"""Measure Box creation, lookup, serialization and peak allocations locally."""
import json
import timeit
import tracemalloc

from box import Box


def benchmark(count=5000, **options):
    data = {'user': {'name': 'admin', 'roles': ['editor']}}
    box = Box(data, **options)
    result = {name: timeit.timeit(callback, number=count)
              for name, callback in [('create_seconds', lambda: Box(data, **options)),
                                     ('lookup_seconds', lambda: box.user.name),
                                     ('serialize_seconds', box.to_json)]}
    tracemalloc.start()
    try:
        batch = [Box(data, **options) for _ in range(count)]
        result.update(objects=len(batch), peak_bytes=tracemalloc.get_traced_memory()[1])
    finally:
        tracemalloc.stop()
    return result


def get_optimization_suggestions(options):
    advice = {
        'default_box': 'Disable default_box when reads should never create values.',
        'camel_killer_box': 'Disable camel_killer_box when keys already use snake_case.',
        'conversion_box': 'Disable conversion_box when only exact keys are needed.',
        'box_dots': 'Set maxsize to cache parsed paths used repeatedly.',
    }
    return [message for key, message in advice.items() if options.get(key)]


if __name__ == '__main__':
    print(json.dumps(benchmark(), indent=2))
    for suggestion in get_optimization_suggestions(Box()._box_config):
        print(suggestion)

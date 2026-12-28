#!/usr/bin/env python
"""Build the HTML documentation from the reStructuredText sources.

Requires docutils>=0.18 (install with `pip install .[docs]`).
"""

import sys
from pathlib import Path


def main():
    try:
        from docutils.core import publish_file
    except ImportError:
        print('docutils is required to build the documentation '
              '(pip install .[docs])')
        return 1
    docs = Path(__file__).parent
    for source in ('main.rst', 'main.de.rst', 'changelog.rst'):
        target = docs / source.replace('.rst', '.html')
        print(f'Building {target.name} ...')
        publish_file(
            source_path=str(docs / source),
            destination_path=str(target),
            writer_name='html5',
            settings_overrides={
                'stylesheet_path': str(docs / 'doc.css'),
                'embed_stylesheet': True,
                'halt_level': 2,
            })
    return 0


if __name__ == '__main__':
    sys.exit(main())

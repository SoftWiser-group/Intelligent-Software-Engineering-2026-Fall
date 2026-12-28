"""Rebuild the HTML manuals with the docs extra installed."""
from pathlib import Path

from docutils.core import publish_file


def main():
    docs = Path(__file__).resolve().parent
    for source in docs.glob('*.rst'):
        publish_file(source_path=str(source), destination_path=str(source.with_suffix('.html')),
                     writer_name='html5', settings_overrides={
                         'stylesheet_path': None, 'stylesheet': 'doc.css',
                         'embed_stylesheet': False, 'output_encoding': 'utf-8',
                         'language_code': 'de' if source.stem.endswith('.de') else 'en',
                     })


if __name__ == '__main__':
    main()

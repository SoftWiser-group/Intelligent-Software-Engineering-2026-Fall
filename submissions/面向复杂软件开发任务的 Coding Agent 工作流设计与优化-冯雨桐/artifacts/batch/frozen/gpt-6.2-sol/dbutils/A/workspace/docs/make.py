"""Render the reStructuredText documentation with Docutils."""

from pathlib import Path


def main():
    try:
        from docutils.core import publish_file
    except ImportError as error:
        raise SystemExit('Install DBUtils[docs] to render the documentation.') from error
    root = Path(__file__).resolve().parent
    for source in sorted(root.glob('*.rst')):
        publish_file(source_path=str(source), destination_path=str(source.with_suffix('.html')),
                     writer_name='html5', settings_overrides={
                         'stylesheet_path': None, 'stylesheet': 'doc.css,docutils.css',
                         'embed_stylesheet': False, 'language_code': 'de' if '.de.' in source.name
                         else 'en',
                     })


if __name__ == '__main__':
    main()

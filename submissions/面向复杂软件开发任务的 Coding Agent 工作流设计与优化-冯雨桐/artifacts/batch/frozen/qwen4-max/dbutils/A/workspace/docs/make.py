"""Build the HTML documentation from the reStructuredText sources.

Uses docutils when it is installed (pip install docutils>=0.18);
otherwise falls back to a simple built-in converter so that the
documentation can always be regenerated.

Usage: python docs/make.py
"""

import html
import pathlib
import re

HERE = pathlib.Path(__file__).parent

SOURCES = ['main.rst', 'main.de.rst', 'changelog.rst']

TEMPLATE = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>{title}</title>
<link rel="stylesheet" href="docutils.css">
<link rel="stylesheet" href="doc.css">
</head>
<body>
<div class="document">
{body}
</div>
</body>
</html>
"""


def convert_with_docutils(source):
    """Convert reStructuredText to HTML using docutils."""
    from docutils.core import publish_parts

    parts = publish_parts(
        source.read_text(encoding='utf-8'),
        writer_name='html4css1',
        settings_overrides={'embed_stylesheet': False, 'report_level': 3},
    )
    return parts['title'] or source.stem, parts['html_body']


def convert_fallback(source):
    """Very simple reStructuredText to HTML fallback converter."""
    lines = source.read_text(encoding='utf-8').splitlines()
    out = []
    title = source.stem
    i = 0
    in_literal = False
    in_list = False
    while i < len(lines):
        line = lines[i]
        nxt = lines[i + 1] if i + 1 < len(lines) else ''
        if in_literal:
            if line.strip():
                out.append(html.escape(line))
            else:
                out.append('</pre>')
                in_literal = False
            i += 1
            continue
        if line.endswith('::') and not line.strip().startswith('..'):
            text = html.escape(line[:-1] or line)
            out.append(f'<p>{text}</p><pre>')
            in_literal = True
            i += 1
            continue
        if nxt and re.fullmatch(r'[=\-~^"]{3,}', nxt.strip()) and line.strip():
            level = 1 if nxt.strip()[0] == '=' else 2
            if level == 1 and title == source.stem:
                title = line.strip()
            out.append(f'<h{level}>{html.escape(line.strip())}</h{level}>')
            i += 2
            continue
        if line.startswith('* '):
            if not in_list:
                out.append('<ul>')
                in_list = True
            out.append(f'<li>{inline(line[2:])}</li>')
            i += 1
            continue
        if in_list:
            out.append('</ul>')
            in_list = False
        if line.startswith('.. ') or line.startswith('   ') and not line.strip():
            i += 1
            continue
        if line.startswith(':') and ':' in line[1:]:
            key, _, value = line[1:].partition(':')
            out.append(f'<p><b>{html.escape(key)}:</b>{inline(value)}</p>')
            i += 1
            continue
        if line.strip():
            out.append(f'<p>{inline(line)}</p>')
        i += 1
    if in_list:
        out.append('</ul>')
    if in_literal:
        out.append('</pre>')
    return title, '\n'.join(out)


def inline(text):
    """Escape HTML and convert ``literal`` markup."""
    text = html.escape(text)
    return re.sub(r'``(.+?)``', r'<code>\1</code>', text)


def main():
    """Convert all documentation sources to HTML."""
    try:
        import docutils  # noqa: F401
        convert = convert_with_docutils
    except ImportError:
        convert = convert_fallback
    for name in SOURCES:
        source = HERE / name
        title, body = convert(source)
        target = source.with_suffix('.html')
        lang = 'de' if '.de.' in name else 'en'
        target.write_text(
            TEMPLATE.format(lang=lang, title=html.escape(title), body=body),
            encoding='utf-8',
        )
        print(f'created {target.name}')


if __name__ == '__main__':
    main()

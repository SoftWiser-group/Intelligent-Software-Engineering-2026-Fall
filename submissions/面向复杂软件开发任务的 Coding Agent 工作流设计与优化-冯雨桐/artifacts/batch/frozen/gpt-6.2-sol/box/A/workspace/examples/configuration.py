"""Read configuration, merge defaults, and persist the result."""

from pathlib import Path
from tempfile import TemporaryDirectory

from box import Box, BoxList, ConfigBox, box_from_file


def main():
    defaults = {'db': {'host': 'localhost', 'port': 5432}}
    config = ConfigBox.from_env('APP_', environ={'APP_DB__PORT': '6432'}).with_defaults(defaults)
    config.validate({'db': {'host': str, 'port': int}})

    users = BoxList([{'name': 'admin', 'roles': ['owner']}])
    data = Box({'config': config, 'users': users}, box_dots=True)
    with TemporaryDirectory() as directory:
        path = Path(directory) / 'app.json'
        data.to_json(path, indent=2)
        restored = box_from_file(path, box_dots=True)
        print(restored['users[0].name'], restored.config.db.port)


if __name__ == '__main__':
    main()

"""Read a configuration, apply an environment overlay, then save it atomically."""
from pathlib import Path
from tempfile import TemporaryDirectory

from box import ConfigBox, box_from_file


def main():
    config = ConfigBox(db={'host': 'localhost', 'port': 5432}, box_recast={'port': int})
    config.update_from_env('APP_', environ={'APP_DB__PORT': '6432'})
    with TemporaryDirectory() as directory:
        path = Path(directory) / 'app.json'
        config.to_json(path, indent=2)
        loaded = box_from_file(path)
        print(f'{loaded.db.host}:{loaded.db.port}')


if __name__ == '__main__':
    main()

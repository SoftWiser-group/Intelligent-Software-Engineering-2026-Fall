"""Exercise nested configuration, file conversion, and merging."""

from pathlib import Path
from tempfile import TemporaryDirectory

from box import Box, BoxList, ConfigBox, box_from_file


def main():
    data = Box(user={"name": "admin", "roles": ["editor"]}, box_dots=True)
    assert data.user.name == data["user.name"] == "admin"
    data.merge_update({"user": {"roles": ["viewer"]}}, box_merge_lists="extend")

    defaults = ConfigBox(database={"enabled": "yes", "port": "5432"})
    assert defaults.database.bool("enabled")
    assert defaults.database.int("port") == 5432

    rows = BoxList([{"name": name} for name in data.user.roles])
    with TemporaryDirectory() as directory:
        filename = Path(directory) / "roles.jsonl"
        rows.to_json(filename, multiline=True)
        assert box_from_file(filename) == rows
        print(rows.to_csv(), end="")


if __name__ == "__main__":
    main()

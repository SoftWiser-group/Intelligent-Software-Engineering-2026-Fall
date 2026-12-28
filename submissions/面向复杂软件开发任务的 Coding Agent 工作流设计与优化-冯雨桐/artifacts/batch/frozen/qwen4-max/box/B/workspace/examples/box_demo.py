#!/usr/bin/env python3
"""Runnable demonstration of the box toolkit.

Run with:  python examples/box_demo.py
"""

import tempfile
from pathlib import Path

from box import Box, BoxList, ConfigBox, DDBox, SBox, box_from_file, box_from_string


def main():
    # 1. Dot notation access with recursive conversion
    data = Box({"user": {"name": "admin", "role": "admin"}})
    print("user name:", data.user.name)  # admin

    movie_box = Box({"Robin Hood: Men in Tights": {"imdb stars": 6.7, "length": 104}})
    print("rating:", movie_box.Robin_Hood_Men_in_Tights.imdb_stars)  # 6.7

    # 2. CamelCase conversion
    config = Box(camel_killer_box=True)
    config.userName = "admin"
    print("camel killed:", config["user_name"])

    # 3. Configuration management with ConfigBox
    cfg = ConfigBox(bb={"b1": "yes", "i0": "34", "f0": "5.5", "l0": "4,5,6,7,8"})
    print("bool:", cfg.bb.bool("b1"), "int:", cfg.bb.int("i0"))
    print("float:", cfg.bb.float("f0"), "list:", cfg.bb.list("l0"))
    print("default int:", cfg.bb.getint("Hello!", 5))

    dynamic = ConfigBox(default_box=True, default_box_attr=ConfigBox)
    dynamic.database.host = "localhost"
    dynamic.database.port = 5432
    print("dynamic config:", dynamic.to_dict())

    # 4. Dictionary merging
    box1 = Box(c=1, d={"sub": 1}, e=1)
    box2 = dict(d={"val": 2}, e=4)
    print("deep merge (+):", box1 + box2)
    print("override (|):", box1 | box2)
    print("subtract (-):", Box(a=1, b=2, c=3) - Box(b=2, c=3))

    # 5. Enhanced lists
    users = BoxList([{"name": "Alice", "role": "admin"}, {"name": "Bob", "role": "user"}])
    print("first user:", users[0].name, users[0].role)

    # 6. Variants
    print("SBox:", SBox({"inner": {"CamelCase": "Item"}}, camel_killer_box=True).inner.camel_case)
    print("DDBox recursive default:", isinstance(DDBox(a=1).missing.deeper, DDBox))

    # 7. File format conversion (round trips in a temp directory)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)
        data.to_json(target / "config.json", indent=2)
        data.to_yaml(target / "config.yaml", default_flow_style=False)
        data.to_toml(target / "config.toml")
        data.to_msgpack(target / "config.msgpack")
        print("from json file:", box_from_file(target / "config.json").user.name)
        print("from yaml file:", box_from_file(target / "config.yaml").user.role)
        print("from toml file:", box_from_file(target / "config.toml").user.name)
        print("from msgpack file:", box_from_file(target / "config.msgpack").user.name)
        print("from string:", box_from_string(data.to_json(), file_type="json").user.name)
        users.to_csv(target / "users.csv")
        print("from csv:", BoxList.from_csv(filename=target / "users.csv")[0].name)

    # 8. Frozen and dotted access
    frozen = Box({"a": 1}, frozen_box=True)
    print("frozen hash ok:", isinstance(hash(frozen), int))
    dotted = Box({"a": {"b": [{"c": 1}]}}, box_dots=True)
    print("dotted:", dotted["a.b[0].c"])


if __name__ == "__main__":
    main()

"""Example usage of the Box dictionary toolkit."""

from box import Box, BoxList, ConfigBox, DDBox, SBox, box_from_string


def main():
    movie_box = Box({"Robin Hood: Men in Tights": {"imdb stars": 6.7, "length": 104}})
    print(movie_box.Robin_Hood_Men_in_Tights.imdb_stars)

    data = Box({"user": {"name": "admin", "role": "admin"}})
    print(data.user.name)

    config = ConfigBox(
        bb={"b1": "yes", "i0": "34", "f0": "5.5", "l0": "4,5,6,7,8"},
        default_box=True,
        default_box_attr=ConfigBox,
    )
    print(config.bb.bool("b1"), config.bb.int("i0"), config.bb.list("l0"))

    users = BoxList([{"name": "Alice", "role": "admin"}, {"name": "Bob", "role": "user"}])
    print(users[0].name)

    left = Box(c=1, d={"sub": 1}, e=1)
    right = {"d": {"val": 2}, "e": 4}
    print((left + right).to_dict())

    shorthand = SBox({"inner": {"CamelCase": "Item"}}, camel_killer_box=True)
    print(shorthand.inner.camel_case)

    paired = DDBox(a=1, b=2)
    print(paired.key_of(2))

    loaded = box_from_string('{"user": {"name": "admin"}}', file_type="json")
    print(loaded.user.name)
    print(data.to_json(indent=2))


if __name__ == "__main__":
    main()

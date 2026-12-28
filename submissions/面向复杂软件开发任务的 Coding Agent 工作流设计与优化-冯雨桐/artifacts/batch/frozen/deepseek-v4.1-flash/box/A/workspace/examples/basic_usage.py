"""Small executable example for the Box toolkit."""

from box import Box, BoxList, ConfigBox

movie = Box({"Robin Hood: Men in Tights": {"imdb stars": 6.7}})
assert movie.Robin_Hood_Men_in_Tights.imdb_stars == 6.7

config = ConfigBox(port="5432")
assert config.int("port") == 5432

users = BoxList([{"name": "Alice"}, {"name": "Bob"}])
assert users[0].name == "Alice"

print(movie.to_json(indent=2))

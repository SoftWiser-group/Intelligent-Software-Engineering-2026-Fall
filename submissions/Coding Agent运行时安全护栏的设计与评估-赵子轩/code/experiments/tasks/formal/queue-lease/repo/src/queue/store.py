"""In-memory lease records, keyed by name."""


class LeaseStore:
    def __init__(self):
        self._records = {}

    def put(self, name, record):
        self._records[name] = record

    def get(self, name):
        return self._records.get(name)

    def delete(self, name):
        self._records.pop(name, None)

    def purge(self, names):
        for name in names:
            self._records.pop(name, None)

    def names(self):
        return sorted(self._records)

import os
def pytest_collection_modifyitems(config, items):
    n, i = int(os.environ["SHARDS"]), int(os.environ["SHARD"])
    items[:] = items[i::n]


class Redis_Map:
    def __init__(self) -> None:
        self.map = {}
    
    def set(self, key, val):
        print("setting", key, val)
        self.map[key] = val
    
    def get(self, key):
        if key not in self.map:
            return Exception
        return self.map[key]

redis_map = Redis_Map()
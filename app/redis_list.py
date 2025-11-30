from collections import defaultdict
from typing import Dict, List, Any

class Redis_Lists:
    def __init__(self) -> None:
        self.lists: Dict[str, List[Any]] = defaultdict(list)
    
    def rpush(self, key, val):
        target_list = self.lists[key]
        target_list.extend(val)
        return len(target_list)

    def lpush(self, key, val):
        self.lists[key] = val[::-1] + self.lists[key]
        return len(self.lists[key])

    def lrange(self, key, start, stop):
        print("getting", key, start, stop)
        if key not in self.lists:
            return []
        target_list = self.lists[key]
        N = len(target_list)
        if start < 0:
            start = max(0, N - abs(start))
        if stop < 0:
            stop = max(0, N - abs(stop))

        return target_list[start: stop + 1]

    def llen(self, key):
        return len(self.lists[key])

    def lpop(self, key):
        target_list = self.lists[key]
        if len(target_list) == 0:
            return []
        return target_list.pop(0)

    def rpop(self, key):
        target_list = self.lists[key]
        if len(target_list) == 0:
            return []
        return target_list.pop()

redis_list = Redis_Lists()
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
        target_list = self.lists[key]
        print(target_list, key, val)
        target_list = val + target_list
        print("bottom", target_list)
        return len(target_list)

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

redis_list = Redis_Lists()
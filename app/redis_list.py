from collections import defaultdict
from typing import Dict, List, Any

class Redis_Lists:
    def __init__(self) -> None:
        self.lists: Dict[str, List] = defaultdict(list)
    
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

    def lpop(self, key, num_to_remove) -> List:
        target_list = self.lists[key]
        print(key, type(num_to_remove))
        res = []
        num_to_remove = min(num_to_remove, len(target_list))
        print(key, num_to_remove)

        for _ in range(num_to_remove):
            res.append(target_list.pop(0))
        print("done")
        return res

    def rpop(self, key, num_to_remove) -> List:
        target_list = self.lists[key]
        res = []
        num_to_remove = min(num_to_remove, len(target_list))
        for _ in range(num_to_remove):
            res.append(target_list.pop())
        return res

redis_list = Redis_Lists()
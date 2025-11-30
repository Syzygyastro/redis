from collections import defaultdict
from typing import Dict, List, Any

class Redis_Lists:
    def __init__(self) -> None:
        self.lists: Dict[str, List[Any]] = defaultdict(list)
    
    def append(self, key, val):
        target_list = self.lists[key]
        target_list.extend(val)
        return len(target_list)

    def lrange(self, key, start, stop):
        print("getting", key, start, stop)
        if key not in self.lists:
            return []
        target_list = self.lists[key]
        N = len(target_list)
        print(N, start, stop)
        if start < 0:
            start = max(0, N - abs(start))
        if stop < 0:
            print("here")
            stop = max(0, N - abs(stop))
        stop += 1
        print(start, stop)

        return target_list[start: stop]

redis_list = Redis_Lists()
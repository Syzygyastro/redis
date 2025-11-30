from collections import defaultdict
from typing import Dict, List, Any

class Redis_Lists:
    def __init__(self) -> None:
        self.lists: Dict[str, List[Any]] = defaultdict(list)
    
    def append(self, key, val):
        target_list = self.lists[key]
        target_list.append(val)
        return len(target_list)

redis_list = Redis_Lists()
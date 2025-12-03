from datetime import datetime, timedelta
import time
from typing import Any, List, Optional, Tuple

from sortedcontainers import SortedDict


class Redis_Object:
    pass


class String_Object(Redis_Object):
    def __init__(self, val: str, ex: Optional[int] = None, px: Optional[int] = None) -> None:
        print("Creating Entry:", val, ex, px)
        self.val = val
        self.expiry = String_Object.get_expiry_date(datetime.now(), ex, px)
        print("Created Entry:", self.val, self.expiry)

    def is_expired(self) -> bool:
        print("checking expiry:", self.expiry, datetime.now())
        if self.expiry:
            return self.expiry < datetime.now()
        return False

    @staticmethod
    def get_expiry_date(current_date: datetime, ex: Optional[int], px: Optional[int]):
        print("Setting Expiry:", current_date, ex, px)
        if not (ex or px):
            return None
        if ex:
            print("ex", current_date + timedelta(seconds=ex))
            return current_date + timedelta(seconds=ex)
        if px:
            print("px", current_date + timedelta(milliseconds=px))
            return current_date + timedelta(milliseconds=px)


class List_Object(Redis_Object):
    def __init__(self, vals: Optional[List[str]] = None) -> None:
        self.list = list(vals or [])

    def rpush(self, vals: List[str]) -> int:
        self.list.extend(vals)
        return len(self.list)

    def lpush(self, vals: List[str]) -> int:
        self.list = vals[::-1] + self.list
        return len(self.list)

    def lrange(self, start: int, stop: int) -> List[str]:
        target_list = self.list
        N = len(target_list)
        if start < 0:
            start = max(0, N - abs(start))
        if stop < 0:
            stop = max(0, N - abs(stop))

        return target_list[start: stop + 1]

    def llen(self) -> int:
        return len(self.list)

    def lpop(self, num_to_remove: int) -> List[str]:
        res: List[str] = []
        num_to_remove = min(num_to_remove, len(self.list))
        for _ in range(num_to_remove):
            res.append(self.list.pop(0))
        return res

    def rpop(self, num_to_remove: int) -> List[str]:
        res: List[str] = []
        num_to_remove = min(num_to_remove, len(self.list))
        for _ in range(num_to_remove):
            res.append(self.list.pop())
        return res

    def blpop(self, expiry: float) -> Optional[str]:
        if expiry == 0:
            while not self.list:
                continue
            return self.list.pop(0)
        expiry_time = time.time() + expiry
        while not self.list and expiry_time > time.time():
            continue
        if expiry_time > time.time():
            return self.list.pop(0)
        return None


class Stream_Object(Redis_Object):
    def __init__(self) -> None:
        self.last_id: Optional[str] = None
        self.sorted_dict: SortedDict[Tuple[int, int], Tuple[str, List[Tuple[str, str]]]] = SortedDict()

    def add(self, stream_id: str, kv_pairs: List[Tuple[str, str]]) -> str:
        key = Stream_Object.parse_id(stream_id)
        self.sorted_dict[key] = (stream_id, kv_pairs)
        self.last_id = stream_id
        return stream_id

    def range(self, start: Tuple[int, int], end: Optional[Tuple[int, int]]=None) -> List[Tuple[str, List[Tuple[str, str]]]]:
        res: List[Tuple[str, List[Tuple[str, str]]]] = []
        print(self.sorted_dict)
        for key in self.sorted_dict.irange(start, end):
            print(key, self.sorted_dict[key])
            res.append(self.sorted_dict[key])
        return res

    @staticmethod
    def parse_id(stream_id: str) -> Tuple[int, int]:
        time_part, seq_part = stream_id.split("-")
        return int(time_part), int(seq_part)


def redis_type_of(value: Any) -> str:
    if isinstance(value, String_Object):
        return "string"
    if isinstance(value, List_Object):
        return "list"
    if isinstance(value, Stream_Object):
        return "stream"
    if value is None:
        return "none"

    type_map = {
        str: "string",
        int: "integer",
        list: "stream",
    }
    print(type_map.get(type(value), "none"))
    return type_map.get(type(value), "none")

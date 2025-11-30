
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional


class Entry:
    def __init__(self, val, ex=None, px=None) -> None:
        self.val = val
        self.expiry = Entry.get_expiry_date(datetime.now(), ex, px)
    
    def is_expired(self):
        if self.expiry:
            return self.expiry > datetime.now()
        return False

    @staticmethod
    def get_expiry_date(current_date, ex, px):
        if not ex or px:
            return None
        if ex:
            return current_date + timedelta(seconds=ex)
        if px:
            return current_date + timedelta(milliseconds=px)

class Redis_Map:
    def __init__(self) -> None:
        self.map: Dict[Any, Entry] = {}
    
    def set(self, key, val, ex=None, px=None):
        self.map[key] = Entry(val, ex, px)

    def get(self, key):
        if key not in self.map:
            return
        entry = self.map[key]
        if entry.is_expired():
            return
        return self.map[key].val

redis_map = Redis_Map()
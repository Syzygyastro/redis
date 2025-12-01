
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional


class Entry:
    def __init__(self, val, ex=None, px=None) -> None:
        print("Creating Entry:", val, ex, px)
        self.val = val
        self.expiry = Entry.get_expiry_date(datetime.now(), ex, px)
        print("Created Entry:", self.val, self.expiry)

    def is_expired(self):
        print("checking expiry:", self.expiry, datetime.now())
        if self.expiry:
            return self.expiry < datetime.now()
        return False

    @staticmethod
    def get_expiry_date(current_date, ex, px):
        print("Setting Expiry:", current_date, ex, px)
        if not (ex or px):
            return None
        if ex:
            print("ex", current_date + timedelta(seconds=ex))
            return current_date + timedelta(seconds=ex)
        if px:
            print("px", current_date + timedelta(milliseconds=px))
            return current_date + timedelta(milliseconds=px)

class Redis_Map:
    def __init__(self) -> None:
        self.map: Dict[Any, Entry] = {}
    
    def set(self, key, val, ex=None, px=None):
        print("setting:", key, val, ex, px)
        self.map[key] = Entry(val, ex, px)
        print("setting done", self.map[key])
    
    def xadd(self, key, kv_pairs):
        self.map[key] = Entry(kv_pairs)
        return key

    def get(self, key):
        print("getting", key)
        if key not in self.map:
            return
        print("entering", key)
        entry = self.map[key]
        if entry.is_expired():
            return
        return self.map[key].val

redis_map = Redis_Map()
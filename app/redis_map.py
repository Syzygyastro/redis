
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional


class Entry:
    def __init__(self, val, ex=None, px=None, stream_id=None, type="static") -> None:
        print("Creating Entry:", val, ex, px)
        self.val = val
        self.expiry = Entry.get_expiry_date(datetime.now(), ex, px)
        self.type = type
        self.stream_id = stream_id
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
        self.map[key] = Entry(val, ex=ex, px=px)
        print("setting done", self.map[key])
    
    def xadd(self, stream_key, stream_id, kv_pairs):
        time, seq = stream_id.split("-")
        print(time, seq)
        if stream_key in self.map:
            print(self.map, self.map[stream_key].val, self.map[stream_key].stream_id)
        if int(time) <= 0 and int(seq) <= 0:
            raise Exception("ERR The ID specified in XADD must be greater than 0-0") 
        
        if stream_key not in self.map:
            print("here")

            self.map[stream_key] = Entry(kv_pairs, stream_id=stream_id, type="stream")
            return stream_id
        else:
            last_entry = self.map[stream_key]
            if not last_entry.stream_id:
                raise Exception("ERR Key is not stream type") 
            last_time, last_seq = last_entry.stream_id.split("-")
            print("last_time, last_seq", last_time, last_seq, time, seq)
            if time > last_time or (time == last_time and seq > last_seq):
                print("inside")
                self.map[stream_key] = Entry(kv_pairs, stream_id=stream_id, type="stream")
                return stream_id
            else:
                raise Exception(f"ERR The ID specified in XADD is equal or smaller than the target stream top item")

    def get(self, key):
        print("getting", key)
        if key not in self.map:
            return
        print("entering", key)
        entry = self.map[key]
        if entry.is_expired():
            return
        return entry.val

    def type(self, key):
        print("getting type", key)
        if key not in self.map:
            return
        entry = self.map[key]
        return entry

redis_map = Redis_Map()
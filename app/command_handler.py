from itertools import batched
from typing import List
from .redis_map import redis_map
from .resp_parser import RESP_Encoder, RESP_Parser
from .redis_list import redis_list
from .redis_types import redis_type_of

class Command_Handler:
    @staticmethod
    def handle_command(conn, command, text):
        print("Handling Command:", command, text)
        match command.upper():
            case "ECHO":
                Command_Handler.handle_echo(conn, text)
            case "PING":
                Command_Handler.handle_ping(conn)
            case "SET":
                Command_Handler.handle_set(conn, text)
            case "GET":
                Command_Handler.handle_get(conn, text)
            case "RPUSH":
                Command_Handler.handle_rpush(conn, text)
            case "LRANGE":
                Command_Handler.handle_lrange(conn, text)
            case "LPUSH":
                Command_Handler.handle_lpush(conn, text)
            case "LLEN":
                Command_Handler.handle_llen(conn, text)
            case "LPOP":
                Command_Handler.handle_lpop(conn, text)
            case "RPOP":
                Command_Handler.handle_rpop(conn, text)
            case "BLPOP":
                Command_Handler.handle_blpop(conn, text)
            case "TYPE":
                Command_Handler.handle_type(conn, text)
            case "XADD":
                Command_Handler.handle_xadd(conn, text)

    @staticmethod
    def handle_set(conn, text):
        key, val, *expiry = text
        if not expiry:
            redis_map.set(key, val)
        else:
            expiry_unit, expiry_val = expiry
            if expiry_unit.upper() == "EX":
                redis_map.set(key, val, ex=int(expiry_val))
            elif expiry_unit.upper() == "PX":
                redis_map.set(key, val, px=int(expiry_val))
            else:
                print("Unit not identified")

        conn.sendall(RESP_Encoder.to_simple_string("OK"))

    @staticmethod
    def handle_get(conn, text):
        val = redis_map.get(*text)
        if not val:
            conn.sendall(RESP_Encoder.to_bulk_string(""))
            return
        conn.sendall(RESP_Encoder.to_bulk_string(val))

    @staticmethod
    def handle_echo(conn, text):
        conn.sendall(RESP_Encoder.to_bulk_string("".join(text)))

    @staticmethod
    def handle_ping(conn):
        conn.sendall(RESP_Encoder.to_simple_string("PONG"))

    @staticmethod
    def handle_rpush(conn, text):
        key, *val = text
        res = redis_list.rpush(key, val)
        conn.sendall(RESP_Encoder.to_int(res))

    @staticmethod
    def handle_lrange(conn, text):
        key, start, end = text
        print(key, start, end)
        res = redis_list.lrange(key, int(start), int(end))
        print("result:", res)
        if not res:
            conn.sendall(RESP_Encoder.to_array(res))
            return
        conn.sendall(RESP_Encoder.to_array(res))

    @staticmethod
    def handle_lpush(conn, text):
        key, *val = text
        res = redis_list.lpush(key, val)
        conn.sendall(RESP_Encoder.to_int(res))
    
    @staticmethod
    def handle_llen(conn, text):
        key = text[0]
        res = redis_list.llen(key)
        conn.sendall(RESP_Encoder.to_int(res))

    @staticmethod
    def handle_lpop(conn, text):
        key, *num_to_remove = text
        num_to_remove = int(num_to_remove[0]) if num_to_remove else 1
        res = redis_list.lpop(key, num_to_remove)
        if len(res) == 1:
            conn.sendall(RESP_Encoder.to_bulk_string(res[0]))  
        else:
            conn.sendall(RESP_Encoder.to_array(res))


    @staticmethod
    def handle_rpop(conn, text):
        key, *num_to_remove = text
        num_to_remove = int(num_to_remove[0]) if num_to_remove else 1
        res = redis_list.rpop(key, num_to_remove)
        if len(res) == 1:
            conn.sendall(RESP_Encoder.to_bulk_string(res[0]))  
        else:
            conn.sendall(RESP_Encoder.to_array(res))
    

    @staticmethod
    def handle_blpop(conn, text):
        '''
        blocking left pop: until either ele available or expiry reached. 
        -> 0 = indefinite blocking. n seconds.
        -> respond to earliest waiting client first if multiple blocked
        -> return null array *-1\r\n if expiry reached
        inp: [list_key, n seconds]
        out: [list_key, element]
        '''
        key, expiry = text
        res = redis_list.blpop(key, float(expiry))
        print(res)
        conn.sendall(RESP_Encoder.to_array(res))

    @staticmethod
    def handle_type(conn, key):
        entry = redis_map.type(key[0])
        print("hereerer", entry)
        if not entry:
            res = redis_type_of(entry)
        elif entry.type == "stream":
            res = "stream"
        else:
            res = redis_type_of(entry.val)
        conn.sendall(RESP_Encoder.to_simple_string(res))

    @staticmethod
    def handle_xadd(conn, text):
        stream_key, stream_id, *kv_pairs = text
        print(stream_key, stream_id, kv_pairs)
        try:
            res = redis_map.xadd(stream_key, stream_id, list(batched(kv_pairs, 2)))
            conn.sendall(RESP_Encoder.to_bulk_string(res))
        except Exception as e:
            print("Error caught in xadd:", e)
            conn.sendall(RESP_Encoder.to_error(e))
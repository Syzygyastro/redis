from itertools import batched

from app.redis_store import redis_store
from app.resp_parser import RESP_Encoder, RESP_Parser

class Command_Handler:

    META_COMMANDS = set(["MULTI", "EXEC"])

    def __init__(self) -> None:
        print("NEW INIT")
        self.in_transaction = False
        self.command_queue = []
        

    def handle_command(self, conn, command, text):
        print("Handling Command:", command, text, self.in_transaction, self.command_queue)
        if self.in_transaction:
            if command.upper() not in Command_Handler.META_COMMANDS:
                self.command_queue.append(command)
                conn.sendall(RESP_Encoder.to_simple_string("OK"))
            elif command.upper() == "EXEC":
                for command in self.command_queue:
                    Command_Handler.map_to_handler(conn, command, text)
                self.in_transaction = False
                print(RESP_Encoder.to_array([]))
                conn.sendall(RESP_Encoder.to_array([]))
            else:
                conn.sendall(RESP_Encoder.to_error("ERR MULTI already open"))
        else:
            if command.upper() == "MULTI":
                self.in_transaction = True
                self.command_queue = []
                conn.sendall(RESP_Encoder.to_simple_string("OK"))
            elif command.upper() == "EXEC":
                conn.sendall(RESP_Encoder.to_error("ERR EXEC without MULTI"))
            else:
                Command_Handler.map_to_handler(conn, command, text)
    
    @staticmethod
    def map_to_handler(conn, command, text):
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
            case "XRANGE":
                Command_Handler.handle_xrange(conn, text)
            case "XREAD":
                Command_Handler.handle_xread(conn, text)
            case "INCR":
                Command_Handler.handle_incr(conn, text)
            case "MULTI":
                Command_Handler.handle_multi(conn, text)
            case "EXEC":
                Command_Handler.handle_exec(conn, text)

    @staticmethod
    def handle_set(conn, text):
        key, val, *expiry = text
        if not expiry:
            redis_store.set(key, val)
        else:
            expiry_unit, expiry_val = expiry
            if expiry_unit.upper() == "EX":
                redis_store.set(key, val, ex=int(expiry_val))
            elif expiry_unit.upper() == "PX":
                redis_store.set(key, val, px=int(expiry_val))
            else:
                print("Unit not identified")

        conn.sendall(RESP_Encoder.to_simple_string("OK"))

    @staticmethod
    def handle_get(conn, text):
        entry = redis_store.get(*text)
        if not entry:
            conn.sendall(RESP_Encoder.to_bulk_string(""))
            return
        conn.sendall(RESP_Encoder.to_bulk_string(entry.val))

    @staticmethod
    def handle_echo(conn, text):
        conn.sendall(RESP_Encoder.to_bulk_string("".join(text)))

    @staticmethod
    def handle_ping(conn):
        conn.sendall(RESP_Encoder.to_simple_string("PONG"))

    @staticmethod
    def handle_rpush(conn, text):
        key, *val = text
        res = redis_store.rpush(key, val)
        conn.sendall(RESP_Encoder.to_int(res))

    @staticmethod
    def handle_lrange(conn, text):
        key, start, end = text
        print(key, start, end)
        res = redis_store.lrange(key, int(start), int(end))
        print("result:", res)
        if not res:
            conn.sendall(RESP_Encoder.to_array(res))
            return
        conn.sendall(RESP_Encoder.to_array(res))

    @staticmethod
    def handle_lpush(conn, text):
        key, *val = text
        res = redis_store.lpush(key, val)
        conn.sendall(RESP_Encoder.to_int(res))
    
    @staticmethod
    def handle_llen(conn, text):
        key = text[0]
        res = redis_store.llen(key)
        conn.sendall(RESP_Encoder.to_int(res))

    @staticmethod
    def handle_lpop(conn, text):
        key, *num_to_remove = text
        num_to_remove = int(num_to_remove[0]) if num_to_remove else 1
        res = redis_store.lpop(key, num_to_remove)
        if len(res) == 1:
            conn.sendall(RESP_Encoder.to_bulk_string(res[0]))  
        else:
            conn.sendall(RESP_Encoder.to_array(res))


    @staticmethod
    def handle_rpop(conn, text):
        key, *num_to_remove = text
        num_to_remove = int(num_to_remove[0]) if num_to_remove else 1
        res = redis_store.rpop(key, num_to_remove)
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
        res = redis_store.blpop(key, float(expiry))
        print(res)
        conn.sendall(RESP_Encoder.to_array(res))

    @staticmethod
    def handle_type(conn, key):
        res = redis_store.type(key[0])
        conn.sendall(RESP_Encoder.to_simple_string(res))

    @staticmethod
    def handle_xadd(conn, text):
        stream_key, stream_id, *kv_pairs = text
        print(stream_key, stream_id, kv_pairs)
        try:
            res = redis_store.xadd(stream_key, stream_id, list(batched(kv_pairs, 2)))
            conn.sendall(RESP_Encoder.to_bulk_string(res))
        except Exception as e:
            print("Error caught in xadd:", e)
            conn.sendall(RESP_Encoder.to_error(e))
    
    @staticmethod
    def handle_xrange(conn, text):
        stream_key, start_id, end_id = text
        print(stream_key, start_id, end_id)
        res = redis_store.xrange(stream_key, start_id, end_id)
        conn.sendall(RESP_Encoder.to_array(res))


    @staticmethod
    def handle_xread(conn, text):
        # BLOCK <milliseconds> STREAMS <key1><key2>...<id1><id2>...
        # STREAMS <key1><key2>...<id1><id2>...
        # id can be $ which means max id basically
        xread_type = text[0].upper()
        if xread_type == "BLOCK":
            _, expiry, _, *keys_ids = text
            N = len(keys_ids)
            keys = keys_ids[:N//2]
            ids = keys_ids[N//2:]
            print("Inside Block xread:", xread_type, keys, ids)
            res = redis_store.bulk_block_xread(keys, ids, int(expiry))
        else:
            _, *keys_ids = text
            N = len(keys_ids)
            keys = keys_ids[:N//2]
            ids = keys_ids[N//2:]
            print(xread_type, keys, ids)
            res = redis_store.bulk_xread(keys, ids)
        print("final res:", res)
        conn.sendall(RESP_Encoder.to_array(res))


    @staticmethod
    def handle_incr(conn, text):
        string_key = text[0]
        try:
            res = redis_store.incr(string_key)
            conn.sendall(RESP_Encoder.to_int(res))
        except Exception as e:
            conn.sendall(RESP_Encoder.to_error(e))
    
    @staticmethod
    def handle_multi(conn, text):
        conn.sendall(RESP_Encoder.to_simple_string("OK"))

    @staticmethod
    def handle_exec(conn, text):
        conn.sendall(RESP_Encoder.to_error("ERR EXEC without MULTI"))

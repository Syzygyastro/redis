from itertools import batched
from typing import Any, List, Optional
import base64

from app.redis_store import redis_store
from app.resp_parser import RESP_Encoder, RESP_Parser

from app.redis_state import Redis_State
from app.rdb import RDB_BASE64


class Command_Handler:
    META_COMMANDS = {"MULTI", "EXEC", "DISCARD"}
    WRITE_COMMANDS = {"SET", "DEL"}

    def __init__(self) -> None:
        self.in_transaction = False
        self.command_queue: List[tuple[str, List[str]]] = []

    def handle_command(self, conn, command: str, text: List[str]):
        print("Handling Command:", command, text, self.in_transaction, self.command_queue)

        if self.in_transaction:
            return self._handle_transaction(conn, command, text)

        if command.upper() == "MULTI":
            self.in_transaction = True
            self.command_queue = []
            conn.sendall(RESP_Encoder.to_simple_string("OK"))
            return

        if command.upper() == "EXEC":
            conn.sendall(RESP_Encoder.to_error("ERR EXEC without MULTI"))
            return

        if command.upper() == "DISCARD":
            conn.sendall(RESP_Encoder.to_error("ERR DISCARD without MULTI"))
            return
        
        if command.upper() == "PSYNC":
            result = Command_Handler.process_command(command, text)
            Command_Handler.send_response(conn, command, result)
            result = Command_Handler._handle_rdb()
            Command_Handler.send_response(conn, "RDB", result)
            Redis_State.REPLICA_CONNECTIONS.add(conn)
            print(Redis_State.REPLICA_CONNECTIONS)
            return
                
        try:
            result = Command_Handler.process_command(command, text)
            Command_Handler.send_response(conn, command, result)
        except Exception as e:
            print("Command error:", command, e)
            conn.sendall(RESP_Encoder.to_error(e))

    def _handle_transaction(self, conn, command, text):
        uppercase_command = command.upper()
        if uppercase_command == "MULTI":
            conn.sendall(RESP_Encoder.to_error("ERR MULTI calls can't be nested"))
            return
        
        if uppercase_command == "DISCARD":
            self.in_transaction = False
            self.command_queue = []
            conn.sendall(RESP_Encoder.to_simple_string("OK"))
            return

        if uppercase_command == "EXEC":
            responses = []
            for queued_command, queued_text in self.command_queue:
                try:
                    result = self.process_command(queued_command, queued_text)
                    responses.append(Command_Handler.encode_response(queued_command, result))
                except Exception as e:
                    print("Queued command error:", e)
                    responses.append(RESP_Encoder.to_error(e))
            self.in_transaction = False
            self.command_queue = []
            conn.sendall(RESP_Encoder.to_array(responses))
            return

        self.command_queue.append((command, text))
        conn.sendall(RESP_Encoder.to_simple_string("QUEUED"))

    @staticmethod
    def process_command(command, text):
        match command.upper():
            case "ECHO":
                return Command_Handler.handle_echo(text)
            case "PING":
                return Command_Handler.handle_ping(text)
            case "SET":
                return Command_Handler.handle_set(text)
            case "GET":
                return Command_Handler.handle_get(text)
            case "RPUSH":
                return Command_Handler.handle_rpush(text)
            case "LRANGE":
                return Command_Handler.handle_lrange(text)
            case "LPUSH":
                return Command_Handler.handle_lpush(text)
            case "LLEN":
                return Command_Handler.handle_llen(text)
            case "LPOP":
                return Command_Handler.handle_lpop(text)
            case "RPOP":
                return Command_Handler.handle_rpop(text)
            case "BLPOP":
                return Command_Handler.handle_blpop(text)
            case "TYPE":
                return Command_Handler.handle_type(text)
            case "XADD":
                return Command_Handler.handle_xadd(text)
            case "XRANGE":
                return Command_Handler.handle_xrange(text)
            case "XREAD":
                return Command_Handler.handle_xread(text)
            case "INCR":
                return Command_Handler.handle_incr(text)
            case "INFO":
                return Command_Handler.handle_info(text)
            case "REPLCONF":
                return Command_Handler.handle_replconf(text)
            case "PSYNC":
                return Command_Handler.handle_psync(text)
            case _:
                raise Exception(f"ERR unsupported command {command}")

    @staticmethod
    def send_response(conn, command, result):
        if command.upper() == "REPLCONF":
            if Redis_State.ROLE == "master":
                conn.sendall(RESP_Encoder.to_simple_string(result))
                return
            else:
                conn.sendall(RESP_Encoder.to_array(result))
                return
        payload = Command_Handler.encode_response(command, result)
        print("payloaddd", payload)
        if Redis_State.ROLE == "slave" and conn == Redis_State.MASTER_CONNECTION and command.upper() != "REPLCONF":
            return
        conn.sendall(payload)

    @staticmethod
    def encode_response(command, result):
        cmd = command.upper()
        print("resss", result)
        if cmd in {"PING", "SET", "TYPE", "REPLCONF", "PSYNC"}:
            return RESP_Encoder.to_simple_string(result)
        if cmd in {"ECHO", "GET", "INFO"}:
            if result is None:
                return RESP_Encoder.to_bulk_string("")
            return RESP_Encoder.to_bulk_string(result)
        if cmd in {"RPUSH", "LPUSH", "LLEN", "INCR"}:
            return RESP_Encoder.to_int(result)
        if cmd in {"LRANGE", "XRANGE", "XREAD"}:
            return RESP_Encoder.to_array(result)
        if cmd in {"LPOP", "RPOP"}:
            values = result or []
            if len(values) == 1:
                return RESP_Encoder.to_bulk_string(values[0])
            return RESP_Encoder.to_array(values)
        if cmd == "BLPOP":
            if result is None:
                return RESP_Encoder.to_array(None)
            return RESP_Encoder.to_array(list(result))
        if cmd == "XADD":
            return RESP_Encoder.to_bulk_string(result)
        if cmd == "RDB":
            return RESP_Encoder.to_rdb_file(result)
        return RESP_Encoder.to_bulk_string("")

    @staticmethod
    def handle_set(text):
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

        return "OK"

    @staticmethod
    def handle_get(text):
        entry = redis_store.get(*text)
        if not entry:
            return None
        return entry.val

    @staticmethod
    def handle_echo(text):
        return "".join(text)

    @staticmethod
    def handle_ping(text):
        return "PONG"

    @staticmethod
    def handle_rpush(text):
        key, *val = text
        return redis_store.rpush(key, val)

    @staticmethod
    def handle_lrange(text):
        key, start, end = text
        print(key, start, end)
        res = redis_store.lrange(key, int(start), int(end))
        return res

    @staticmethod
    def handle_lpush(text):
        key, *val = text
        return redis_store.lpush(key, val)
    
    @staticmethod
    def handle_llen(text):
        key = text[0]
        return redis_store.llen(key)

    @staticmethod
    def handle_lpop(text):
        key, *num_to_remove = text
        num_to_remove = int(num_to_remove[0]) if num_to_remove else 1
        return redis_store.lpop(key, num_to_remove)

    @staticmethod
    def handle_rpop(text):
        key, *num_to_remove = text
        num_to_remove = int(num_to_remove[0]) if num_to_remove else 1
        return redis_store.rpop(key, num_to_remove)
    
    @staticmethod
    def handle_blpop(text):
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
        return res

    @staticmethod
    def handle_type(text):
        return redis_store.type(text[0])

    @staticmethod
    def handle_xadd(text):
        stream_key, stream_id, *kv_pairs = text
        print(stream_key, stream_id, kv_pairs)
        try:
            return redis_store.xadd(stream_key, stream_id, list(batched(kv_pairs, 2)))
        except Exception as e:
            raise e
    
    @staticmethod
    def handle_xrange(text):
        stream_key, start_id, end_id = text
        print(stream_key, start_id, end_id)
        return redis_store.xrange(stream_key, start_id, end_id)

    @staticmethod
    def handle_xread(text):
        xread_type = text[0].upper()
        if xread_type == "BLOCK":
            _, expiry, _, *keys_ids = text
            N = len(keys_ids)
            keys = keys_ids[:N//2]
            ids = keys_ids[N//2:]
            print("Inside Block xread:", xread_type, keys, ids)
            return redis_store.bulk_block_xread(keys, ids, int(expiry))
        else:
            _, *keys_ids = text
            N = len(keys_ids)
            keys = keys_ids[:N//2]
            ids = keys_ids[N//2:]
            print(xread_type, keys, ids)
            return redis_store.bulk_xread(keys, ids)

    @staticmethod
    def handle_incr(text):
        string_key = text[0]
        return redis_store.incr(string_key)
    
    @staticmethod
    def handle_info(text):
        info_type = text[0]
        num_active_connections = len(Redis_State.ACTIVE_CONNECTIONS)
        return f"""
        role:{Redis_State.ROLE}
        master_replid:{Redis_State.REPLICATION_ID}
        master_repl_offset:{Redis_State.REPLICATION_OFFSET}
        """
    
    @staticmethod
    def handle_replconf(text):
        print("hereerere")
        if Redis_State.ROLE == "slave":
            return ["REPLCONF", "ACK", str(Redis_State.REPLICATION_OFFSET)]
        else:
            return "OK"


    @staticmethod
    def handle_psync(text):
        replication_id, replication_offset = text
        return f"FULLRESYNC {Redis_State.REPLICATION_ID} {Redis_State.REPLICATION_OFFSET}"
    
    @staticmethod
    def _handle_rdb():
        file = RDB_BASE64
        binary_content = base64.b64decode(file)
        return binary_content
        
        

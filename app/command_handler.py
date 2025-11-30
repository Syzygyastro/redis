from .redis_map import redis_map
from .RESP_parser import RESP_Encoder, RESP_Parser
from .redis_list import redis_list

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
        conn.sendall(RESP_Encoder.to_bulk_string(val))   

    @staticmethod
    def handle_echo(conn, text):
        conn.sendall(RESP_Encoder.to_bulk_string("".join(text)))

    @staticmethod
    def handle_ping(conn):
        conn.sendall(RESP_Encoder.to_simple_string("PONG"))
        
    @staticmethod
    def handle_rpush(conn, text):
        key, val = text
        res = redis_list.append(key, val)
        conn.sendall(RESP_Encoder.to_int(res))

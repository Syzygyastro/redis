from concurrent.futures import ThreadPoolExecutor
import socket
import threading

from .RESP_parser import RESP_Parser, RESP_Encoder
from .map import redis_map

def send_multiple(conn):
    while True:
        data = conn.recv(1024)
        print(data)
        command, *text = RESP_Parser.from_array(data)
        match command.upper():
            case "ECHO":
                conn.sendall(RESP_Encoder.to_bulk_string("".join(text)))
            case "PING":
                conn.sendall(RESP_Encoder.to_simple_string("PONG"))
            case "SET":
                key, val, *expiry = text
                if not expiry:
                    redis_map.set(key, val)
                else:
                    expiry_unit, expiry_val = expiry
                    print(expiry_unit, expiry_val)
                    if expiry_unit.upper() == "EX":
                        redis_map.set(key, val, ex=int(expiry_val))
                    elif expiry_unit.upper() == "PX":
                        redis_map.set(key, val, px=int(expiry_val))
                    else:
                        print("Unit not identified")

                conn.sendall(RESP_Encoder.to_simple_string("OK"))
                
            case "GET":
                print("lol", text)
                val = redis_map.get(*text)
                print("after", val)
                if not val:
                    print("xx", RESP_Encoder.to_bulk_string(""))
                    conn.sendall(RESP_Encoder.to_bulk_string(""))
                conn.sendall(RESP_Encoder.to_bulk_string(val))

def run_app(server_socket, workers):
    with ThreadPoolExecutor(max_workers=workers) as executor:
        while True:
            conn, _ = server_socket.accept()
            executor.submit(send_multiple, conn)

def main():
    server_socket = socket.create_server(("localhost", 6379), reuse_port=True)
    run_app(server_socket, 3)


if __name__ == "__main__":
    main()

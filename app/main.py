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
        print("here", command)
        match command.upper():
            case "ECHO":
                conn.sendall(RESP_Encoder.to_bulk_string("".join(text)))
            case "PING":
                conn.sendall(RESP_Encoder.to_simple_string("PONG"))
            case "SET":
                redis_map.set(*text)
                conn.sendall(RESP_Encoder.to_simple_string("OK"))
            case "GET":
                print("lol", text)
                val = redis_map.get(*text)
                if not val:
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

from concurrent.futures import ThreadPoolExecutor

import socket
import sys

from app.resp_parser import RESP_Parser, RESP_Encoder
from app.command_handler import Command_Handler

def send_multiple(conn: socket.socket):
    cm = Command_Handler()
    while True:
        data = conn.recv(1024)
        command, *text = RESP_Parser.from_array(data)
        cm.handle_command(conn, command, text)

def run_app(server_socket: socket.socket, workers: int):
    with ThreadPoolExecutor(max_workers=workers) as executor:
        while True:
            conn, _ = server_socket.accept()
            executor.submit(send_multiple, conn)

def main():
    args = sys.argv[1:]
    port = int(args[1]) if len(args) else 6379
    server_socket = socket.create_server(("localhost", port), reuse_port=True)
    run_app(server_socket, 5)


if __name__ == "__main__":
    main()

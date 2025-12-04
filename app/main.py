from concurrent.futures import ThreadPoolExecutor

import socket
import sys

from app.resp_parser import RESP_Parser, RESP_Encoder
from app.command_handler import Command_Handler
from app.redis_state import Redis_State


def send_multiple(conn: socket.socket):
    Redis_State.ACTIVE_CONNECTIONS.add(conn)
    print("ACTIVE CONNECTIONS:", len(Redis_State.ACTIVE_CONNECTIONS))
    cm = Command_Handler()
    while True:
        data = conn.recv(1024)
        if not data:
            break

        command, *text = RESP_Parser.from_array(data)
        cm.handle_command(conn, command, text)

    conn.close()
    Redis_State.ACTIVE_CONNECTIONS.remove(conn)

def handshake_master(master_host, master_port):
    client = socket.create_connection((master_host, master_port))
    client.sendall(RESP_Encoder.to_array(["PING"]))
    client.close()

def run_app(server_socket: socket.socket, workers: int):
    if Redis_State.ROLE == "slave":
        handshake_master(Redis_State.MASTER_HOST, Redis_State.MASTER_PORT)

    with ThreadPoolExecutor(max_workers=workers) as executor:
        while True:
            conn, _ = server_socket.accept()
            executor.submit(send_multiple, conn)


def parse_args(args):
    print(args)
    args = list(map(lambda x: x.upper(), args))
    port, replicaof = 6379, None
    for idx, arg in enumerate(args):
        if arg == "--PORT":
            port = args[idx+1]
        if arg == "--REPLICAOF":
            replicaof = args[idx+1]
    return int(port), replicaof


def main():
    args = sys.argv[1:]
    port, replicaof = parse_args(args)

    if replicaof:
        master_host, master_port = replicaof.split(" ")
        Redis_State.ROLE = "slave"
        Redis_State.MASTER_HOST = master_host
        Redis_State.MASTER_PORT = int(master_port)
    else:
        Redis_State.ROLE = "master"
    
    server_socket = socket.create_server(("localhost", port), reuse_port=True)
    run_app(server_socket, 5)


if __name__ == "__main__":
    main()




        
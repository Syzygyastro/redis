from concurrent.futures import ThreadPoolExecutor

import socket
import sys
import time

from app.resp_parser import RESP_Parser, RESP_Encoder
from app.master_command_handler import Command_Handler
from app.redis_state import Redis_State


def send_multiple(conn: socket.socket):
    Redis_State.ACTIVE_CONNECTIONS.add(conn)
    print("ACTIVE CONNECTIONS:", len(Redis_State.ACTIVE_CONNECTIONS), Redis_State.ACTIVE_CONNECTIONS)
    print("starting")
    cm = Command_Handler()
    while True:
        data = conn.recv(1024)
        if not data:
            break
        print("recieved data:", data, Redis_State.ROLE)
        command, *text = RESP_Parser.from_array(data)
        print("recieved data:", command, text)
        cm.handle_command(conn, command, text)
        print(Redis_State.REPLICA_CONNECTIONS, command.upper(), cm.WRITE_COMMANDS, Redis_State.ROLE)
        if Redis_State.REPLICA_CONNECTIONS and command.upper() in cm.WRITE_COMMANDS:
            print("sending write to replica", data)
            for client_conn in Redis_State.REPLICA_CONNECTIONS:
                client_conn.sendall(data)

    conn.close()
    Redis_State.ACTIVE_CONNECTIONS.remove(conn)


def send_multiple_master(conn: socket.socket, initial_data=None):
    Redis_State.ACTIVE_CONNECTIONS.add(conn)
    print("ACTIVE CONNECTIONS:", len(Redis_State.ACTIVE_CONNECTIONS), Redis_State.ACTIVE_CONNECTIONS)
    print("starting, replicasss")
    cm = Command_Handler()

    def process_payload(payload: bytes):
        payload = RESP_Parser.skip_rdb_if_present(payload)
        cmds = RESP_Parser.parse_all(payload)
        for arr in cmds:
            command, *text = arr
            cm.handle_command(conn, command, text)

    if initial_data:
        process_payload(initial_data)

    while True:
        
        data = conn.recv(1024)
        if not data:
            print("master closed")
            break
        process_payload(data)

def handshake_master(master_host, master_port):
    client = socket.create_connection((master_host, master_port))
    client.sendall(RESP_Encoder.to_array(["PING"]))
    data = client.recv(1024)
    print("REPLY FROM MASTER:", data)
    client.sendall(RESP_Encoder.to_array(["REPLCONF", "listening-port", Redis_State.SLAVE_PORT]))
    data = client.recv(1024)
    print("REPLY FROM MASTER:", data)
    client.sendall(RESP_Encoder.to_array(["REPLCONF", "capa", "psync2"]))
    data = client.recv(1024)
    print("REPLY FROM MASTER:", data)
    client.sendall(RESP_Encoder.to_array(["PSYNC", "?", "-1"]))
    data = client.recv(1024)
    Redis_State.MASTER_CONNECTION = client
    Redis_State.MASTER_HANDSHAKE_BUFFER = data
    print("REPLY FROM MASTER:", data)

def run_app_master(server_socket: socket.socket, workers: int):
    
    with ThreadPoolExecutor(max_workers=workers) as executor:
        while True:
            conn, _ = server_socket.accept()
            executor.submit(send_multiple, conn)

def run_app_slave(server_socket: socket.socket, workers: int):
    with ThreadPoolExecutor(max_workers=workers) as executor:
        executor.submit(send_multiple_master, Redis_State.MASTER_CONNECTION, Redis_State.MASTER_HANDSHAKE_BUFFER)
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

def conf_slave(master_host, master_port, slave_host, slave_port):
    Redis_State.ROLE = "slave"
    Redis_State.SLAVE_HOST = slave_host
    Redis_State.SLAVE_PORT = slave_port
    Redis_State.MASTER_HOST = master_host
    Redis_State.MASTER_PORT = int(master_port)


def main():
    args = sys.argv[1:]
    port, replicaof = parse_args(args)

    if replicaof:
        master_host, master_port = replicaof.split(" ")
        conf_slave(master_host, master_port, slave_host="localhost", slave_port=port)
        handshake_master(Redis_State.MASTER_HOST, Redis_State.MASTER_PORT)
        server_socket = socket.create_server(("localhost", port), reuse_port=True)
        run_app_slave(server_socket, 7)
    else:
        Redis_State.ROLE = "master"
    
        server_socket = socket.create_server(("localhost", port), reuse_port=True)
        run_app_master(server_socket, 7)


if __name__ == "__main__":
    main()




        

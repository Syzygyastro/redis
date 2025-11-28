from concurrent.futures import ThreadPoolExecutor
import socket  # noqa: F401#
import threading


def RESP_parser():
    ...

def send_multiple(conn):
    print(threading.get_ident())
    while conn.recv(1024):
        conn.sendall(b"+PONG\r\n")

def run_app(server_socket, workers):
    with ThreadPoolExecutor(max_workers=workers) as executor:
        while True:
            conn, _ = server_socket.accept()
            executor.submit(send_multiple, conn)

def main():
    server_socket = socket.create_server(("localhost", 6379), reuse_port=True)
    run_app(server_socket, 2)



if __name__ == "__main__":
    main()

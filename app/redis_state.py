from typing import Any, Set

class Redis_State:
    ACTIVE_CONNECTIONS = set()
    ROLE: str
    MASTER_HOST: str
    MASTER_PORT: int
    SLAVE_HOST: str
    SLAVE_PORT: int
    REPLICATION_ID = "8371b4fb1155b71f4a04d3e1bc3e18c4a990aeeb"
    REPLICATION_OFFSET = 0
    MASTER_CONNECTION = None
    REPLICA_CONNECTIONS: set[Any] = set()
    MASTER_HANDSHAKE_BUFFER: bytes = b""

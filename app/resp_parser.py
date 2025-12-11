from typing import Any, List, Optional, Tuple, ByteString


class RESP_Parser:
    @staticmethod
    def from_array(inp: ByteString) -> List[str]:
        arg = inp[1:]
        N = RESP_Parser.number_of_elements(arg)
        idx_start = arg.index(b"\r\n") + 2
        words = []
        while idx_start < len(arg):

            end_len = arg.index(b"\r\n", idx_start)
        
            strlen = int(arg[idx_start+1:end_len])

            start = end_len + 2
            end = start + strlen

            element = arg[start:end].decode()
            words.append(element)
            print(words, element)

            idx_start = end + 2
        print("words:", words)
        return words

    # @staticmethod
    # def from_array(inp):
    #     #b"*2\r\n$5\r\napple\r\n:42\r\n"
    #     symbol_mapper = {
    #         "*": RESP_Parser.from_array,
    #         ":": RESP_Parser.from_int,
    #         "+": RESP_Parser.from_simple_string,
    #         "$": RESP_Parser.from_bulk_string
    #     }
    #     arg = inp[1:]
    #     #b"2\r\n$5\r\napple\r\n:42\r\n"
    #     N = RESP_Parser.number_of_elements(arg)
    #     idx_start = arg.index(b"\r\n") + 2
    #     # idx = 3 -> $
    #     words = []
    #     while idx_start < len(arg):
            
    #         print("Symbol:", arg[idx_start])
    #         parser = symbol_mapper[arg[idx_start]]
    #         word = parser(arg)

    #     print("words:", words)
    #     return words

    @staticmethod
    def parse_one(buffer: bytes):
        if not buffer.startswith(b"*"):
            raise Exception("Protocol error: expected array")

        lb = buffer.find(b"\r\n")
        if lb == -1:
            raise Exception()

        try:
            num_elements = int(buffer[1:lb])
        except ValueError:
            raise Exception("Invalid array length")

        items = []
        pos = lb + 2

        for _ in range(num_elements):

            if buffer[pos] != ord("$"):
                raise Exception("Protocol error: expected bulk string")

            lb2 = buffer.find(b"\r\n", pos)
            try:
                bulk_len = int(buffer[pos+1:lb2])
            except ValueError:
                raise Exception("Invalid bulk length")

            start = lb2 + 2
            end = start + bulk_len


            bulk_data = buffer[start:end]
            items.append(bulk_data.decode())
            pos = end + 2

        return pos, items
    
    @staticmethod
    def skip_rdb_if_present(data: bytes) -> bytes:
        # Some replication payloads start with a FULLRESYNC line followed by the
        # RDB bulk string. Drop the simple string header so we can skip the RDB
        # bytes cleanly.
        if data.startswith(b"+FULLRESYNC"):
            lb = data.find(b"\r\n")
            if lb != -1:
                data = data[lb + 2:]

        # If not an RDB bulk string
        if not data.startswith(b"$"):
            return data

        # Find end of "$<len>\r\n"
        lb = data.find(b"\r\n")
        if lb == -1:
            return data  # malformed, ignore

        length_bytes = data[1:lb]
        try:
            rdb_len = int(length_bytes)
        except ValueError:
            return data

        # Calculate where the RDB binary ends
        start = lb + 2
        end = start + rdb_len

        # If not enough bytes, return data unchanged (incomplete)
        if len(data) < end:
            return data

        # Skip: "$<len>\r\n<rdb><\r\n>" but only drop the trailing CRLF if present
        suffix = data[end:]
        if suffix.startswith(b"\r\n"):
            return suffix[2:]
        return suffix

    @staticmethod
    def parse_all(buffer: bytes) -> List[List[str]]:
        cmds = []
        pos = 0

        while pos < len(buffer):
            # Each RESP command MUST start with '*'
            if buffer[pos] != ord('*'):
                break

            try:
                consumed, arr = RESP_Parser.parse_one(buffer[pos:])
            except Exception:
                break

            cmds.append(arr)
            pos += consumed

        return cmds
       
    @staticmethod
    def number_of_elements(arg: ByteString):
        i = 0
        num = 0
        while i < len(arg)-1 and RESP_Parser.is_digit_byte(arg[i]):
            num *= 10
            num += int(chr(arg[i]))
            i += 1
        return num

    @staticmethod
    def length_bulk_strings(arg):
        i = 0
        num = 0
        while i < len(arg) and RESP_Parser.is_digit_byte(arg[i]):
            num *= 10
            num += int(chr(arg[i]))
            i += 1
        return num   

    @staticmethod
    def from_simple_string(arg, length):
        pass   

    @staticmethod
    def from_int(arg, length):
        pass

    @staticmethod
    def from_bulk_string(inp):
        arg = inp[1:]
        N = RESP_Parser.length_bulk_strings(arg)
        data = arg[len(str(N))+2:]
        content = data[:N]
        return content.decode()

    @staticmethod
    def is_digit_byte(b: int):
        return 48 <= b <= 57

class RESP_Encoder:
    @staticmethod
    def to_bulk_string(inp: str) -> ByteString:
        N = len(inp)
        symbol = "$"
        crlf = "\r\n"
        if N == 0:
           return b"$-1\r\n"
        return f"{symbol}{N}{crlf}{inp}{crlf}".encode()
    
    @staticmethod
    def to_simple_string(inp: str):
        symbol = "+"
        crlf = "\r\n"
        
        return f"{symbol}{inp}{crlf}".encode()
    
    @staticmethod
    def to_int(inp: int):
        symbol = ":"
        crlf = "\r\n"
        return f"{symbol}{inp}{crlf}".encode()   

    @staticmethod
    def to_array(inp: Optional[List[Any]]):
        if inp is None:
            return b"*-1\r\n"
        if not inp:
            return b"*0\r\n"
        
        N = len(inp)

        elements: List[bytes] = []
        for x in inp:
            if isinstance(x, bytes):
                elements.append(x)
            elif isinstance(x, list):
                elements.append(RESP_Encoder.to_array(x))
            else:
                if not isinstance(x, str):
                    x = str(x)
                elements.append(RESP_Encoder.to_bulk_string(x))
        payload = b"".join(elements)
        return b"*" + str(N).encode() + b"\r\n" + payload
    
    @staticmethod
    def to_rdb_file(inp: bytearray) -> ByteString:
        symbol = "$"
        crlf = "\r\n"
        N = len(inp)
        return f"{symbol}{N}{crlf}".encode() + inp

    @staticmethod
    def to_error(inp):
        symbol = "-"
        crlf = "\r\n"
        return f"{symbol}{inp}{crlf}".encode()     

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
    def to_rdb_file(inp: List) -> ByteString:
        length, binary_content = inp
        print("lenghttht", length, len(binary_content))
        symbol = "$"
        crlf = "\r\n"

        return f"{symbol}{length}{crlf}".encode() + binary_content

    @staticmethod
    def to_error(inp):
        symbol = "-"
        crlf = "\r\n"
        return f"{symbol}{inp}{crlf}".encode()     




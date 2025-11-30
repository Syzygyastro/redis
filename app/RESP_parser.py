from typing import Any, List


class RESP_Parser:
    @staticmethod
    def from_array(inp):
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
    
    @staticmethod
    def number_of_elements(arg):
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
    def extract_method(arg, length):
        pass


    @staticmethod
    def parse_bulk_string(inp):
        arg = inp[1:]
        N = RESP_Parser.length_bulk_strings(arg)
        data = arg[len(str(N))+2:]
        content = data[:N]
        return content.decode()

    @staticmethod
    def is_digit_byte(b):
        return 48 <= b <= 57

class RESP_Encoder:
    @staticmethod
    def to_bulk_string(inp):
        N = len(inp)
        symbol = "$"
        crlf = "\r\n"
        if N == 0:
           return b"$-1\r\n"
        return f"{symbol}{N}{crlf}{inp}{crlf}".encode()
    
    @staticmethod
    def to_simple_string(inp):
        symbol = "+"
        crlf = "\r\n"
        return f"{symbol}{inp}{crlf}".encode()
    
    @staticmethod
    def to_int(inp):
        symbol = ":"
        crlf = "\r\n"
        return f"{symbol}{inp}{crlf}".encode()   

    @staticmethod
    def to_array(inp: List[Any]):
        N = len(inp)
        if N == 0:
            return b"*0\r\n"
        elements = b"".join(RESP_Encoder.to_bulk_string(x) for x in inp)
        print("to_array", elements, b"*" + str(N).encode() + b"\r\n" + elements)
        return b"*" + str(N).encode() + b"\r\n" + elements

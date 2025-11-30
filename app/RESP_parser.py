class RESP_Parser:
    @staticmethod
    def from_array(inp):
        arg = inp[1:]
        N = RESP_Parser.number_of_elements(arg)
        idx_start = arg.index(b"\r\n") + 2
        words = []
        n = 0 
        while idx_start < len(arg):
            element = RESP_Parser.parse_bulk_string(arg[idx_start:])
            words.append(element)
            print(words, element)
            idx_start = arg.index(element.encode()) + len(element) + 2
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
        data = arg[3:]
        content = data[:N]
        return content.decode()

    @staticmethod
    def is_digit_byte(b):
        return 48 <= b <= 57

# print(RESP_Parser.parse_bulk_string(b"$5\r\nhello\r\n"))
# print(RESP_Parser.from_array(b"*5\r\n:1\r\n:2\r\n:3\r\n:4\r\n$5\r\nhello\r\n"))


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

    
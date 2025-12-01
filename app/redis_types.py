type_map = {
    str:   "string",
    int:   "integer",
    list:  "stream",
}

def redis_type_of(value):
    print(value)
    print(type_map.get(type(value), "none"))
    return type_map.get(type(value), "none")

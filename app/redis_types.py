type_map = {
    str:   "string",
    int:   "integer",
    list:  "array",
}

def redis_type_of(value):
    print(type_map.get(type(value), "none"))
    return type_map.get(type(value), "none")

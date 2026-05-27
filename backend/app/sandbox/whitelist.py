ALLOWED_MODULES = {
    "numpy",
    "pandas",
    "math",
    "collections",
    "dataclasses",
    "datetime",
    "functools",
    "itertools",
    "operator",
    "statistics",
}

FORBIDDEN_BUILTINS = {
    "open",
    "exec",
    "eval",
    "compile",
    "__import__",
    "globals",
    "locals",
    "vars",
    "dir",
    "getattr",
    "setattr",
    "delattr",
    "input",
    "breakpoint",
}

ALLOWED_BUILTINS = {
    "abs", "all", "any", "bool", "dict", "enumerate", "filter",
    "float", "frozenset", "int", "isinstance", "issubclass",
    "len", "list", "map", "max", "min", "print", "range",
    "reversed", "round", "set", "slice", "sorted", "str",
    "sum", "tuple", "type", "zip", "True", "False", "None",
    "hasattr", "id", "repr", "callable", "iter", "next",
    "object", "property", "staticmethod", "classmethod", "super",
    "divmod", "pow", "hash", "hex", "oct", "ord", "chr",
    "bin", "format", "complex", "bytes", "bytearray", "memoryview",
}

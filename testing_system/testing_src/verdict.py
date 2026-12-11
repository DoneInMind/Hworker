def failure_class(result) -> str:
    if result.termination == "exited" and result.exit_code == 0:
        return "none"
    return "error"


def compare(expected: bytes, actual: bytes) -> bool:
    return expected == actual


def interpret(result, expected: bytes, time_limit: float, mode: str = "exact", eps: float = 1e-6) -> str:
    if result.termination != "exited" or result.exit_code != 0:
        return "RE"
    return "OK" if compare(expected, result.stdout) else "WA"

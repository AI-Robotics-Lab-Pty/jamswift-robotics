class DiagnosticsError(Exception):
    pass


class CommandNotAllowedError(DiagnosticsError):
    def __init__(self, args: tuple[str, ...]) -> None:
        self.args_tuple = args
        super().__init__(f"Command is not in the read-only allowlist: {' '.join(args[:4])}")


class InvalidArgumentError(DiagnosticsError):
    def __init__(self, kind: str, value: str) -> None:
        self.kind = kind
        self.value = value
        super().__init__(f"Invalid {kind} argument.")

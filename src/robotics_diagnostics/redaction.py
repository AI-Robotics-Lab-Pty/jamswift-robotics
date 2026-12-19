import re
from typing import Final

REDACTED_PATH: Final = "<redacted-path>"

_POSIX_ROOTS: Final = "home|opt|usr|root|mnt|tmp|var|snap|etc|srv|media|run"
_PATH_PATTERN: Final = re.compile(
    rf"(?:~|\$HOME)(?:/[^\s'\":,;\]\)]*)?"
    rf"|(?<![\w/])/(?:{_POSIX_ROOTS})(?:/[^\s'\":,;\]\)]*)?"
    r"|\b[A-Za-z]:\\[^\s'\":,;\]\)]*"
    r"|\\\\wsl[^\s'\":,;\]\)]*"
)


def redact_paths(text: str) -> str:
    return _PATH_PATTERN.sub(REDACTED_PATH, text)

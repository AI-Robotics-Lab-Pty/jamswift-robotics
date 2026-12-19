import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Final, Protocol

from robotics_diagnostics.errors import CommandNotAllowedError, InvalidArgumentError

ROS2: Final = "ros2"
COMMAND_TIMEOUT_S: Final = 15.0
MAX_OUTPUT_CHARS: Final = 256 * 1024
MAX_NAME_LENGTH: Final = 256

ALLOWED_PACKAGES: Final = frozenset({"webots_ros2_epuck", "webots_ros2_driver"})

_NAME_PATTERN: Final = re.compile(r"^(?:/[A-Za-z_][A-Za-z0-9_]*)+$")
_TYPE_PATTERN: Final = re.compile(r"^[A-Za-z][A-Za-z0-9_]*/(?:msg|srv|action)/[A-Z][A-Za-z0-9]*$")

_FIXED_COMMANDS: Final = frozenset(
    {
        (ROS2, "node", "list"),
        (ROS2, "topic", "list", "-t"),
    }
)


class CommandFailure(StrEnum):
    NOT_FOUND = "not_found"
    TIMEOUT = "timeout"
    NONZERO_EXIT = "nonzero_exit"
    OS_ERROR = "os_error"


@dataclass(frozen=True, slots=True)
class CommandResult:
    args: tuple[str, ...]
    returncode: int | None
    stdout: str
    stderr: str
    failure: CommandFailure | None

    @property
    def ok(self) -> bool:
        return self.failure is None


class CommandRunner(Protocol):
    def run(self, args: tuple[str, ...], timeout_s: float) -> CommandResult: ...


def validate_name(value: str, kind: str) -> str:
    if len(value) > MAX_NAME_LENGTH or not _NAME_PATTERN.fullmatch(value):
        raise InvalidArgumentError(kind, value)
    return value


def validate_type(value: str) -> str:
    if len(value) > MAX_NAME_LENGTH or not _TYPE_PATTERN.fullmatch(value):
        raise InvalidArgumentError("interface type", value)
    return value


def ensure_allowed(args: Sequence[str]) -> tuple[str, ...]:
    command = tuple(args)
    if command in _FIXED_COMMANDS:
        return command
    if len(command) == 5 and command[:4] == (ROS2, "topic", "info", "-v"):
        validate_name(command[4], "topic")
        return command
    if len(command) == 4 and command[:3] == (ROS2, "interface", "show"):
        validate_type(command[3])
        return command
    if len(command) == 4 and command[:3] == (ROS2, "node", "info"):
        validate_name(command[3], "node")
        return command
    if (
        len(command) == 4
        and command[:3] == (ROS2, "pkg", "prefix")
        and command[3] in ALLOWED_PACKAGES
    ):
        return command
    raise CommandNotAllowedError(command)


def node_list() -> tuple[str, ...]:
    return ensure_allowed((ROS2, "node", "list"))


def topic_list() -> tuple[str, ...]:
    return ensure_allowed((ROS2, "topic", "list", "-t"))


def topic_info(topic: str) -> tuple[str, ...]:
    return ensure_allowed((ROS2, "topic", "info", "-v", topic))


def interface_show(type_name: str) -> tuple[str, ...]:
    return ensure_allowed((ROS2, "interface", "show", type_name))


def node_info(node: str) -> tuple[str, ...]:
    return ensure_allowed((ROS2, "node", "info", node))


def pkg_prefix(package: str) -> tuple[str, ...]:
    return ensure_allowed((ROS2, "pkg", "prefix", package))


class SubprocessRunner:
    def run(self, args: tuple[str, ...], timeout_s: float) -> CommandResult:
        command = ensure_allowed(args)
        try:
            completed = subprocess.run(
                list(command),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
                check=False,
                shell=False,
                stdin=subprocess.DEVNULL,
            )
        except FileNotFoundError:
            return CommandResult(command, None, "", "", CommandFailure.NOT_FOUND)
        except subprocess.TimeoutExpired:
            return CommandResult(command, None, "", "", CommandFailure.TIMEOUT)
        except OSError:
            return CommandResult(command, None, "", "", CommandFailure.OS_ERROR)
        failure = None if completed.returncode == 0 else CommandFailure.NONZERO_EXIT
        return CommandResult(
            command,
            completed.returncode,
            completed.stdout[:MAX_OUTPUT_CHARS],
            completed.stderr[:MAX_OUTPUT_CHARS],
            failure,
        )

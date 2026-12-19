import subprocess

import pytest

from robotics_diagnostics import commands as cmd
from robotics_diagnostics.commands import CommandFailure, SubprocessRunner, ensure_allowed
from robotics_diagnostics.errors import CommandNotAllowedError, InvalidArgumentError

FORBIDDEN = [
    ("ros2", "topic", "pub", "/cmd_vel", "geometry_msgs/msg/Twist", "{}"),
    ("ros2", "topic", "pub", "--once", "/cmd_vel", "geometry_msgs/msg/TwistStamped", "{}"),
    ("ros2", "service", "call", "/reset", "std_srvs/srv/Empty"),
    ("ros2", "action", "send_goal", "/navigate", "nav2_msgs/action/NavigateToPose", "{}"),
    ("ros2", "launch", "webots_ros2_epuck", "robot_launch.py"),
    ("ros2", "run", "teleop_twist_keyboard", "teleop_twist_keyboard"),
    ("ros2", "param", "set", "/e_puck", "use_sim_time", "true"),
    ("ros2", "topic", "echo", "/odom"),
    ("ros2", "node", "list", "--all"),
    ("ros2", "topic", "list"),
    ("ros2", "pkg", "prefix", "rclpy"),
    ("ros2", "daemon", "stop"),
    ("bash", "-c", "ros2 node list"),
    ("sh",),
    (),
]


@pytest.mark.parametrize("args", FORBIDDEN)
def test_allowlist_rejects_write_and_unknown_commands(args: tuple[str, ...]) -> None:
    with pytest.raises(CommandNotAllowedError):
        ensure_allowed(args)


@pytest.mark.parametrize(
    "args",
    [
        ("ros2", "node", "list"),
        ("ros2", "topic", "list", "-t"),
        ("ros2", "topic", "info", "-v", "/cmd_vel"),
        ("ros2", "topic", "info", "-v", "/e_puck/ps0"),
        ("ros2", "interface", "show", "geometry_msgs/msg/TwistStamped"),
        ("ros2", "node", "info", "/e_puck"),
        ("ros2", "pkg", "prefix", "webots_ros2_epuck"),
        ("ros2", "pkg", "prefix", "webots_ros2_driver"),
    ],
)
def test_allowlist_accepts_read_only_commands(args: tuple[str, ...]) -> None:
    assert ensure_allowed(args) == args


@pytest.mark.parametrize(
    "value",
    [
        "cmd_vel",
        "/cmd_vel; rm -rf /",
        "/cmd vel",
        "/cmd_vel/",
        "//cmd_vel",
        "/1topic",
        "/$(whoami)",
        "-v",
        "/" + "a" * 300,
        "",
    ],
)
def test_invalid_topic_names_are_rejected(value: str) -> None:
    with pytest.raises(InvalidArgumentError):
        cmd.topic_info(value)
    with pytest.raises(InvalidArgumentError):
        cmd.node_info(value)


@pytest.mark.parametrize(
    "value",
    [
        "geometry_msgs/Twist",
        "geometry_msgs/msg/twist",
        "geometry_msgs/msg/Twist extra",
        "../msg/Twist",
        "geometry_msgs/msg/Twist;ls",
    ],
)
def test_invalid_interface_types_are_rejected(value: str) -> None:
    with pytest.raises(InvalidArgumentError):
        cmd.interface_show(value)


def test_subprocess_runner_rejects_before_executing(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_run(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("subprocess must not run")

    monkeypatch.setattr(subprocess, "run", fail_run)
    with pytest.raises(CommandNotAllowedError):
        SubprocessRunner().run(("ros2", "topic", "pub", "/cmd_vel"), 1.0)


def test_subprocess_runner_uses_argument_list_without_shell(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    def fake_run(args: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        captured["args"] = args
        captured.update(kwargs)
        return subprocess.CompletedProcess(args, 0, "/e_puck\n", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = SubprocessRunner().run(("ros2", "node", "list"), 3.0)
    assert result.ok
    assert captured["args"] == ["ros2", "node", "list"]
    assert captured["shell"] is False
    assert captured["timeout"] == 3.0
    assert captured["stdin"] is subprocess.DEVNULL


def test_subprocess_runner_reports_missing_executable(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(*_args: object, **_kwargs: object) -> None:
        raise FileNotFoundError("ros2")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = SubprocessRunner().run(("ros2", "node", "list"), 1.0)
    assert result.failure is CommandFailure.NOT_FOUND
    assert not result.ok


def test_subprocess_runner_reports_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(*_args: object, **_kwargs: object) -> None:
        raise subprocess.TimeoutExpired("ros2", 1.0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = SubprocessRunner().run(("ros2", "node", "list"), 1.0)
    assert result.failure is CommandFailure.TIMEOUT


def test_subprocess_runner_reports_nonzero_exit(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(args: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 1, "", "Package not found")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = SubprocessRunner().run(("ros2", "pkg", "prefix", "webots_ros2_epuck"), 1.0)
    assert result.failure is CommandFailure.NONZERO_EXIT
    assert result.returncode == 1


def test_subprocess_runner_bounds_output(monkeypatch: pytest.MonkeyPatch) -> None:
    big = "x" * (cmd.MAX_OUTPUT_CHARS + 10)

    def fake_run(args: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 0, big, big)

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = SubprocessRunner().run(("ros2", "node", "list"), 1.0)
    assert len(result.stdout) == cmd.MAX_OUTPUT_CHARS
    assert len(result.stderr) == cmd.MAX_OUTPUT_CHARS

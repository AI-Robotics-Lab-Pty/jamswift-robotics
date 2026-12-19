from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Final

from robotics_diagnostics import __version__
from robotics_diagnostics import commands as cmd
from robotics_diagnostics.commands import CommandFailure, CommandResult, CommandRunner
from robotics_diagnostics.errors import InvalidArgumentError
from robotics_diagnostics.parsing import (
    NodeDetail,
    TopicDetail,
    TopicEntry,
    parse_interface,
    parse_node_info,
    parse_node_list,
    parse_topic_info,
    parse_topic_list,
)
from robotics_diagnostics.redaction import redact_paths

ENV_NAMES: Final = ("ROS_DISTRO", "ROS_DOMAIN_ID", "RMW_IMPLEMENTATION")
CORE_TOPICS: Final = ("/cmd_vel", "/odom", "/clock", "/tf", "/tf_static", "/scan")
SENSOR_TYPE_PREFIX: Final = "sensor_msgs/msg/"
MAX_TOPIC_DETAILS: Final = 30
MAX_NODE_DETAILS: Final = 20
MAX_ERROR_CHARS: Final = 300

TWIST: Final = "geometry_msgs/msg/Twist"
TWIST_STAMPED: Final = "geometry_msgs/msg/TwistStamped"
ODOMETRY: Final = "nav_msgs/msg/Odometry"
CLOCK: Final = "rosgraph_msgs/msg/Clock"
TF_MESSAGE: Final = "tf2_msgs/msg/TFMessage"


@dataclass(frozen=True, slots=True)
class CommandError:
    command: str
    failure: str
    message: str


@dataclass(frozen=True, slots=True)
class Findings:
    cmd_vel_type: str | None
    cmd_vel_variant: str
    odom_present: bool
    odom_type_matches: bool
    clock_present: bool
    clock_type_matches: bool
    tf_present: bool
    tf_static_present: bool
    sensor_topics: tuple[str, ...]
    tf_type_matches: bool


@dataclass(frozen=True, slots=True)
class DiagnosticReport:
    tool_version: str
    read_only: bool
    ros_environment: dict[str, str | None]
    nodes: tuple[str, ...]
    topics: tuple[TopicEntry, ...]
    topic_details: tuple[TopicDetail, ...]
    node_details: tuple[NodeDetail, ...]
    interfaces: dict[str, tuple[str, ...]]
    packages: dict[str, bool | None]
    findings: Findings
    errors: tuple[CommandError, ...] = field(default_factory=tuple)

    @property
    def has_errors(self) -> bool:
        return bool(self.errors)


class _Collector:
    def __init__(self, runner: CommandRunner, timeout_s: float) -> None:
        self._runner = runner
        self._timeout_s = timeout_s
        self.errors: list[CommandError] = []
        self.ros2_missing = False

    def run(self, build: Callable[[], tuple[str, ...]]) -> CommandResult | None:
        if self.ros2_missing:
            return None
        try:
            args = build()
        except InvalidArgumentError as error:
            self.errors.append(
                CommandError("ros2 <rejected argument>", "invalid_argument", str(error))
            )
            return None
        result = self._runner.run(args, self._timeout_s)
        if result.failure is CommandFailure.NOT_FOUND:
            self.ros2_missing = True
            self.errors.append(
                CommandError(
                    " ".join(args),
                    result.failure.value,
                    "ros2 executable not found; source the ROS 2 setup script first.",
                )
            )
            return None
        if result.failure is not None and args[:3] != (cmd.ROS2, "pkg", "prefix"):
            self.errors.append(
                CommandError(" ".join(args), result.failure.value, _error_message(result))
            )
        return result


def _error_message(result: CommandResult) -> str:
    if result.failure is CommandFailure.TIMEOUT:
        return "Command timed out."
    text = redact_paths(result.stderr.strip() or result.stdout.strip())
    if not text:
        return f"Command exited with code {result.returncode}."
    return text[:MAX_ERROR_CHARS]


def collect_report(
    runner: CommandRunner,
    environment: Mapping[str, str],
    *,
    timeout_s: float = cmd.COMMAND_TIMEOUT_S,
) -> DiagnosticReport:
    collector = _Collector(runner, timeout_s)
    ros_env: dict[str, str | None] = {name: environment.get(name) for name in ENV_NAMES}

    node_result = collector.run(cmd.node_list)
    nodes = parse_node_list(node_result.stdout) if node_result and node_result.ok else ()

    topic_result = collector.run(cmd.topic_list)
    topics = parse_topic_list(topic_result.stdout) if topic_result and topic_result.ok else ()
    topic_types = {entry.name: entry.types for entry in topics}

    details: list[TopicDetail] = []
    for name in _topics_of_interest(topics):
        result = collector.run(lambda name=name: cmd.topic_info(name))
        if result is not None and result.ok:
            details.append(parse_topic_info(name, result.stdout))

    interfaces: dict[str, tuple[str, ...]] = {}
    for topic in ("/cmd_vel", "/odom"):
        for type_name in topic_types.get(topic, ()):
            if type_name in interfaces:
                continue
            result = collector.run(lambda type_name=type_name: cmd.interface_show(type_name))
            if result is not None and result.ok:
                interfaces[type_name] = tuple(
                    redact_paths(line) for line in parse_interface(result.stdout)
                )

    node_details: list[NodeDetail] = []
    for node in nodes[:MAX_NODE_DETAILS]:
        result = collector.run(lambda node=node: cmd.node_info(node))
        if result is not None and result.ok:
            node_details.append(parse_node_info(node, result.stdout))

    packages: dict[str, bool | None] = {}
    for package in sorted(cmd.ALLOWED_PACKAGES):
        result = collector.run(lambda package=package: cmd.pkg_prefix(package))
        packages[package] = _package_present(result)

    return DiagnosticReport(
        tool_version=__version__,
        read_only=True,
        ros_environment=ros_env,
        nodes=nodes,
        topics=topics,
        topic_details=tuple(details),
        node_details=tuple(node_details),
        interfaces=interfaces,
        packages=packages,
        findings=_findings(topic_types),
        errors=tuple(collector.errors),
    )


def _topics_of_interest(topics: tuple[TopicEntry, ...]) -> list[str]:
    names = [entry.name for entry in topics]
    selected = [name for name in CORE_TOPICS if name in names]
    selected.extend(
        entry.name
        for entry in topics
        if entry.name not in selected
        and any(type_name.startswith(SENSOR_TYPE_PREFIX) for type_name in entry.types)
    )
    return selected[:MAX_TOPIC_DETAILS]


def _package_present(result: CommandResult | None) -> bool | None:
    if result is None:
        return None
    if result.ok:
        return bool(result.stdout.strip())
    if result.failure is CommandFailure.NONZERO_EXIT:
        return False
    return None


def _findings(topic_types: Mapping[str, tuple[str, ...]]) -> Findings:
    cmd_vel_types = topic_types.get("/cmd_vel")
    cmd_vel_type = cmd_vel_types[0] if cmd_vel_types else None
    if cmd_vel_types is None:
        variant = "missing"
    elif len(cmd_vel_types) > 1:
        variant = "ambiguous"
    elif cmd_vel_type == TWIST_STAMPED:
        variant = "TwistStamped"
    elif cmd_vel_type == TWIST:
        variant = "Twist"
    else:
        variant = "other"
    odom_types = topic_types.get("/odom", ())
    clock_types = topic_types.get("/clock", ())
    sensors = tuple(
        name
        for name, types in sorted(topic_types.items())
        if any(type_name.startswith(SENSOR_TYPE_PREFIX) for type_name in types)
    )
    tf_types = topic_types.get("/tf", ())
    return Findings(
        cmd_vel_type=cmd_vel_type,
        cmd_vel_variant=variant,
        odom_present="/odom" in topic_types,
        odom_type_matches=odom_types == (ODOMETRY,),
        clock_present="/clock" in topic_types,
        clock_type_matches=clock_types == (CLOCK,),
        tf_present="/tf" in topic_types,
        tf_static_present="/tf_static" in topic_types,
        sensor_topics=sensors,
        tf_type_matches=TF_MESSAGE in tf_types,
    )

from dataclasses import dataclass, field

from robotics_diagnostics.commands import CommandFailure, CommandResult, ensure_allowed

NODE_LIST = """/e_puck
/robot_state_publisher
/driver_manager
"""

TOPIC_LIST_STAMPED = """/clock [rosgraph_msgs/msg/Clock]
/cmd_vel [geometry_msgs/msg/TwistStamped]
/odom [nav_msgs/msg/Odometry]
/parameter_events [rcl_interfaces/msg/ParameterEvent]
/ps0 [sensor_msgs/msg/Range]
/rosout [rcl_interfaces/msg/Log]
/scan [sensor_msgs/msg/LaserScan]
/tf [tf2_msgs/msg/TFMessage]
/tf_static [tf2_msgs/msg/TFMessage]
"""

TOPIC_LIST_TWIST = """/cmd_vel [geometry_msgs/msg/Twist]
/odom [nav_msgs/msg/Odometry]
/rosout [rcl_interfaces/msg/Log]
"""

TOPIC_INFO_CMD_VEL = """Type: geometry_msgs/msg/TwistStamped

Publisher count: 0

Subscription count: 1

Node name: e_puck
Node namespace: /
Topic type: geometry_msgs/msg/TwistStamped
Topic type hash: RIHS01_0000000000000000000000000000000000000000000000000000000000000000
Endpoint type: SUBSCRIPTION
GID: 01.0f.00.00.00.00.00.00.00.00.00.00.00.00.00.00
QoS profile:
  Reliability: RELIABLE
  History (Depth): KEEP_LAST (10)
  Durability: VOLATILE
  Lifespan: Infinite
  Deadline: Infinite
  Liveliness: AUTOMATIC
  Liveliness lease duration: Infinite

"""

TOPIC_INFO_ODOM = """Type: nav_msgs/msg/Odometry

Publisher count: 1

Subscription count: 2

Node name: e_puck
Node namespace: /
Topic type: nav_msgs/msg/Odometry
Endpoint type: PUBLISHER
QoS profile:
  Reliability: BEST_EFFORT
  History (Depth): KEEP_LAST (1)
  Durability: VOLATILE

Node name: _ros2cli_daemon_0
Node namespace: /
Topic type: nav_msgs/msg/Odometry
Endpoint type: SUBSCRIPTION
QoS profile:
  Reliability: RELIABLE
  History (Depth): UNKNOWN
  Durability: TRANSIENT_LOCAL
"""

TOPIC_INFO_EMPTY = """Type: rosgraph_msgs/msg/Clock

Publisher count: 1

Subscription count: 0

"""

NODE_INFO_EPUCK = """/e_puck
  Subscribers:
    /cmd_vel: geometry_msgs/msg/TwistStamped
  Publishers:
    /odom: nav_msgs/msg/Odometry
    /ps0: sensor_msgs/msg/Range
  Service Servers:
    /e_puck/get_parameters: rcl_interfaces/srv/GetParameters
  Service Clients:

  Action Servers:

  Action Clients:

"""

INTERFACE_TWIST_STAMPED = """# A twist with reference coordinate frame and timestamp

std_msgs/Header header
\tbuiltin_interfaces/Time stamp
\t\tint32 sec
\t\tuint32 nanosec
\tstring frame_id
Twist twist
\tVector3  linear
\t\tfloat64 x
\tVector3  angular
\t\tfloat64 z # yaw rate
"""

INTERFACE_ODOMETRY = """# Pose and twist
std_msgs/Header header
string child_frame_id
geometry_msgs/PoseWithCovariance pose
geometry_msgs/TwistWithCovariance twist
"""


def ok(args: tuple[str, ...], stdout: str) -> CommandResult:
    return CommandResult(args, 0, stdout, "", None)


def failed(
    args: tuple[str, ...], failure: CommandFailure, stderr: str = "", code: int | None = 1
) -> CommandResult:
    return CommandResult(args, code, "", stderr, failure)


@dataclass
class FakeRunner:
    responses: dict[tuple[str, ...], CommandResult] = field(default_factory=dict)
    calls: list[tuple[str, ...]] = field(default_factory=list)
    timeouts: list[float] = field(default_factory=list)

    def run(self, args: tuple[str, ...], timeout_s: float) -> CommandResult:
        command = ensure_allowed(args)
        self.calls.append(command)
        self.timeouts.append(timeout_s)
        result = self.responses.get(command)
        if result is not None:
            return result
        return failed(command, CommandFailure.NONZERO_EXIT, "unknown command in fake")


def stamped_runner() -> FakeRunner:
    responses = {
        ("ros2", "node", "list"): NODE_LIST,
        ("ros2", "topic", "list", "-t"): TOPIC_LIST_STAMPED,
        ("ros2", "topic", "info", "-v", "/cmd_vel"): TOPIC_INFO_CMD_VEL,
        ("ros2", "topic", "info", "-v", "/odom"): TOPIC_INFO_ODOM,
        ("ros2", "topic", "info", "-v", "/clock"): TOPIC_INFO_EMPTY,
        ("ros2", "topic", "info", "-v", "/tf"): TOPIC_INFO_EMPTY,
        ("ros2", "topic", "info", "-v", "/tf_static"): TOPIC_INFO_EMPTY,
        ("ros2", "topic", "info", "-v", "/scan"): TOPIC_INFO_EMPTY,
        ("ros2", "topic", "info", "-v", "/ps0"): TOPIC_INFO_EMPTY,
        ("ros2", "interface", "show", "geometry_msgs/msg/TwistStamped"): INTERFACE_TWIST_STAMPED,
        ("ros2", "interface", "show", "nav_msgs/msg/Odometry"): INTERFACE_ODOMETRY,
        ("ros2", "node", "info", "/e_puck"): NODE_INFO_EPUCK,
        ("ros2", "node", "info", "/robot_state_publisher"): "/robot_state_publisher\n",
        ("ros2", "node", "info", "/driver_manager"): "/driver_manager\n",
        ("ros2", "pkg", "prefix", "webots_ros2_epuck"): "/opt/ros/jazzy\n",
        ("ros2", "pkg", "prefix", "webots_ros2_driver"): "/home/someone/.local/share/x\n",
    }
    return FakeRunner({args: ok(args, out) for args, out in responses.items()})

from helpers import (
    INTERFACE_TWIST_STAMPED,
    NODE_INFO_EPUCK,
    NODE_LIST,
    TOPIC_INFO_CMD_VEL,
    TOPIC_INFO_EMPTY,
    TOPIC_INFO_ODOM,
    TOPIC_LIST_STAMPED,
)
from robotics_diagnostics.parsing import (
    MAX_INTERFACE_LINES,
    parse_interface,
    parse_node_info,
    parse_node_list,
    parse_topic_info,
    parse_topic_list,
)


def test_parse_node_list_sorts_and_deduplicates() -> None:
    nodes = parse_node_list(NODE_LIST + "/e_puck\nWARNING: something\n\n")
    assert nodes == ("/driver_manager", "/e_puck", "/robot_state_publisher")


def test_parse_topic_list_with_types() -> None:
    topics = parse_topic_list(TOPIC_LIST_STAMPED)
    by_name = {entry.name: entry.types for entry in topics}
    assert by_name["/cmd_vel"] == ("geometry_msgs/msg/TwistStamped",)
    assert by_name["/odom"] == ("nav_msgs/msg/Odometry",)
    assert [entry.name for entry in topics] == sorted(by_name)


def test_parse_topic_list_multiple_types_and_noise() -> None:
    topics = parse_topic_list("/x [a/msg/B, c/msg/D]\nnot a topic line\n/y []\n")
    assert topics[0].types == ("a/msg/B", "c/msg/D")
    assert topics[1].types == ()


def test_parse_topic_info_subscription_qos() -> None:
    detail = parse_topic_info("/cmd_vel", TOPIC_INFO_CMD_VEL)
    assert detail.type_name == "geometry_msgs/msg/TwistStamped"
    assert detail.publisher_count == 0
    assert detail.subscription_count == 1
    assert len(detail.endpoints) == 1
    endpoint = detail.endpoints[0]
    assert endpoint.node_name == "e_puck"
    assert endpoint.node_namespace == "/"
    assert endpoint.endpoint_type == "SUBSCRIPTION"
    assert endpoint.reliability == "RELIABLE"
    assert endpoint.durability == "VOLATILE"
    assert endpoint.history == "KEEP_LAST"
    assert endpoint.depth == 10


def test_parse_topic_info_multiple_endpoints_and_unknown_history() -> None:
    detail = parse_topic_info("/odom", TOPIC_INFO_ODOM)
    assert detail.publisher_count == 1
    assert detail.subscription_count == 2
    assert [ep.endpoint_type for ep in detail.endpoints] == ["PUBLISHER", "SUBSCRIPTION"]
    assert detail.endpoints[0].reliability == "BEST_EFFORT"
    assert detail.endpoints[0].depth == 1
    assert detail.endpoints[1].history == "UNKNOWN"
    assert detail.endpoints[1].depth is None
    assert detail.endpoints[1].durability == "TRANSIENT_LOCAL"


def test_parse_topic_info_without_endpoints() -> None:
    detail = parse_topic_info("/clock", TOPIC_INFO_EMPTY)
    assert detail.type_name == "rosgraph_msgs/msg/Clock"
    assert detail.endpoints == ()


def test_parse_topic_info_empty_output() -> None:
    detail = parse_topic_info("/clock", "")
    assert detail.type_name is None
    assert detail.publisher_count is None
    assert detail.subscription_count is None


def test_parse_node_info_sections() -> None:
    detail = parse_node_info("/e_puck", NODE_INFO_EPUCK)
    assert detail.sections["subscribers"] == (("/cmd_vel", "geometry_msgs/msg/TwistStamped"),)
    assert ("/ps0", "sensor_msgs/msg/Range") in detail.sections["publishers"]
    assert detail.sections["service_clients"] == ()
    assert set(detail.sections) == {
        "subscribers",
        "publishers",
        "service_servers",
        "service_clients",
        "action_servers",
        "action_clients",
    }


def test_parse_interface_drops_comments() -> None:
    lines = parse_interface(INTERFACE_TWIST_STAMPED)
    assert lines[0] == "std_msgs/Header header"
    assert all("#" not in line for line in lines)
    assert "\t\tfloat64 z" in lines


def test_parse_interface_is_bounded() -> None:
    text = "\n".join(f"float64 f{i}" for i in range(MAX_INTERFACE_LINES + 50))
    assert len(parse_interface(text)) == MAX_INTERFACE_LINES

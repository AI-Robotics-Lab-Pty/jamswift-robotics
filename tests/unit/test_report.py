import json
from io import StringIO
from pathlib import Path

from helpers import (
    TOPIC_LIST_TWIST,
    FakeRunner,
    failed,
    ok,
    stamped_runner,
)
from robotics_diagnostics.__main__ import EXIT_OK, EXIT_REPORT_ERRORS, main
from robotics_diagnostics.commands import CommandFailure, ensure_allowed
from robotics_diagnostics.redaction import REDACTED_PATH, redact_paths
from robotics_diagnostics.render import render_json, render_markdown
from robotics_diagnostics.report import MAX_NODE_DETAILS, collect_report

ENV = {"ROS_DISTRO": "jazzy", "ROS_DOMAIN_ID": "0"}


def test_full_report_for_twist_stamped_graph() -> None:
    runner = stamped_runner()
    report = collect_report(runner, ENV, timeout_s=2.0)
    findings = report.findings
    assert findings.cmd_vel_variant == "TwistStamped"
    assert findings.cmd_vel_type == "geometry_msgs/msg/TwistStamped"
    assert findings.odom_present
    assert findings.odom_type_matches
    assert findings.clock_present
    assert findings.clock_type_matches
    assert findings.tf_present
    assert findings.tf_type_matches
    assert findings.tf_static_present
    assert findings.sensor_topics == ("/ps0", "/scan")
    assert report.ros_environment == {
        "ROS_DISTRO": "jazzy",
        "ROS_DOMAIN_ID": "0",
        "RMW_IMPLEMENTATION": None,
    }
    assert report.packages == {"webots_ros2_driver": True, "webots_ros2_epuck": True}
    assert "geometry_msgs/msg/TwistStamped" in report.interfaces
    assert "nav_msgs/msg/Odometry" in report.interfaces
    assert [detail.name for detail in report.topic_details][:6] == [
        "/cmd_vel",
        "/odom",
        "/clock",
        "/tf",
        "/tf_static",
        "/scan",
    ]
    assert report.errors == ()
    assert set(runner.timeouts) == {2.0}
    for call in runner.calls:
        assert ensure_allowed(call) == call


def test_report_for_twist_graph_with_missing_topics() -> None:
    runner = FakeRunner(
        {
            ("ros2", "node", "list"): ok(("ros2", "node", "list"), "/e_puck\n"),
            ("ros2", "topic", "list", "-t"): ok(("ros2", "topic", "list", "-t"), TOPIC_LIST_TWIST),
        }
    )
    report = collect_report(runner, {}, timeout_s=1.0)
    findings = report.findings
    assert findings.cmd_vel_variant == "Twist"
    assert not findings.clock_present
    assert not findings.clock_type_matches
    assert not findings.tf_present
    assert findings.sensor_topics == ()
    assert report.ros_environment["ROS_DISTRO"] is None
    assert report.packages == {"webots_ros2_driver": False, "webots_ros2_epuck": False}
    assert report.has_errors


def test_missing_cmd_vel_and_ambiguous_type() -> None:
    args = ("ros2", "topic", "list", "-t")
    missing = collect_report(FakeRunner({args: ok(args, "/rosout [rcl_interfaces/msg/Log]\n")}), {})
    assert missing.findings.cmd_vel_variant == "missing"
    assert missing.findings.cmd_vel_type is None
    ambiguous_out = "/cmd_vel [geometry_msgs/msg/Twist, geometry_msgs/msg/TwistStamped]\n"
    ambiguous = collect_report(FakeRunner({args: ok(args, ambiguous_out)}), {})
    assert ambiguous.findings.cmd_vel_variant == "ambiguous"
    other = collect_report(FakeRunner({args: ok(args, "/cmd_vel [std_msgs/msg/String]\n")}), {})
    assert other.findings.cmd_vel_variant == "other"


def test_ros2_not_found_stops_after_first_command() -> None:
    args = ("ros2", "node", "list")
    runner = FakeRunner({args: failed(args, CommandFailure.NOT_FOUND, code=None)})
    report = collect_report(runner, {})
    assert runner.calls == [args]
    assert len(report.errors) == 1
    assert report.errors[0].failure == "not_found"
    assert report.nodes == ()
    assert report.packages == {"webots_ros2_driver": None, "webots_ros2_epuck": None}


def test_timeout_is_recorded_without_crashing() -> None:
    node_args = ("ros2", "node", "list")
    topic_args = ("ros2", "topic", "list", "-t")
    runner = FakeRunner(
        {
            node_args: failed(node_args, CommandFailure.TIMEOUT, code=None),
            topic_args: ok(topic_args, TOPIC_LIST_TWIST),
        }
    )
    report = collect_report(runner, {})
    timeouts = [error for error in report.errors if error.failure == "timeout"]
    assert len(timeouts) == 1
    assert timeouts[0].command == "ros2 node list"
    assert timeouts[0].message == "Command timed out."
    assert report.findings.cmd_vel_variant == "Twist"


def test_error_messages_redact_paths() -> None:
    args = ("ros2", "node", "list")
    stderr = "failed to load /home/someone/ws/install/lib/x.so and C:\\Users\\someone\\x"
    runner = FakeRunner({args: failed(args, CommandFailure.NONZERO_EXIT, stderr)})
    report = collect_report(runner, {})
    message = report.errors[0].message
    assert "someone" not in message
    assert REDACTED_PATH in message


def test_package_prefix_paths_are_not_reported() -> None:
    report = collect_report(stamped_runner(), ENV)
    rendered = render_json(report) + render_markdown(report)
    assert "/opt/ros" not in rendered
    assert "someone" not in rendered


def test_invalid_names_from_graph_are_skipped_and_recorded() -> None:
    args = ("ros2", "node", "list")
    runner = FakeRunner({args: ok(args, "/good_node\n/bad;node\n")})
    report = collect_report(runner, {})
    assert ("ros2", "node", "info", "/bad;node") not in runner.calls
    assert any(error.failure == "invalid_argument" for error in report.errors)


def test_node_details_are_bounded() -> None:
    args = ("ros2", "node", "list")
    nodes = "".join(f"/node_{index}\n" for index in range(MAX_NODE_DETAILS + 5))
    runner = FakeRunner({args: ok(args, nodes)})
    collect_report(runner, {})
    info_calls = [call for call in runner.calls if call[:3] == ("ros2", "node", "info")]
    assert len(info_calls) == MAX_NODE_DETAILS


def test_redact_paths_keeps_topic_names() -> None:
    text = "/cmd_vel /odom ~/.local/share/fix /opt/ros/jazzy/lib /usr/bin/python3"
    redacted = redact_paths(text)
    assert redacted.startswith("/cmd_vel /odom ")
    assert "/opt" not in redacted
    assert "~/" not in redacted
    assert "/usr" not in redacted


def test_render_markdown_and_json() -> None:
    report = collect_report(stamped_runner(), ENV)
    markdown = render_markdown(report)
    assert "| /cmd_vel variant | TwistStamped |" in markdown
    assert "## Errors" in markdown
    payload = json.loads(render_json(report))
    assert payload["read_only"] is True
    assert payload["findings"]["cmd_vel_variant"] == "TwistStamped"
    assert "note" in payload


def test_main_writes_markdown_to_stdout() -> None:
    out = StringIO()
    code = main([], runner=stamped_runner(), environment=ENV, stdout=out)
    assert code == EXIT_OK
    assert out.getvalue().startswith("# ROS 2 runtime diagnostic report")


def test_main_json_and_error_exit_code() -> None:
    args = ("ros2", "node", "list")
    runner = FakeRunner({args: failed(args, CommandFailure.NOT_FOUND, code=None)})
    out = StringIO()
    code = main(["--format", "json"], runner=runner, environment={}, stdout=out)
    assert code == EXIT_REPORT_ERRORS
    assert json.loads(out.getvalue())["errors"][0]["failure"] == "not_found"


def test_main_writes_output_file(tmp_path: Path) -> None:
    target = tmp_path / "report.md"
    code = main(["--output", str(target)], runner=stamped_runner(), environment=ENV)
    assert code == EXIT_OK
    assert target.read_text(encoding="utf-8").startswith("# ROS 2 runtime diagnostic report")

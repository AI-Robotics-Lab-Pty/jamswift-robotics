import json
from dataclasses import asdict

from robotics_diagnostics.report import DiagnosticReport

UNVERIFIED_NOTE = (
    "This report lists what the ROS 2 graph advertised when the tool ran. "
    "It does not prove that commands move the robot or that the simulation behaves correctly."
)


def render_json(report: DiagnosticReport) -> str:
    payload = asdict(report)
    payload["note"] = UNVERIFIED_NOTE
    return json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False)


def _cell(value: object) -> str:
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value).replace("|", "\\|")


def render_markdown(report: DiagnosticReport) -> str:
    lines: list[str] = [
        "# ROS 2 runtime diagnostic report",
        "",
        f"- Tool version: {report.tool_version}",
        f"- Read-only: {_cell(report.read_only)}",
        f"- Note: {UNVERIFIED_NOTE}",
        "",
        "## ROS environment",
        "",
        "| Variable | Value |",
        "| --- | --- |",
    ]
    lines.extend(f"| {name} | {_cell(value)} |" for name, value in report.ros_environment.items())

    findings = report.findings
    lines += [
        "",
        "## Findings",
        "",
        "| Check | Result |",
        "| --- | --- |",
        f"| /cmd_vel type | {_cell(findings.cmd_vel_type)} |",
        f"| /cmd_vel variant | {findings.cmd_vel_variant} |",
        f"| /odom present | {_cell(findings.odom_present)} |",
        f"| /odom is nav_msgs/msg/Odometry | {_cell(findings.odom_type_matches)} |",
        f"| /clock present | {_cell(findings.clock_present)} |",
        f"| /clock is rosgraph_msgs/msg/Clock | {_cell(findings.clock_type_matches)} |",
        f"| /tf present | {_cell(findings.tf_present)} |",
        f"| /tf is tf2_msgs/msg/TFMessage | {_cell(findings.tf_type_matches)} |",
        f"| /tf_static present | {_cell(findings.tf_static_present)} |",
        f"| Sensor topics | {_cell(', '.join(findings.sensor_topics) or None)} |",
        "",
        "## Nodes",
        "",
    ]
    lines.extend(f"- `{node}`" for node in report.nodes)
    if not report.nodes:
        lines.append("- none discovered")

    lines += ["", "## Topics", "", "| Topic | Types |", "| --- | --- |"]
    lines.extend(f"| `{entry.name}` | {_cell(', '.join(entry.types))} |" for entry in report.topics)

    lines += ["", "## Topic details and QoS", ""]
    for detail in report.topic_details:
        lines += [
            f"### `{detail.name}`",
            "",
            f"- Type: {_cell(detail.type_name)}",
            f"- Publishers: {_cell(detail.publisher_count)}",
            f"- Subscriptions: {_cell(detail.subscription_count)}",
            "",
            "| Node | Namespace | Endpoint | Reliability | Durability | History | Depth |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        lines.extend(
            f"| {_cell(ep.node_name)} | {_cell(ep.node_namespace)} | {_cell(ep.endpoint_type)} "
            f"| {_cell(ep.reliability)} | {_cell(ep.durability)} | {_cell(ep.history)} "
            f"| {_cell(ep.depth)} |"
            for ep in detail.endpoints
        )
        lines.append("")

    lines += ["## Node interfaces", ""]
    for node in report.node_details:
        lines.append(f"### `{node.name}`")
        lines.append("")
        for section, entries in node.sections.items():
            rendered = ", ".join(f"`{name}` ({type_name})" for name, type_name in entries)
            lines.append(f"- {section}: {rendered or 'none'}")
        lines.append("")

    lines += ["## Message definitions", ""]
    for type_name, definition in report.interfaces.items():
        lines += [f"### {type_name}", "", "```text", *definition, "```", ""]

    lines += ["## Packages", "", "| Package | Present |", "| --- | --- |"]
    lines.extend(f"| {name} | {_cell(present)} |" for name, present in report.packages.items())

    lines += ["", "## Errors", ""]
    if report.errors:
        lines.extend(
            f"- `{error.command}`: {error.failure} - {error.message}" for error in report.errors
        )
    else:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)

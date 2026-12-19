import re
from dataclasses import dataclass, field
from typing import Final

MAX_INTERFACE_LINES: Final = 200

_TOPIC_LINE: Final = re.compile(r"^(?P<name>/\S*)\s+\[(?P<types>[^\]]*)\]\s*$")
_COUNT_LINE: Final = re.compile(r"^(?P<label>Publisher|Subscription) count:\s*(?P<count>\d+)\s*$")
_HISTORY_LINE: Final = re.compile(r"^(?P<policy>[A-Z_]+)\s*(?:\((?P<depth>\d+)\))?$")
_NODE_SECTION: Final = re.compile(r"^\s{2}(?P<section>[A-Za-z ]+):\s*$")
_NODE_ENTRY: Final = re.compile(r"^\s{4}(?P<name>/\S+):\s*(?P<type>\S+)\s*$")

NODE_SECTIONS: Final = {
    "Subscribers": "subscribers",
    "Publishers": "publishers",
    "Service Servers": "service_servers",
    "Service Clients": "service_clients",
    "Action Servers": "action_servers",
    "Action Clients": "action_clients",
}


@dataclass(frozen=True, slots=True)
class TopicEntry:
    name: str
    types: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Endpoint:
    node_name: str | None
    node_namespace: str | None
    endpoint_type: str | None
    reliability: str | None
    durability: str | None
    history: str | None
    depth: int | None


@dataclass(frozen=True, slots=True)
class TopicDetail:
    name: str
    type_name: str | None
    publisher_count: int | None
    subscription_count: int | None
    endpoints: tuple[Endpoint, ...]


@dataclass(frozen=True, slots=True)
class NodeDetail:
    name: str
    sections: dict[str, tuple[tuple[str, str], ...]] = field(default_factory=dict)


def parse_node_list(output: str) -> tuple[str, ...]:
    nodes = [line.strip() for line in output.splitlines() if line.strip().startswith("/")]
    return tuple(sorted(dict.fromkeys(nodes)))


def parse_topic_list(output: str) -> tuple[TopicEntry, ...]:
    entries: dict[str, TopicEntry] = {}
    for line in output.splitlines():
        match = _TOPIC_LINE.match(line.strip())
        if match is None:
            continue
        types = tuple(part.strip() for part in match.group("types").split(",") if part.strip())
        entries[match.group("name")] = TopicEntry(match.group("name"), types)
    return tuple(entries[name] for name in sorted(entries))


def parse_topic_info(topic: str, output: str) -> TopicDetail:
    type_name: str | None = None
    counts: dict[str, int] = {}
    endpoints: list[Endpoint] = []
    current: dict[str, str] | None = None
    for raw in output.splitlines():
        line = raw.strip()
        if not line:
            continue
        count_match = _COUNT_LINE.match(line)
        if count_match is not None:
            counts[count_match.group("label")] = int(count_match.group("count"))
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key = key.strip()
        value = value.strip()
        if key == "Type" and current is None:
            type_name = value or None
        elif key == "Node name":
            if current is not None:
                endpoints.append(_endpoint(current))
            current = {"Node name": value}
        elif current is not None:
            current[key] = value
    if current is not None:
        endpoints.append(_endpoint(current))
    return TopicDetail(
        name=topic,
        type_name=type_name,
        publisher_count=counts.get("Publisher"),
        subscription_count=counts.get("Subscription"),
        endpoints=tuple(endpoints),
    )


def _endpoint(values: dict[str, str]) -> Endpoint:
    history: str | None = None
    depth: int | None = None
    raw_history = values.get("History (Depth)")
    if raw_history:
        match = _HISTORY_LINE.match(raw_history)
        if match is not None:
            history = match.group("policy")
            depth = int(match.group("depth")) if match.group("depth") else None
        else:
            history = raw_history
    return Endpoint(
        node_name=values.get("Node name") or None,
        node_namespace=values.get("Node namespace") or None,
        endpoint_type=values.get("Endpoint type") or None,
        reliability=values.get("Reliability") or None,
        durability=values.get("Durability") or None,
        history=history,
        depth=depth,
    )


def parse_node_info(node: str, output: str) -> NodeDetail:
    sections: dict[str, list[tuple[str, str]]] = {}
    current: str | None = None
    for line in output.splitlines():
        section_match = _NODE_SECTION.match(line)
        if section_match is not None:
            current = NODE_SECTIONS.get(section_match.group("section").strip())
            if current is not None:
                sections.setdefault(current, [])
            continue
        entry_match = _NODE_ENTRY.match(line)
        if entry_match is not None and current is not None:
            sections[current].append((entry_match.group("name"), entry_match.group("type")))
    return NodeDetail(node, {key: tuple(value) for key, value in sections.items()})


def parse_interface(output: str) -> tuple[str, ...]:
    lines: list[str] = []
    for raw in output.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        content = raw.split("#", 1)[0].rstrip()
        if content.strip():
            lines.append(content)
        if len(lines) >= MAX_INTERFACE_LINES:
            break
    return tuple(lines)

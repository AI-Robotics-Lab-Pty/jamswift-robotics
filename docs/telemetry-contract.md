# Telemetry Contract (Proposed)

Status: **Proposed**. Not implemented. Depends on verified ROS 2 interfaces
([ros2-interfaces.md](ros2-interfaces.md)) and on the Robot Bridge ROS 2
adapter (`jamswift-robot-bridge#6`).

## Ownership

| Item | Owner |
| --- | --- |
| ROS 2 topics, message types, frames and QoS of the virtual robots | `jamswift-robotics` |
| Robot Bridge telemetry schema (protocol v0.1) | `jamswift-robot-bridge` (canonical) |
| Mapping from ROS 2 data to Bridge telemetry fields | Proposed here; implemented by the Bridge ROS 2 adapter |

This document does not redefine the Bridge schema. Field names below refer to
the Bridge protocol v0.1 telemetry payload; the Bridge documentation is the
source of truth.

## Source value

Telemetry produced from ROS 2 data uses `"source": "ros2"`. The mock adapter
uses `"source": "mock"`. A consumer must never present `mock` telemetry as
simulation evidence.

## Odometry mapping

Input: latest `nav_msgs/msg/Odometry` from `/odom` (to verify).

| Bridge field | ROS 2 source | Conversion |
| --- | --- | --- |
| `odometry.x_m` | `pose.pose.position.x` | none (m) |
| `odometry.y_m` | `pose.pose.position.y` | none (m) |
| `odometry.theta_rad` | `pose.pose.orientation` (quaternion x, y, z, w) | yaw = atan2(2(w·z + x·y), 1 − 2(y² + z²)), normalized to (−π, π] |
| `odometry.linear_mps` | `twist.twist.linear.x` | none (m/s, body frame) |
| `odometry.angular_radps` | `twist.twist.angular.z` | none (rad/s) |

Required checks before mapping:

- `header.frame_id` is the expected odometry frame (for example `odom`) and
  `child_frame_id` is the expected body frame (for example `base_link`).
- All values are finite. A message with NaN or infinity is discarded and
  counted, never forwarded.

## Simulation time

- Source: `/clock` (`rosgraph_msgs/msg/Clock`), when `use_sim_time` is true.
- Proposed additional telemetry field for a later protocol minor version:
  `sim_time_s` (float seconds). Protocol v0.1 does not define it; adding it is
  a Bridge decision.
- Simulation time is informational. Command durations and watchdogs in the
  Bridge use the Bridge host's monotonic clock, not simulation time.

## Staleness rule (proposed)

- The adapter records the monotonic receipt time of each odometry message.
- If no odometry message arrived within a configurable window (proposed
  initial value 500 ms, to be tuned from the measured `/odom` rate), the
  telemetry is stale: the Bridge reports `odometry` as `null` or marks it stale
  according to its schema, and must not report motion completion based on it.
- Stale or missing telemetry never blocks a stop command.

## Evidence of motion

A command acknowledgement is not evidence of motion. Motion in the simulation
is considered observed only when odometry with `source: "ros2"` shows a pose
or velocity change consistent with the command, within the command window.
Such evidence must be recorded in an evidence file before any claim of
end-to-end operation.

## Open questions

- Exact `/odom` topic name, rate and QoS (reliability may be best effort).
- Whether the e-puck driver publishes `/tf` or only `/odom`.
- Which sensor topics should be included in a future telemetry version.

# Runtime Evidence Record

Copy this file to `evidence/YYYY-MM-DD-<short-topic>.md` and fill it in.
Remove user names, home and install paths, host names, IP addresses, tokens and
any other personal or machine-specific data before saving or sharing.

## Context

| Field | Value |
| --- | --- |
| Date | |
| Collected by | Project Owner |
| Procedure | `docs/runtime-verification.md` steps run: |
| Repository commit | |
| Simulation launched | yes / no |
| Movement commands sent | none (this procedure never sends any) |

## Versions

| Item | Value | Source |
| --- | --- | --- |
| ROS 2 distro | | `printenv ROS_DISTRO` |
| ROS_DOMAIN_ID | | `printenv ROS_DOMAIN_ID` |
| RMW implementation | | `printenv RMW_IMPLEMENTATION` |
| Webots | | Help > About |
| `ros-jazzy-webots-ros2` | | `apt-cache policy` |
| WSL2 version | | `wsl.exe --version` |
| WSL2 networking mode | | `.wslconfig` (read only) |
| Driver copy in use | system / local workaround | `ros2 pkg prefix` (path not recorded) |

## Graph

| Item | Observed |
| --- | --- |
| Nodes | |
| `/cmd_vel` type | Twist / TwistStamped / missing |
| `/cmd_vel` QoS (reliability, durability, depth) | |
| `/odom` type and rate | |
| `/clock` present, `use_sim_time` | |
| Frames from `/tf` | |
| Sensor topics | |
| Controller / driver nodes | |

## Diagnostic report

Attach or paste the sanitized output of
`python3 -m robotics_diagnostics --format markdown`.

## Observations and errors

Sanitized launch output excerpts and exact error messages.

## Conclusion

State only what the evidence shows. Mark anything not observed as
"Unverified".

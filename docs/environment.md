# Simulation Environment Baseline

Status labels follow the lab vocabulary: **Implemented**, **Demonstrated**,
**Proposed**, **Unverified**, **Deferred**. In this document **Reported** means
the value was stated by the Project Owner but has not been re-checked on the
current baseline.

Nothing in this document was measured by the tooling in this repository. Every
runtime fact below needs owner evidence collected with
[runtime-verification.md](runtime-verification.md).

## Hosts

| Component | Host | Expected version | Status |
| --- | --- | --- | --- |
| Webots | Windows 11 | R2027a | Reported, Unverified |
| ROS 2 | WSL2 Ubuntu 24.04 | Jazzy | Reported, Unverified |
| Python (ROS side) | WSL2 Ubuntu 24.04 system interpreter | 3.12 | Reported, Unverified |
| `webots_ros2` packages | WSL2 Ubuntu 24.04 | Unknown | Unverified - owner evidence required |
| e-puck example | `webots_ros2_epuck` | Unknown | Demonstrated earlier, Unverified on current baseline |
| WSL2 networking mode | Windows 11 | NAT or mirrored | Unverified - owner evidence required |

## Previously demonstrated behavior

- The e-puck example was launched with
  `ros2 launch webots_ros2_epuck robot_launch.py`.
- Basic movement of the virtual e-puck was demonstrated.
- The e-puck previously used `/cmd_vel` with
  `geometry_msgs/msg/TwistStamped`.

These are **Demonstrated** facts from an earlier session. They are not evidence
for the current baseline.

## Known compatibility workaround

A local, machine-specific copy of `webots_ros2_driver` exists outside this
repository (see [simulation-epuck.md](simulation-epuck.md#wsl-webots-compatibility-workaround)).
It is preserved as-is. This repository does not copy, modify or depend on it.

## Rules for this environment

- Do not reinstall Webots or ROS 2.
- Do not modify the workaround files or `PYTHONPATH`.
- Do not use `sudo` for diagnostics.
- All robotics is virtual. No physical robot is connected.
- Diagnostics in this repository are read-only. They never publish, call
  services, set parameters or launch processes.

## Python environments

| Environment | Purpose | Location |
| --- | --- | --- |
| Windows `.venv` | Development tools only (pytest, Ruff) for this repository | Repository root, ignored by Git |
| WSL2 system `python3` | Running the read-only diagnostic tool after sourcing ROS 2 | No virtual environment, no `pip install` |

The diagnostic tool uses only the Python standard library, so it runs with the
WSL2 system interpreter without installing anything.

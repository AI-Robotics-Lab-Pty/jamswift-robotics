# jamswift-robotics
Modular robotics framework built on ROS 2 Jazzy, integrating robot control, navigation, sensor processing, motion planning, and AI-driven autonomous behavior in virtual environments.

All robotics in this lab is virtual. No physical robot is connected.

## Status

| Capability | Status |
| --- | --- |
| Read-only ROS 2 diagnostic tool (`robotics_diagnostics`, RB-01, issue #1) | Implemented (unit tests with canned output); not yet run against a live graph |
| Runtime verification procedure | Implemented as documentation; owner execution pending |
| ROS 2 Jazzy on WSL2 Ubuntu 24.04 | Demonstrated earlier; Unverified on current baseline |
| Webots R2027a on Windows 11 | Reported; Unverified |
| e-puck simulation (`webots_ros2_epuck`) | Demonstrated earlier; Unverified on current baseline |
| `/cmd_vel` type (Twist vs TwistStamped), QoS, odometry, clock, frames | Unverified - owner evidence required |
| Telemetry contract (ROS 2 → Robot Bridge) | Proposed |
| ROS 2 packages, worlds, controllers | Deferred |
| Robot Bridge ROS 2 adapter | Not implemented (`jamswift-robot-bridge#6`) |
| Movement through the Bridge, end-to-end AI control | Not implemented, not verified |
| Navigation, Nav2, SLAM | Deferred |

## What this repository does not do (yet)

- No ROS 2 packages, launch files or worlds.
- No simulation launch, by tooling or tests.
- No movement commands. The diagnostic tool rejects `ros2 topic pub`,
  `service call`, `action send_goal`, `launch`, `run` and `param set` through
  an allowlist before anything executes.

## Development setup (Windows, PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

## Checks

```powershell
ruff check .
ruff format --check .
pytest
```

The tests use canned `ros2` output and never call ROS 2. GitHub Actions runs the
same checks on Ubuntu and Windows ([.github/workflows/ci.yml](.github/workflows/ci.yml));
run 50447204846 on commit 1176db2 passed on both. CI does not exercise ROS 2 or Webots.

## Running the diagnostic tool (owner, inside WSL2)

The tool uses only the Python standard library and the WSL2 system `python3`.
No virtual environment or `pip install` is needed in WSL2, and `PYTHONPATH` is
not changed:

```bash
source /opt/ros/jazzy/setup.bash
cd <repository>/src
python3 -m robotics_diagnostics --format markdown
```

Options: `--format markdown|json` and `--output <file>`. See
[docs/runtime-verification.md](docs/runtime-verification.md) for the full
procedure.

## Documentation

- [Environment baseline](docs/environment.md)
- [Runtime verification procedure](docs/runtime-verification.md)
- [Virtual e-puck simulation](docs/simulation-epuck.md)
- [ROS 2 interfaces to verify](docs/ros2-interfaces.md)
- [Telemetry contract (proposed)](docs/telemetry-contract.md)
- [Evidence template](evidence/TEMPLATE.md)

## Repository boundaries

This repository owns ROS 2 interfaces, worlds, controllers and simulation
procedures. The TCP/JSON protocol, command validation and the ROS 2 gateway
adapter belong to `jamswift-robot-bridge`. Inference and agents belong to
`jamswift-ai-core`. Architecture governance belongs to `jamswift-lab`.

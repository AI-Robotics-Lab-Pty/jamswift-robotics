# Runtime Verification Procedure

Owner-executed procedure to collect evidence about the current ROS 2 and Webots
baseline. Automated tooling in this repository does not run any of these
steps. Record the results in a copy of
[evidence/TEMPLATE.md](../evidence/TEMPLATE.md).

Every step is read-only except step 4, which launches the simulation. Launch it
only when you decide to. No step publishes movement commands.

## Prerequisites

- Windows 11 with Webots installed (do not reinstall).
- WSL2 Ubuntu 24.04 with ROS 2 Jazzy (do not reinstall).
- This repository available inside WSL2 (for example through a clone in the
  WSL2 file system, or through `/mnt/<drive>/...`).

## 1. Open a WSL shell and source ROS 2

```bash
source /opt/ros/jazzy/setup.bash
```

Use your normal shell setup. Do not change `PYTHONPATH` or the Webots
workaround for this procedure.

## 2. Confirm versions (read-only)

```bash
printenv ROS_DISTRO
printenv ROS_DOMAIN_ID
printenv RMW_IMPLEMENTATION
ros2 --help > /dev/null && echo "ros2 available"
python3 --version
lsb_release -ds
```

Optional, read-only package queries:

```bash
apt-cache policy ros-jazzy-webots-ros2
apt-cache policy ros-jazzy-webots-ros2-epuck
apt-cache policy ros-jazzy-webots-ros2-driver
```

On Windows, record the Webots version shown in **Help > About** in the Webots
window.

## 3. Diagnostic run without a simulation

Run the tool once before launching anything. It records which packages are
present and confirms that the tool itself works:

```bash
cd <repository>/src
python3 -m robotics_diagnostics --format markdown --output /tmp/ros2-report-idle.md
```

The tool imports from the current directory, so `PYTHONPATH` is not needed.
Exit code `0` means no command errors; `1` means the report lists errors (for
example `ros2` not found or a timeout). The report is still written.

## 4. Launch the e-puck (owner decision)

In a separate WSL terminal, only when you decide to run the simulation:

```bash
source /opt/ros/jazzy/setup.bash
ros2 launch webots_ros2_epuck robot_launch.py
```

Use the same launch procedure and workaround that worked before (see
[simulation-epuck.md](simulation-epuck.md)). Wait until the robot appears in
Webots. Do not send any velocity command.

## 5. Diagnostic run with the simulation

In the first terminal:

```bash
cd <repository>/src
python3 -m robotics_diagnostics --format markdown --output /tmp/ros2-report-epuck.md
python3 -m robotics_diagnostics --format json --output /tmp/ros2-report-epuck.json
```

The tool runs only these commands, each with a 15 s timeout:

| Command | Purpose |
| --- | --- |
| `ros2 node list` | Nodes |
| `ros2 topic list -t` | Topics and types |
| `ros2 topic info -v <topic>` | Publishers, subscribers and QoS for `/cmd_vel`, `/odom`, `/clock`, `/tf`, `/tf_static`, `/scan` and `sensor_msgs` topics |
| `ros2 interface show <type>` | Message definitions of the `/cmd_vel` and `/odom` types |
| `ros2 node info <node>` | Interfaces of up to 20 nodes |
| `ros2 pkg prefix webots_ros2_epuck` / `webots_ros2_driver` | Package presence (the path is not reported) |

Any other command is rejected by an allowlist before execution.

## 6. Manual read-only checks

These commands subscribe only. Stop each with `Ctrl+C` if it does not finish.

```bash
ros2 topic hz /odom
ros2 topic echo /odom --once
ros2 topic echo /clock --once
ros2 topic echo /tf --once
ros2 param get /e_puck use_sim_time
```

From `/tf`, record the `header.frame_id` and `child_frame_id` values (for
example `odom` and `base_link`). Use the node name reported by the diagnostic
tool if it is not `/e_puck`.

## 7. Evidence checklist

| Item | How to obtain | Result |
| --- | --- | --- |
| ROS 2 distribution | Step 2, `ROS_DISTRO` | Unverified - owner evidence required |
| Webots version | Webots **Help > About** | Unverified - owner evidence required |
| `webots_ros2` version | Step 2, `apt-cache policy` | Unverified - owner evidence required |
| Nodes | Report: Nodes | Unverified - owner evidence required |
| Topics | Report: Topics | Unverified - owner evidence required |
| `/cmd_vel` type: Twist or TwistStamped | Report: Findings | Unverified - owner evidence required |
| `/cmd_vel` QoS | Report: Topic details | Unverified - owner evidence required |
| Odometry topic, type, rate | Report + `ros2 topic hz /odom` | Unverified - owner evidence required |
| Simulation clock and `use_sim_time` | Report + step 6 | Unverified - owner evidence required |
| Sensors | Report: Sensor topics | Unverified - owner evidence required |
| Coordinate frames | Step 6, `/tf` | Unverified - owner evidence required |
| Controller availability | Launch output, report nodes | Unverified - owner evidence required |

## 8. Sanitizing evidence

Before sharing or committing a report:

- The tool redacts absolute paths in error messages and message definitions,
  and never prints package install paths.
- Review the launch output manually and remove user names, home paths, host
  names and IP addresses.
- Do not commit raw launch logs.

## 9. WSL2 and Windows connectivity (future Bridge deployment)

The Robot Bridge mock currently runs on Windows loopback. A future ROS 2 adapter
would run the Bridge inside WSL2, with AI Core on Windows connecting to it.
That path is **Unverified**.

Read-only checks (Windows PowerShell):

```powershell
wsl.exe --version
wsl.exe --status
Get-Content "$env:UserProfile\.wslconfig" -ErrorAction SilentlyContinue
```

Record whether `.wslconfig` sets `networkingMode` (`nat` or `mirrored`) and
`localhostForwarding`. Do not edit the file as part of this procedure.

Later loopback test (only after a separate approval, with the Bridge started
inside WSL2 by the owner):

1. Start the Bridge inside WSL2, bound to `127.0.0.1:8765`.
2. From WSL2: `ss -ltn | grep 8765` to confirm the listener is on loopback only.
3. From Windows PowerShell:
   `Test-NetConnection -ComputerName 127.0.0.1 -Port 8765`.
4. Record whether the connection succeeds. In NAT mode this relies on
   localhost forwarding; in mirrored mode loopback is shared.
5. Stop the Bridge. Never bind it to `0.0.0.0` to make the test pass.

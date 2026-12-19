# Virtual e-puck Simulation

Owner procedure for launching the existing `webots_ros2_epuck` example. This
repository does not launch simulations, does not contain ROS 2 packages yet and
never sends movement commands.

Status: **Demonstrated** earlier; **Unverified** on the current baseline.

## Launch (owner only)

1. Start Webots R2027a on Windows if your setup requires it to be running
   first (record which way worked previously).
2. In a WSL2 terminal:

   ```bash
   source /opt/ros/jazzy/setup.bash
   ros2 launch webots_ros2_epuck robot_launch.py
   ```

3. Wait for the e-puck world to load. Record the launch output in the evidence
   file after removing user names, paths and IP addresses.
4. Stop the simulation with `Ctrl+C` in the launch terminal.

Do not publish to `/cmd_vel` as part of this procedure. Movement tests require
separate owner authorization and go through the Robot Bridge.

## WSL Webots compatibility workaround

A previous session made the WSL2 → Windows Webots launch work with a local copy
of the driver package:

- Location (outside every repository): `~/.local/share/webots-wsl-fix/webots_ros2_driver`
- What it changes: the launcher reference from `mingw64` to `ucrt64`, and the
  shell environment that makes ROS 2 use this copy.

Rules:

- Preserve it as-is. Do not delete, overwrite, copy or commit it.
- Do not reinstall Webots or ROS 2 to "fix" the launch.
- Do not change `PYTHONPATH` as part of new procedures. Keep whatever shell
  setup already makes the workaround work.
- If the launch fails, record the exact error (sanitized) and diagnose before
  changing anything. Changes to the workaround need owner approval.

The read-only diagnostic tool reports whether `webots_ros2_driver` is visible
to ROS 2 but does not reveal which copy is used. To check that manually:

```bash
ros2 pkg prefix webots_ros2_driver
```

Record only whether the result is the system install or the local copy, not
the full path.

## Reproducibility record

For each launch, record in the evidence file:

| Field | Example |
| --- | --- |
| Date | YYYY-MM-DD |
| Webots version | from Help > About |
| ROS 2 distro | `jazzy` |
| `webots_ros2` version | from `apt-cache policy` |
| Driver copy in use | system or local workaround |
| Launch command | `ros2 launch webots_ros2_epuck robot_launch.py` |
| Result | loaded / failed (sanitized error) |
| Diagnostic report | attached, sanitized |

## Not in scope

- Custom worlds, controllers or ROS 2 packages (Deferred).
- Navigation, Nav2, SLAM (Deferred).
- Movement through the Robot Bridge ROS 2 adapter (`jamswift-robot-bridge#6`,
  not implemented).

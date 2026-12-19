# ROS 2 Interfaces to Verify

This repository owns the ROS 2 interfaces of the virtual robots. The Robot
Bridge (`jamswift-robot-bridge`) consumes them through its ROS 2 adapter, which
is not implemented yet.

Every entry below is **Unverified - owner evidence required** until confirmed
with [runtime-verification.md](runtime-verification.md).

## Expected e-puck interfaces

| Interface | Expected type | Direction (robot side) | Notes |
| --- | --- | --- | --- |
| `/cmd_vel` | `geometry_msgs/msg/TwistStamped` (previously observed) or `geometry_msgs/msg/Twist` | Subscribed | Confirm the exact type and QoS. Do not assume Twist. |
| `/odom` | `nav_msgs/msg/Odometry` | Published | Pose and velocity in the `odom` frame. |
| `/clock` | `rosgraph_msgs/msg/Clock` | Published by the simulation | Simulation time; check `use_sim_time`. |
| `/tf`, `/tf_static` | `tf2_msgs/msg/TFMessage` | Published | Expected frames `odom` → `base_link`. |
| Distance sensors | `sensor_msgs/msg/Range` (for example `/ps0`…`/ps7`) | Published | Names vary by driver version. |
| Other sensors | `sensor_msgs/msg/LaserScan`, `Illuminance`, `Image` | Published | Record whichever exist. |

## Conventions

- Units: SI (m, rad, s, m/s, rad/s), per REP 103.
- Axes: x forward, y left, z up. Positive angular z turns left
  (counter-clockwise seen from above).
- Frames: `odom` (world-fixed, continuous), `base_link` (robot body), per
  REP 105.
- Time: simulation time from `/clock` when `use_sim_time` is true.

## e-puck reference kinematics (to verify)

Reference values commonly quoted for the e-puck model. They are **not**
measured in this environment.

| Parameter | Symbol | Reference value |
| --- | --- | --- |
| Wheel radius | r | 0.0205 m |
| Axle length (wheel separation) | L | 0.052 m |
| Maximum wheel angular speed | ω_max | 6.28 rad/s |
| Implied maximum linear speed | r · ω_max | ≈ 0.129 m/s |
| Implied maximum in-place yaw rate | r · ω_max / (L/2) | ≈ 4.95 rad/s |

Differential-drive relation for body linear speed `v` and yaw rate `w`:

```text
w_right = (v + w * L / 2) / r
w_left  = (v - w * L / 2) / r
```

## Wheel speeds implied by the provisional Bridge limits

Robot Bridge protocol v0.1 commands are either pure linear (forward/backward)
or pure rotation (left/right), never both at once.

| Case | v (m/s) | w (rad/s) | w_left (rad/s) | w_right (rad/s) | Fraction of ω_max |
| --- | --- | --- | --- | --- | --- |
| Provisional max linear | 0.10 | 0 | 4.878 | 4.878 | 77.7 % |
| Mock test linear | 0.05 | 0 | 2.439 | 2.439 | 38.8 % |
| Provisional max angular | 0 | 1.0 | -1.268 | 1.268 | 20.2 % |
| Mock test angular | 0 | 0.5 | -0.634 | 0.634 | 10.1 % |

Worked example (max linear): `0.10 / 0.0205 = 4.878 rad/s`.
Worked example (max angular): `1.0 * 0.026 / 0.0205 = 1.268 rad/s`.

If the reference values hold, all provisional limits stay below the wheel speed
limit. This must be validated against the real simulation driver before the
ROS 2 adapter is enabled: confirm r, L and ω_max from the driver or the robot
model, and check that the driver does not clamp or rescale commands.

## Duration and stop

The Bridge limits each command to at most 3000 ms. Its future ROS 2 adapter is
expected to stop by publishing a zero velocity (not implemented). Whether the e-puck driver also stops when `/cmd_vel` messages
cease (a driver-side timeout) is **Unverified**. The Bridge must not rely on
it.

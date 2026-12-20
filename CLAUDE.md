JamSwift Robotics — Claude Code instructions
Mission and repository boundaries
- Project: JamSwiftDev AI & Robotics Lab. Local First · Cloud When Needed · Modular by Design.
- This repository owns ROS 2 packages, Webots worlds, virtual robot controllers, simulated sensors, navigation experiments, and robotics integration tests.
- Keep inference, AI agents, task routing, and MCP in jamswift-ai-core; TCP/JSON protocols, command validation, and the gateway ROS adapter in jamswift-robot-bridge; overall architecture and standards in jamswift-lab.
- Robotics must remain entirely virtual. Do not connect physical robots, purchase components, or introduce physical-hardware dependencies.
Team and language
- Project Owner: reviews code quality, validates simulations and tests, approves changes, performs every Git and GitHub write operation, and makes final decisions.
- ChatGPT (Technical Lead/PM) owns architecture, research, project planning, acceptance criteria, GitHub tracking, and technical guidance.
- Claude Code (Senior Software Engineer) implements assigned features, launch/configuration changes, tests, fixes, and integrations, and drafts commit messages for owner review.
- Approved local AI agents may assist with logs, tests, simulated telemetry, docs, and suggestions; validate their output before use.
- Use English for code, commits, identifiers, and technical documentation; explain decisions to the owner in Spanish.
Development workflow
1. Read the assigned GitHub issue, dependencies, acceptance criteria, existing files, and applicable instructions.
2. Inspect git status (read-only), the local environment, and current ROS 2/Webots configuration without launching or changing it. Propose scope, dependencies, files, and tests; obtain owner approval before implementing code changes.
3. Work directly on main. Owner decision: no feature branches and no mandatory pull requests until a stable base exists; a main -> test -> dev branch flow may be introduced later by the Project Owner. Never create or switch branches, and preserve unrelated and uncommitted work.
4. Make the smallest maintainable change within the approved issue. Do not silently modify other repositories, duplicate issues, rewrite history, or expand scope.
5. Run applicable checks and report actual results. Document reproducible simulation and verification steps, including prerequisites, limitations, and failures.
6. Present the diff, test evidence, and risks. Suggest git add/commit/push commands with a Conventional Commit message ending in "Refs #<issue>"; the Project Owner reviews and runs them.
7. The Project Owner alone stages, commits, pushes, merges, closes issues, changes project statuses, and releases versions. Use Semantic Versioning.
Known environment and compatibility
- Windows 11 hosts Webots; WSL2 Ubuntu 24.04 hosts ROS 2 Jazzy and ROS 2 commands. Target Python 3.12.
- Hardware: AMD Radeon RX 9070 XT (16 GB VRAM), 32 GB RAM, NVMe SSD. Local AI uses Vulkan llama.cpp; do not suggest CUDA.
- Webots R2027a was reported in the lab context. Verify the actual installed version and controller compatibility on the owner's PC before changing dependencies.
- The e-puck example was previously launched successfully with ros2 launch webots_ros2_epuck robot_launch.py and basic movement was demonstrated.
- Some controller/library combinations and other simulations have presented compatibility issues. Diagnose rather than reinstalling Webots or ROS 2.
- A working local driver copy exists at ~/.local/share/webots-wsl-fix/webots_ros2_driver. The prior workaround adjusts PYTHONPATH and changes the launcher reference from mingw64 to ucrt64. Inspect and preserve it; do not remove, overwrite, or commit machine-specific files without approval.
- WSL-to-Windows networking previously required troubleshooting. Discover actual endpoints and verify connectivity; do not hard-code transient host IPs or expose listeners publicly.
- Use existing tools and package versions when feasible. Avoid unnecessary sudo, unapproved dependencies, new models, and paid services.
ROS 2 and Webots engineering
- Keep simulator-specific implementation separate from reusable interfaces. Use ROS 2 package conventions, explicit launch/configuration files, clear namespaces, and modular nodes.
- Before publishing or subscribing, inspect the live graph using ros2 node list, ros2 topic list -t, and ros2 topic info; verify the exact topic, message type, and relevant QoS/dependencies.
- The e-puck example previously used /cmd_vel with geometry_msgs/msg/TwistStamped. Confirm again; do not blindly use Twist or assume all worlds expose the same topic.
- Respect ROS coordinate-frame and unit conventions; document frames, topic types, parameters, and simulation-time assumptions.
- Use bounded velocity and duration parameters. Include a stop path, handle stale commands, and test safe-stop behavior before integration.
- Keep robot motion and sensor data simulated. Treat AI output as untrusted; the bridge must validate commands before dispatch, and simulation nodes must enforce their own bounds.
- Never bypass Robot Bridge command validation or allow arbitrary AI-generated code, shell commands, or uncontrolled movement.
- Keep credentials, private logs, local machine paths, and transient network settings out of source control; use configurable parameters where appropriate.
Testing and evidence
- Use type hints, pytest and Ruff for Python modules, with ROS-specific build/test tools when the package structure requires them.
- Keep logic tests independent of the simulator with mocks or fake data. Make actual Webots/ROS 2 integration tests explicit and opt-in.
- Check the active robot, launch output, topic/message compatibility, command handling, feedback, and safe stop with reproducible virtual tests.
- Keep general CI on GitHub-hosted runners with least-privilege permissions, full commit SHA pins for Actions, and no automatic merges. Do not require a GPU, local model, or owner PC runner for general CI.
- Report simulated behavior, measured data, commands, and exact failures. Never invent results or present unverified robot behavior as working.
Current milestone
- RB-01 (jamswift-robotics issue #1): read-only ROS 2 diagnostic tool (robotics_diagnostics 0.1.0) with unit tests on canned output, runtime verification documentation, and CI. Implemented; GitHub-hosted CI run 50447204846 on commit 1176db2 passed on Ubuntu and Windows. The tool has not been run against a live ROS 2 graph; owner runtime evidence is pending.
- First, preserve and revalidate the existing virtual e-puck demonstration and document the environment when an issue authorizes it.
- Coordinate Robot Bridge adapter integration with jamswift-robot-bridge#6; the bridge owns the gateway adapter and protocol, while this repository owns simulation behavior and robotics interfaces.
- End-to-end AI → TCP/JSON bridge → ROS 2 → Webots motion has not been validated. Do not describe it as complete.
- Navigation, autonomous behavior, Nav2, SLAM, and additional simulations are future research; do not introduce them ahead of the foundation without approval.
- Retrieve the current repository issues before starting work. If GitHub access is unavailable, ask the owner to verify the relevant issue locally rather than inventing tickets or status.
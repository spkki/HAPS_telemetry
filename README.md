# HAP Telemetry

The telemetry logger records GPS and IMU ROS messages as JSON Lines, with one
record per received message. The file is appended to while the logger runs.

From the workspace, source ROS 2 and the built workspace:

```bash
cd ~/hap_ws
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```

Start the logger and sensors together:

```bash
ros2 launch hap_telemetry telemetry.launch.py \
  output_file:=/home/group6/hap_ws/telemetry.jsonl
```

The launch file starts the sensor publishers and logger. Running
`ros2 run hap_telemetry telemetry_logger` starts only the logger; it will not
write sensor records unless GPS and IMU publishers are running. To watch the
log as it grows:

```bash
tail -f ~/hap_ws/telemetry.jsonl
```
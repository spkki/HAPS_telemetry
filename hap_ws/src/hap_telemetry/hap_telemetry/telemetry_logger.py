"""Log sensor ROS messages as JSON Lines records."""

import datetime
import json
import math
import os

import rclpy
from rclpy.node import Node

from sensor_msgs.msg import (
    FluidPressure,
    Imu,
    NavSatFix,
    RelativeHumidity,
    Temperature,
)


def _finite_or_none(value):
    value = float(value)
    return value if math.isfinite(value) else None


def _header_data(header):
    return {
        'stamp': {
            'sec': header.stamp.sec,
            'nanosec': header.stamp.nanosec,
        },
        'frame_id': header.frame_id,
    }


class TelemetryLogger(Node):
    """Subscribe to telemetry topics and append records to a JSONL file."""

    def __init__(self):
        """Initialize subscriptions and open the configured log file."""
        super().__init__('telemetry_logger')

        self.declare_parameter('output_file', 'telemetry.jsonl')
        self.declare_parameter('gps_topic', '/gps/fix')
        self.declare_parameter('imu_topic', '/imu/data')
        self.declare_parameter(
            'pressure_topic', '/barometer/pressure'
        )
        self.declare_parameter(
            'temperature_topic', '/barometer/temperature'
        )
        self.declare_parameter('humidity_topic', '/barometer/humidity')

        output_file = os.path.expanduser(
            self.get_parameter('output_file').value
        )
        self.log_file = open(output_file, 'a', encoding='utf-8', buffering=1)

        gps_topic = self.get_parameter('gps_topic').value
        imu_topic = self.get_parameter('imu_topic').value
        pressure_topic = self.get_parameter('pressure_topic').value
        temperature_topic = self.get_parameter('temperature_topic').value
        humidity_topic = self.get_parameter('humidity_topic').value

        self.gps_subscription = self.create_subscription(
            NavSatFix, gps_topic, self._log_gps, 10
        )
        self.imu_subscription = self.create_subscription(
            Imu, imu_topic, self._log_imu, 10
        )
        self.pressure_subscription = self.create_subscription(
            FluidPressure, pressure_topic, self._log_pressure, 10
        )
        self.temperature_subscription = self.create_subscription(
            Temperature, temperature_topic, self._log_temperature, 10
        )
        self.humidity_subscription = self.create_subscription(
            RelativeHumidity, humidity_topic, self._log_humidity, 10
        )

        self.get_logger().info(
            f'Logging GPS from {gps_topic}, IMU from {imu_topic}, and '
            f'barometer topics {pressure_topic}, {temperature_topic}, '
            f'{humidity_topic} to {output_file}'
        )

    def _write_record(self, sensor, header, data):
        record = {
            'recorded_at': datetime.datetime.now(
                datetime.timezone.utc
            ).isoformat(),
            'sensor': sensor,
            'header': _header_data(header),
            'data': data,
        }
        self.log_file.write(json.dumps(record, allow_nan=False) + '\n')

    def _log_gps(self, msg):
        self._write_record(
            'gps',
            msg.header,
            {
                'status': msg.status.status,
                'service': msg.status.service,
                'latitude': _finite_or_none(msg.latitude),
                'longitude': _finite_or_none(msg.longitude),
                'altitude': _finite_or_none(msg.altitude),
                'position_covariance': [
                    _finite_or_none(value)
                    for value in msg.position_covariance
                ],
                'position_covariance_type': msg.position_covariance_type,
            },
        )

    def _log_imu(self, msg):
        self._write_record(
            'imu',
            msg.header,
            {
                'orientation': {
                    'x': _finite_or_none(msg.orientation.x),
                    'y': _finite_or_none(msg.orientation.y),
                    'z': _finite_or_none(msg.orientation.z),
                    'w': _finite_or_none(msg.orientation.w),
                },
                'orientation_covariance': [
                    _finite_or_none(value)
                    for value in msg.orientation_covariance
                ],
                'angular_velocity': {
                    'x': _finite_or_none(msg.angular_velocity.x),
                    'y': _finite_or_none(msg.angular_velocity.y),
                    'z': _finite_or_none(msg.angular_velocity.z),
                },
                'angular_velocity_covariance': [
                    _finite_or_none(value)
                    for value in msg.angular_velocity_covariance
                ],
                'linear_acceleration': {
                    'x': _finite_or_none(msg.linear_acceleration.x),
                    'y': _finite_or_none(msg.linear_acceleration.y),
                    'z': _finite_or_none(msg.linear_acceleration.z),
                },
                'linear_acceleration_covariance': [
                    _finite_or_none(value)
                    for value in msg.linear_acceleration_covariance
                ],
            },
        )

    def _log_pressure(self, msg):
        self._write_record(
            'bme280_pressure',
            msg.header,
            {'pressure_pa': _finite_or_none(msg.fluid_pressure)},
        )

    def _log_temperature(self, msg):
        self._write_record(
            'bme280_temperature',
            msg.header,
            {'temperature_k': _finite_or_none(msg.temperature)},
        )

    def _log_humidity(self, msg):
        self._write_record(
            'bme280_humidity',
            msg.header,
            {
                'relative_humidity_fraction': _finite_or_none(
                    msg.relative_humidity
                )
            },
        )

    def destroy_node(self):
        """Close the output file and release ROS node resources."""
        self.log_file.close()
        super().destroy_node()


def main(args=None):
    """Run the telemetry logger node."""
    rclpy.init(args=args)
    node = None

    try:
        node = TelemetryLogger()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

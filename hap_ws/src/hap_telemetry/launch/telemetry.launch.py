"""Launch the telemetry logger with real or simulated sensor publishers."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration

from launch_ros.actions import Node


def generate_launch_description():
    """Create the telemetry launch description."""
    use_sim = LaunchConfiguration('use_sim')
    output_file = LaunchConfiguration('output_file')
    respawn = LaunchConfiguration('respawn')

    return LaunchDescription([
        DeclareLaunchArgument('respawn', default_value='false'),
        DeclareLaunchArgument(
            'use_sim',
            default_value='false',
            description='Use simulated GPS and IMU publishers',
        ),
        DeclareLaunchArgument(
            'output_file',
            default_value='telemetry.jsonl',
            description='Path to the telemetry JSON Lines file',
        ),
        Node(
            package='hap_telemetry',
            executable='gps_driver',
            respawn=respawn,
            respawn_delay=5.0,
            name='gps_node',
            condition=UnlessCondition(use_sim),
            output='screen',
        ),
        Node(
            package='hap_telemetry',
            executable='imu_driver',
            respawn=respawn,
            respawn_delay=5.0,
            name='imu_driver',
            condition=UnlessCondition(use_sim),
            output='screen',
        ),
        Node(
            package='hap_telemetry',
            executable='bme280_driver',
            respawn=respawn,
            respawn_delay=5.0,
            name='bme280_driver',
            condition=UnlessCondition(use_sim),
            output='screen',
        ),
        Node(
            package='hap_telemetry',
            executable='gps_simulator',
            condition=IfCondition(use_sim),
            output='screen',
        ),
        Node(
            package='hap_telemetry',
            executable='imu_simulator',
            condition=IfCondition(use_sim),
            output='screen',
        ),
        Node(
            package='hap_telemetry',
            executable='telemetry_logger',
            respawn=respawn,
            respawn_delay=5.0,
            parameters=[{'output_file': output_file}],
            output='screen',
        ),
    ])

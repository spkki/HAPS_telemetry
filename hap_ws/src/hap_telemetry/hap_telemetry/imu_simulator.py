import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu


class ImuSimulator(Node):
    def __init__(self):
        super().__init__('imu_simulator')

        self.publisher = self.create_publisher(Imu, '/imu/data', 10)
        self.timer = self.create_timer(0.02, self.publish_imu)

        self.get_logger().info('Simulated IMU publishing on /imu/data at 50 Hz')

    def publish_imu(self):
        msg = Imu()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'imu_link'

        # No orientation estimate is available in this simulation.
        msg.orientation_covariance[0] = -1.0

        # Simulated stationary gyroscope reading (rad/s).
        msg.angular_velocity.x = 0.0
        msg.angular_velocity.y = 0.0
        msg.angular_velocity.z = 0.0

        # Simulated accelerometer reading (m/s^2).
        msg.linear_acceleration.x = 0.0
        msg.linear_acceleration.y = 0.0
        msg.linear_acceleration.z = 9.80665

        self.publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = ImuSimulator()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

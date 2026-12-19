import rclpy
from rclpy.node import Node
from sensor_msgs.msg import NavSatFix, NavSatStatus


class GpsSimulator(Node):
    def __init__(self):
        super().__init__('gps_simulator')

        self.publisher = self.create_publisher(NavSatFix, '/gps/fix', 10)
        self.timer = self.create_timer(1.0, self.publish_gps)

        self.get_logger().info('Simulated GPS publishing on /gps/fix at 1 Hz')

    def publish_gps(self):
        msg = NavSatFix()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'gps_link'

        msg.status.status = NavSatStatus.STATUS_FIX
        msg.status.service = NavSatStatus.SERVICE_GPS

        # Example coordinates only — replace with real GPS data later.
        msg.latitude = 55.0
        msg.longitude = 10.0
        msg.altitude = 50.0

        # Example position uncertainty (m^2).
        msg.position_covariance[0] = 4.0
        msg.position_covariance[4] = 4.0
        msg.position_covariance[8] = 9.0
        msg.position_covariance_type = NavSatFix.COVARIANCE_TYPE_DIAGONAL_KNOWN

        self.publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = GpsSimulator()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()


import serial
import pynmea2
import math

import rclpy
from rclpy.node import Node

from sensor_msgs.msg import NavSatFix, NavSatStatus


class GPSNode(Node):

    def __init__(self):
        super().__init__('gps_node')

        # Serial configuration
        self.declare_parameter('port', '/dev/ttyS0')
        self.declare_parameter('baudrate', 9600)

        port = self.get_parameter('port').value
        baudrate = self.get_parameter('baudrate').value

        # ROS publisher
        self.publisher = self.create_publisher(
            NavSatFix,
            '/gps/fix',
            10
        )

        # Connect to GPS
        try:
            self.gps = serial.Serial(
                port,
                baudrate,
                timeout=0.2
            )

            self.get_logger().info(
                f'GPS connected on {port} at {baudrate} baud'
            )

        except serial.SerialException as e:
            self.get_logger().error(f'GPS connection error: {e}')
            raise

        self.last_fix_status = None

    def read_gps(self):

        line = self.gps.readline().decode(
            'ascii',
            errors='replace'
        ).strip()

        if not line:
            return

        try:
            msg = pynmea2.parse(line)

            # Process GGA messages
            if isinstance(msg, pynmea2.GGA):

                gps_msg = NavSatFix()

                gps_msg.header.stamp = self.get_clock().now().to_msg()
                gps_msg.header.frame_id = 'gps_link'

                # GPS status
                if msg.gps_qual > 0:

                    gps_msg.status.status = NavSatStatus.STATUS_FIX
                    gps_msg.status.service = NavSatStatus.SERVICE_GPS

                    gps_msg.latitude = msg.latitude
                    gps_msg.longitude = msg.longitude
                    gps_msg.altitude = float(msg.altitude)

                    if self.last_fix_status != True:
                        self.get_logger().info('GPS FIX AVAILABLE')

                    self.last_fix_status = True

                else:

                    gps_msg.status.status = NavSatStatus.STATUS_NO_FIX
                    gps_msg.status.service = NavSatStatus.SERVICE_GPS

                    gps_msg.latitude = math.nan
                    gps_msg.longitude = math.nan
                    gps_msg.altitude = math.nan

                    if self.last_fix_status != False:
                        self.get_logger().info(
                            'No GPS fix - searching satellites...'
                        )

                    self.last_fix_status = False

                # Position covariance unknown
                gps_msg.position_covariance = [0.0] * 9
                gps_msg.position_covariance_type = (
                    NavSatFix.COVARIANCE_TYPE_UNKNOWN
                )

                # Publish message
                self.publisher.publish(gps_msg)

        except pynmea2.ParseError:
            pass

    def destroy_node(self):
        if hasattr(self, 'gps') and self.gps.is_open:
            self.gps.close()

        super().destroy_node()


def main(args=None):

    rclpy.init(args=args)

    node = None

    try:
        node = GPSNode()

        node.get_logger().info('GPS node running...')

        while rclpy.ok():
            node.read_gps()

    except KeyboardInterrupt:
        pass

    except serial.SerialException:
        pass

    finally:
        if node is not None:
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

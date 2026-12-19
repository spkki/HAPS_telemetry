import rclpy
from rclpy.node import Node

from sensor_msgs.msg import Imu
import math
import os
import smbus



power_mgmt_1 = 0x6b
power_mgmt_2 = 0x6c

def read_byte(reg):
    return bus.read_byte_data(address, reg)

def read_word(reg):
    h = bus.read_byte_data(address, reg)
    l = bus.read_byte_data(address, reg+1)
    value = (h << 8) + l
    return value

def read_word_2c(reg):
    val = read_word(reg)
    if (val >= 0x8000):
        return -((65535 - val) + 1)
    else:
        return val

def measurement_to_rads(reg):
    counts_pr_deg_pr_sec = 131.0
    return read_word_2c(reg) / counts_pr_deg_pr_sec * math.pi / 180

#Based on https://arduino.stackexchange.com/questions/85054/mpu6050-calibrating-accelerometer
def axis_correction(raw_reading, axis_min, axis_max, gravity=9.82):
    midpoint = (axis_min + axis_max) / 2.0
    half_range = (axis_max - axis_min) / 2.0
    return gravity * (raw_reading - midpoint) / half_range

bus = smbus.SMBus(1)
address = 0x68       # via i2cdetect

# Start the bus to send request for data.
bus.write_byte_data(address, power_mgmt_1, 0)


class ImuDriver(Node):
    def __init__(self):
        super().__init__('imu_driver')
        
        self.publisher = self.create_publisher(Imu, '/imu/data', 10)


        timer_period = 1 #0.02 = 50 hz
        self.timer = self.create_timer(timer_period, self.read_sensor)


    def read_sensor(self):
        msg = Imu()

        


        ax = read_word_2c(0x3b)
        ay = read_word_2c(0x3d)
        az = read_word_2c(0x3f)

        msg.angular_velocity.x = measurement_to_rads(0x43)
        msg.angular_velocity.y = measurement_to_rads(0x45)
        msg.angular_velocity.z = measurement_to_rads(0x47)


        #Magic values are from measured experimients :D
        msg.linear_acceleration.x = axis_correction(ax, -16344, 16512)
        msg.linear_acceleration.y = axis_correction(ay, -16892, 16400)
        msg.linear_acceleration.z = axis_correction(az, -14500, 19216)
        self.publisher.publish(msg)
        self.get_logger().info(
            f"Accel: X={msg.linear_acceleration.x}, Y={msg.linear_acceleration.y}, Z={msg.linear_acceleration.z}"
        )
        self.get_logger().info(
            f"Gyro: X={msg.angular_velocity.x}, Y={msg.angular_velocity.y}, Z={msg.angular_velocity.z}"
        )
        #self.get_logger().info('Publishing: "%s"' % msg)
    


def main(args=None):
    rclpy.init(args=args)


    node = ImuDriver()

    rclpy.spin(node)

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
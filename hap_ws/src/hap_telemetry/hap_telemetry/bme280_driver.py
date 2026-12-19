"""Publish pressure, temperature, and humidity from a BME280 sensor."""

import time

import rclpy
from rclpy.node import Node

from sensor_msgs.msg import FluidPressure, RelativeHumidity, Temperature

import smbus


_CALIBRATION_KEYS = (
    'T1', 'T2', 'T3', 'P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7',
    'P8', 'P9', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6',
)


def _unsigned_16(low, high):
    return low | high << 8


def _signed_16(low, high):
    value = _unsigned_16(low, high)
    return value - 0x10000 if value & 0x8000 else value


def _signed_12(value):
    return value - 0x1000 if value & 0x800 else value


def _signed_8(value):
    return value - 0x100 if value & 0x80 else value


def compensate(calibration, raw_temperature, raw_pressure, raw_humidity):
    """Convert raw ADC readings into degrees C, pascals, and % humidity."""
    var1 = (
        (raw_temperature / 16384.0 - calibration['T1'] / 1024.0)
        * calibration['T2']
    )
    var2 = (
        (raw_temperature / 131072.0 - calibration['T1'] / 8192.0) ** 2
        * calibration['T3']
    )
    t_fine = var1 + var2
    temperature = t_fine / 5120.0

    var1 = t_fine / 2.0 - 64000.0
    var2 = var1 * var1 * calibration['P6'] / 32768.0
    var2 += var1 * calibration['P5'] * 2.0
    var2 = var2 / 4.0 + calibration['P4'] * 65536.0
    var1 = (
        calibration['P3'] * var1 * var1 / 524288.0
        + calibration['P2'] * var1
    ) / 524288.0
    var1 = (1.0 + var1 / 32768.0) * calibration['P1']
    if var1 == 0:
        raise ValueError('Invalid BME280 pressure calibration')

    pressure = 1048576.0 - raw_pressure
    pressure = (pressure - var2 / 4096.0) * 6250.0 / var1
    var1 = calibration['P9'] * pressure * pressure / 2147483648.0
    var2 = pressure * calibration['P8'] / 32768.0
    pressure += (var1 + var2 + calibration['P7']) / 16.0

    humidity = t_fine - 76800.0
    humidity = (
        raw_humidity
        - (calibration['H4'] * 64.0
           + calibration['H5'] / 16384.0 * humidity)
    ) * (
        calibration['H2'] / 65536.0
        * (
            1.0 + calibration['H6'] / 67108864.0 * humidity
            * (
                1.0 + calibration['H3'] / 67108864.0 * humidity
            )
        )
    )
    humidity *= 1.0 - calibration['H1'] * humidity / 524288.0

    return temperature, pressure, min(max(humidity, 0.0), 100.0)


class BME280Sensor:
    """Read and compensate measurements from a BME280 over I2C."""

    def __init__(self, bus_number=1, address=0x76):
        self.address = address
        self.bus = smbus.SMBus(bus_number)

        try:
            chip_id = self.bus.read_byte_data(address, 0xD0)
            if chip_id != 0x60:
                raise OSError(
                    f'Expected BME280 chip ID 0x60, received 0x{chip_id:02x}'
                )
            self.calibration = self._read_calibration()
        except OSError:
            self.bus.close()
            raise

    def _read_calibration(self):
        primary = self.bus.read_i2c_block_data(self.address, 0x88, 26)
        humidity = self.bus.read_i2c_block_data(self.address, 0xE1, 7)

        values = {}
        for index, key in enumerate(_CALIBRATION_KEYS[:12]):
            low = primary[index * 2]
            high = primary[index * 2 + 1]
            values[key] = (
                _unsigned_16(low, high)
                if key in ('T1', 'P1')
                else _signed_16(low, high)
            )

        values['H1'] = primary[25]
        values['H2'] = _signed_16(humidity[0], humidity[1])
        values['H3'] = humidity[2]
        values['H4'] = _signed_12(humidity[3] << 4 | humidity[4] & 0x0F)
        values['H5'] = _signed_12(humidity[5] << 4 | humidity[4] >> 4)
        values['H6'] = _signed_8(humidity[6])
        return values

    def read(self):
        """Trigger a measurement and return temperature, pressure, humidity."""
        self.bus.write_byte_data(self.address, 0xF2, 0x01)
        self.bus.write_byte_data(self.address, 0xF4, 0x25)

        time.sleep(0.01)
        deadline = time.monotonic() + 0.1
        while self.bus.read_byte_data(self.address, 0xF3) & 0x08:
            if time.monotonic() >= deadline:
                raise TimeoutError('BME280 measurement timed out')
            time.sleep(0.002)

        data = self.bus.read_i2c_block_data(self.address, 0xF7, 8)
        raw_pressure = data[0] << 12 | data[1] << 4 | data[2] >> 4
        raw_temperature = data[3] << 12 | data[4] << 4 | data[5] >> 4
        raw_humidity = data[6] << 8 | data[7]
        return compensate(
            self.calibration,
            raw_temperature,
            raw_pressure,
            raw_humidity,
        )

    def close(self):
        """Close the I2C bus."""
        self.bus.close()


class BME280Driver(Node):
    """Publish BME280 measurements using standard ROS sensor messages."""

    def __init__(self):
        super().__init__('bme280_driver')
        self.declare_parameter('i2c_bus', 1)
        self.declare_parameter('i2c_address', 0x76)
        self.declare_parameter('publish_rate', 1.0)

        bus_number = self.get_parameter('i2c_bus').value
        address = self.get_parameter('i2c_address').value
        publish_rate = self.get_parameter('publish_rate').value
        if publish_rate <= 0:
            raise ValueError('publish_rate must be greater than zero')

        self.sensor = BME280Sensor(bus_number, address)
        self.pressure_publisher = self.create_publisher(
            FluidPressure, '/barometer/pressure', 10
        )
        self.temperature_publisher = self.create_publisher(
            Temperature, '/barometer/temperature', 10
        )
        self.humidity_publisher = self.create_publisher(
            RelativeHumidity, '/barometer/humidity', 10
        )
        self.timer = self.create_timer(1.0 / publish_rate, self.publish_reading)
        self.get_logger().info(
            f'BME280 detected at I2C address 0x{address:02x} '
            f'on bus {bus_number}'
        )

    def publish_reading(self):
        try:
            temp_c, pressure_pa, humidity_percent = self.sensor.read()
        except (OSError, TimeoutError) as exc:
            self.get_logger().error(f'BME280 read failed: {exc}')
            return

        stamp = self.get_clock().now().to_msg()

        pressure = FluidPressure()
        pressure.header.stamp = stamp
        pressure.header.frame_id = 'bme280_link'
        pressure.fluid_pressure = pressure_pa
        self.pressure_publisher.publish(pressure)

        temperature = Temperature()
        temperature.header.stamp = stamp
        temperature.header.frame_id = 'bme280_link'
        temperature.temperature = temp_c + 273.15
        self.temperature_publisher.publish(temperature)

        humidity = RelativeHumidity()
        humidity.header.stamp = stamp
        humidity.header.frame_id = 'bme280_link'
        humidity.relative_humidity = humidity_percent / 100.0
        self.humidity_publisher.publish(humidity)

        self.get_logger().info(
            f'Pressure: {pressure_pa:.2f} Pa, '
            f'Temperature: {temp_c:.2f} C, '
            f'Humidity: {humidity_percent:.2f}%'
        )

    def destroy_node(self):
        self.sensor.close()
        super().destroy_node()


def main(args=None):
    """Run the BME280 driver node."""
    rclpy.init(args=args)
    node = None

    try:
        node = BME280Driver()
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

import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'hap_telemetry'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'),
            glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools', 'pyserial', 'pynmea2'],
    zip_safe=True,
    maintainer='group6',
    maintainer_email='',
    description='Telemetry nodes for a high-altitude platform',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'imu_simulator = hap_telemetry.imu_simulator:main',
            'gps_simulator = hap_telemetry.gps_simulator:main',
            'imu_driver    = hap_telemetry.imu_driver:main',
            'gps_driver    = hap_telemetry.gps_driver:main',
            'bme280_driver = hap_telemetry.bme280_driver:main',
            'telemetry_logger = hap_telemetry.telemetry_logger:main',
        ],
    },
)

# HAPS telemetry field test

## Integrated logging

On 17 December 2026, the embedded Linux system recorded 2,971 ROS messages over 594.000 s (15:59:29–16:09:23 UTC). The five streams each averaged 1.000 Hz, calculated as the number of intervals divided by the time between the first and last message in that stream. GPS contributed one additional message because it covered both ends of the recording.

The longest loss of GPS fix began 59 s into the test. In the 76.09 s from the first no-fix message until the next fix, the logger recorded 76 GPS status messages, 76 IMU samples and 76 complete environmental measurement sets. The system therefore continued recording all five streams throughout this outage. Sequence numbers would be needed to verify delivery of every published message.

| Stream | Messages | Shortest–longest interval (s) | 95th percentile of absolute deviation from 1 s (ms) |
|---|---:|---:|---:|
| Pressure | 594 | 0.992–1.008 | 2.5 |
| Temperature | 594 | 0.987–1.015 | 3.0 |
| Humidity | 594 | 0.987–1.014 | 5.8 |
| IMU | 594 | 0.992–1.009 | 3.4 |
| GPS | 595 | 0.769–1.244 | 17.4 |

![Figure 1. Logger receipt intervals and GPS status.](01_system.png)

All elapsed times use recorded_at. Receipt intervals include scheduling and message handling. They cannot isolate sensor timing or measure end-to-end latency.

## BME280

All 594 pressure timestamps matched a temperature and humidity timestamp. Values were converted from kelvin, fractional humidity and pascals to the units below. Comparing 60-sample averages reduces sensitivity to individual readings.

| Measurement | Minimum–maximum | Mean | First 60 | Last 60 |
|---|---:|---:|---:|---:|
| Temperature (°C) | 8.30–16.30 | 11.16 | 15.71 | 9.17 |
| Relative humidity (%) | 45.30–65.50 | 57.92 | 46.06 | 63.15 |
| Pressure (hPa) | 1004.03–1007.55 | 1005.88 | 1007.23 | 1006.76 |

Temperature decreased by 6.54 °C between the two windows while relative humidity rose by 17.09 percentage points. Cooling can raise relative humidity even with unchanged water vapour content. The log alone cannot distinguish changes in ambient conditions from the sensor reaching thermal equilibrium. The pressure range was 3.52 hPa. A reference pressure trace would help assess whether this variation corresponded to elevation changes.

![Figure 2. Environmental readings plotted at the pressure receipt time for each matched set.](02_bme280.png)

## IMU

For each sample, the magnitude was calculated as √(x² + y² + z²) separately for acceleration and angular velocity. Acceleration averaged 10.09 m/s² (population standard deviation 1.41 m/s²) and ranged from 5.91 to 13.89 m/s². The peak occurred at 573.46 s. Angular speed had a median of 0.324 rad/s and peaked at 2.264 rad/s at 553.46 s.

Gravity contributes to the acceleration magnitude. The difference between the mean and the driver’s 9.82 m/s² gravity reference cannot be interpreted as calibration bias during motion. The 1 Hz sampling also limits detection of short events. Every IMU header timestamp was zero and every orientation quaternion was identical (0, 0, 0, 1). The driver populates acceleration and angular velocity only. A follow-up test should timestamp samples at acquisition and include a stationary interval to estimate gyroscope bias.

![Figure 3. IMU magnitudes with the largest recorded samples marked.](03_imu.png)

## GPS

Of 595 messages, 408 contained a fix (68.6%) and 187 reported no fix (31.4%). The 12 outages included two long runs of 76 and 54 messages. From 246 to 580 s the receiver provided 335 consecutive fixes. These positions spanned approximately 86 m east–west and 114 m north–south. These dimensions describe the bounding box of the continuous segment.

![Figure 4. Fix proportion per 30 s bin and altitude for valid fixes. The final bin covers only the remaining recording.](04_gps.png)

Reported altitude ranged from −57.4 to 20.7 m with a median of 7.1 m. The minimum occurred at 218 s during a run of only five fixes. Without surveyed positions or a reference altitude, neither absolute accuracy nor the cause of the outages can be established. Connecting positions across gaps could introduce artificial travel distance.

![Figure 5. GPS observations in Odense. Only the longest continuous segment is connected. Orange points show all other fixes.](05_map.png)

Map © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The map and GPS CSV reveal the test location.

## Reproduction

Run `python3 analyze.py` from this directory with NumPy, Matplotlib and the cached map tiles present. The script reads ../telemetry.jsonl and regenerates the CSVs and figures. The tables and discussion above describe this specific run. The IMU CSV uses m/s² for ax, ay, az and rad/s for wx, wy, wz. In summary.csv the first and last windows for GPS altitude count valid fixes only.

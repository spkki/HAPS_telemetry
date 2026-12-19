from hap_telemetry.bme280_driver import compensate


def test_compensate_bosch_reference_values():
    calibration = {
        'T1': 27504,
        'T2': 26435,
        'T3': -1000,
        'P1': 36477,
        'P2': -10685,
        'P3': 3024,
        'P4': 2855,
        'P5': 140,
        'P6': -7,
        'P7': 15500,
        'P8': -14600,
        'P9': 6000,
        'H1': 75,
        'H2': 362,
        'H3': 0,
        'H4': 334,
        'H5': 50,
        'H6': 30,
    }

    temperature, pressure, humidity = compensate(
        calibration,
        raw_temperature=519888,
        raw_pressure=415148,
        raw_humidity=30000,
    )

    assert abs(temperature - 25.08) < 0.01
    assert abs(pressure - 100653.25) < 1.0
    assert 0.0 <= humidity <= 100.0


def test_compensate_rejects_invalid_pressure_calibration():
    calibration = {
        'T1': 27504,
        'T2': 26435,
        'T3': -1000,
        'P1': 0,
        'P2': -10685,
        'P3': 3024,
        'P4': 2855,
        'P5': 140,
        'P6': -7,
        'P7': 15500,
        'P8': -14600,
        'P9': 6000,
        'H1': 75,
        'H2': 362,
        'H3': 0,
        'H4': 334,
        'H5': 50,
        'H6': 30,
    }

    try:
        compensate(calibration, 519888, 415148, 30000)
    except ValueError as exc:
        assert str(exc) == 'Invalid BME280 pressure calibration'
    else:
        raise AssertionError('Expected invalid calibration to be rejected')

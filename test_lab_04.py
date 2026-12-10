"""Модульні тести для Завдання H (валідація через магічні методи)."""
import os
import tempfile
import unittest
from datetime import datetime

import lab_04_main as m


def fresh_env(**kw):
    """Скидає Singleton, щоб тести не впливали один на одного."""
    m.Environment._instance = None
    return m.Environment(**kw)


class EnvironmentValidationTests(unittest.TestCase):
    def test_valid_humidity_accepted(self):
        env = fresh_env(base_hum=80)
        self.assertEqual(env.base_hum, 80)
        env.base_hum = 0
        env.base_hum = 100
        self.assertEqual(env.base_hum, 100)

    def test_humidity_below_zero_rejected(self):
        env = fresh_env(base_hum=50)
        with self.assertRaises(m.EnvironmentConfigError):
            env.base_hum = -1
        self.assertEqual(env.base_hum, 50)      # значення не змінилось

    def test_humidity_above_100_rejected(self):
        env = fresh_env(base_hum=50)
        with self.assertRaises(m.EnvironmentConfigError):
            env.base_hum = 100.5
        self.assertEqual(env.base_hum, 50)

    def test_constructor_validates(self):
        with self.assertRaises(m.EnvironmentConfigError):
            fresh_env(base_hum=101)

    def test_non_numeric_humidity_rejected(self):
        env = fresh_env(base_hum=50)
        with self.assertRaises(m.EnvironmentConfigError):
            env.base_hum = "abc"

    def test_exception_is_valueerror(self):
        self.assertTrue(issubclass(m.EnvironmentConfigError, ValueError))

    def test_singleton_preserved(self):
        self.assertIs(fresh_env(), m.Environment())


class SensorCoordinatesTests(unittest.TestCase):
    def setUp(self):
        # CSV-файли сенсорів створюються у тимчасовій директорії
        self._old_cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.addCleanup(os.chdir, self._old_cwd)
        self.env = fresh_env(base_hum=80)
        self.s = m.StandardClimateSensor(50.45, 30.52, "T", self.env)

    def test_initial_coordinates_set(self):
        self.assertEqual(self.s.coordinates, (50.45, 30.52))

    def test_lat_overwrite_forbidden(self):
        with self.assertRaises(AttributeError):
            self.s._lat = 1.0
        self.assertEqual(self.s.coordinates[0], 50.45)

    def test_lon_overwrite_forbidden(self):
        with self.assertRaises(AttributeError):
            self.s._lon = 1.0
        self.assertEqual(self.s.coordinates[1], 30.52)

    def test_property_has_no_setter(self):
        with self.assertRaises(AttributeError):
            self.s.coordinates = (0, 0)

    def test_other_attributes_still_writable(self):
        self.s.env = self.env           # не захищений атрибут
        self.assertIs(self.s.env, self.env)

    def test_smart_sensor_inherits_protection(self):
        smart = m.SmartAlertSensor(1.0, 2.0, "S", self.env)
        with self.assertRaises(AttributeError):
            smart._lat = 5.0

    def test_read_save_still_work(self):
        r = self.s.read(datetime(2025, 11, 1, 12, 0))
        self.s.save(r)
        self.assertEqual(len(self.s.csv_filepath.read_text().splitlines()), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
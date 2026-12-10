"""
Лабораторна робота №4. Симулятор системи "Розумний будинок" (ООП).
Варіант 8, архітектурне завдання H: валідація даних через магічні методи.
"""
import csv
import math
import random
import secrets
import configparser
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path


# --- Користувацьке виключення (Завдання H) ---

class EnvironmentConfigError(ValueError):
    """Некоректний параметр середовища (наприклад, вологість поза діапазоном 0..100 %)."""


# Dataclasses -- спеціальні класи для організації даних

@dataclass
class SensorReading:
    """Типізована структура для зберігання показників сенсора."""
    timestamp: str
    temperature: float
    humidity: int
    pressure: int
    alert: bool = False


# Environment (Singleton pattern) -- клас, що описує навколишнє середовище

class Environment:
    """
    Клас середовища, реалізований за патерном Singleton
    з більш реалістичною моделлю опису навколишнього середовища. (v.2)

    Завдання H: вологість не може бути встановлена < 0 або > 100.
    Перевірка виконується в __setattr__, тому діє і в конструкторі, і при
    будь-якому подальшому присвоєнні env.base_hum = ...
    """
    _instance = None

    def __new__(cls, base_temp=20.0, base_hum=50, base_pres=101000):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, base_temp=20.0, base_hum=50, base_pres=101000):
        if getattr(self, "_initialized", False):
            return

        self.base_temp = float(base_temp)
        self.base_hum = base_hum          # валідується у __setattr__
        self.base_pres = int(base_pres)

        # Внутрішній стан (інерція) для плавного "дрейфу" показників
        self._t_drift = 0.0
        self._h_drift = 0.0
        self._p_drift = 0.0

        self._initialized = True

    # --- Завдання H: валідація вологості ---
    def __setattr__(self, name, value):
        if name == "base_hum":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise EnvironmentConfigError(
                    f"Вологість має бути числом, отримано: {value!r}")
            if not 0 <= value <= 100:
                raise EnvironmentConfigError(
                    f"Вологість має бути в межах 0..100 %, отримано: {value}")
            value = int(value)
        super().__setattr__(name, value)

    # генератор параметрів навколишнього середовища, більш реалістична модель
    def get_conditions(self, timestamp: datetime) -> tuple[float, int, int]:
        # Час у годинах від 0 до 24
        hour = timestamp.hour + timestamp.minute / 60

        # --- 1. Інерційний шум (Авторегресія AR(1)) ---
        self._t_drift = 0.90 * self._t_drift + random.gauss(0, 0.4)
        self._h_drift = 0.85 * self._h_drift + random.gauss(0, 1.2)
        # Тиск дрейфує повільно, імітуючи погодні фронти (циклони/антициклони)
        self._p_drift = 0.98 * self._p_drift + random.gauss(0, 5.0)
        # Обмежуємо глобальний дрейф тиску
        self._p_drift = max(-1500, min(1500, self._p_drift))

        # --- 2. Температура (асиметрична хвиля, пік о 15:00) ---
        t_angle1 = 2 * math.pi * (hour - 15) / 24
        t_angle2 = 2 * math.pi * (hour - 15) / 12
        t_wave = 6.0 * (0.85 * math.cos(t_angle1) + 0.15 * math.cos(t_angle2))
        temp = self.base_temp + t_wave + self._t_drift

        # --- 3. Вологість (фазовий зсув, пік о 05:00) ---
        h_angle = 2 * math.pi * (hour - 5) / 24
        h_wave = 15.0 * math.cos(h_angle)
        hum = self.base_hum + h_wave + self._h_drift
        # Вологість не може бути менше 0% або більше 100%
        hum = max(0, min(100, hum))

        # --- 4. Тиск (макротренди + атмосферні припливи) ---
        p_angle = 2 * math.pi * hour / 12
        p_wave = 30 * math.cos(p_angle)
        pres = self.base_pres + p_wave + self._p_drift

        return round(temp, 1), int(hum), int(pres)


# Базовий клас опису сенсорів (Abstract Class) -- загальний шаблон

class AbstractSensor(ABC):
    """Абстрактний базовий клас для всіх типів сенсорів."""

    # Завдання H: атрибути, які не можна перезаписувати після ініціалізації
    _PROTECTED_ATTRS = ("_lat", "_lon")

    def __init__(self, lat: float, lon: float, name: str | None = None,
                 env: Environment | None = None):
        self._id = secrets.token_hex(4)
        self._name = name or f"Sensor-{self._id}"
        self._lat = float(lat)
        self._lon = float(lon)
        self.env = env or Environment()

        # Використання pathlib для створення директорії з результатами
        self.output_dir = Path("sensor_data")
        self.output_dir.mkdir(exist_ok=True)
        self.csv_filepath = self.output_dir / f"sensor_{self._id}.csv"

        self._init_csv()

    # --- Завдання H: заборона перезапису координат ---
    def __setattr__(self, name, value):
        # Першоначальне присвоєння (в __init__) дозволене, повторне -- ні.
        if name in self._PROTECTED_ATTRS and name in self.__dict__:
            raise AttributeError(
                f"Координати сенсора '{self.__dict__.get('_name')}' незмінні: "
                f"спроба перезаписати '{name}' заборонена")
        super().__setattr__(name, value)

    @property
    def id(self) -> str:
        """Інкапсуляція ідентифікатора (тільки для читання)."""
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def coordinates(self) -> tuple[float, float]:
        """Інкапсуляція координат у вигляді кортежу."""
        return self._lat, self._lon

    @abstractmethod
    def _init_csv(self):
        """Абстрактний метод ініціалізації файлу."""

    @abstractmethod
    def read(self, timestamp: datetime) -> SensorReading:
        """Абстрактний метод зчитування даних."""

    @abstractmethod
    def save(self, reading: SensorReading):
        """Абстрактний метод збереження даних."""

    def __str__(self):
        """Магічний метод для зручного виведення (User-friendly)."""
        return f"Сенсор '{self.name}' ({self._lat}, {self._lon})"

    def __repr__(self):
        """Магічний метод для технічного виведення (Developer-friendly)."""
        return f"<{self.__class__.__name__} id={self.id} name={self.name}>"


# Конкретні різновиди сенсорів

class StandardClimateSensor(AbstractSensor):
    """Стандартний сенсор, що зберігає базові кліматичні показники."""

    def _init_csv(self):
        header = ["timestamp", "temperature", "humidity", "pressure"]
        with self.csv_filepath.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(header)

    def read(self, timestamp: datetime) -> SensorReading:
        temp, hum, pres = self.env.get_conditions(timestamp)
        return SensorReading(
            timestamp=timestamp.isoformat(timespec="minutes"),
            temperature=temp,
            humidity=hum,
            pressure=pres
        )

    def save(self, reading: SensorReading):
        with self.csv_filepath.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                reading.timestamp,
                reading.temperature,
                reading.humidity,
                reading.pressure
            ])


class SmartAlertSensor(StandardClimateSensor):
    """Розумний сенсор, що успадковує стандартний, але додає логіку тривог (Alerts)."""

    def _init_csv(self):
        # Перевизначення для додавання колонки alert
        header = ["timestamp", "temperature", "humidity", "pressure", "alert"]
        with self.csv_filepath.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(header)

    def read(self, timestamp: datetime) -> SensorReading:
        # Виклик батьківського методу (повторне використання коду)
        reading = super().read(timestamp)

        # Специфічна логіка: тривога, якщо температура > 26 або < 18
        if reading.temperature > 26.0 or reading.temperature < 18.0:
            reading.alert = True

        return reading

    def save(self, reading: SensorReading):
        with self.csv_filepath.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([
                reading.timestamp,
                reading.temperature,
                reading.humidity,
                reading.pressure,
                "YES" if reading.alert else "NO"
            ])


# Опис процедури моделювання (Simulation)

def simulate(sensors: list[AbstractSensor], start_dt: datetime,
             end_dt: datetime, step_minutes: int):
    print("\nЗапуск симуляції...")
    current = start_dt
    steps = 0

    while current <= end_dt:
        for s in sensors:
            # Поліморфізм: викликаються read() та save() конкретного підкласу
            data = s.read(current)
            s.save(data)
        current += timedelta(minutes=step_minutes)
        steps += 1

    print(f"Симуляція завершена. Виконано {steps} кроків.")


def demonstrate_validation(sensor: AbstractSensor):
    """Демонстрація роботи валідації з Завдання H."""
    print("\nДемонстрація валідації (Завдання H):")

    # 1. Спроба перезаписати координати сенсора
    for attr in ("_lat", "_lon"):
        try:
            setattr(sensor, attr, 0.0)
        except AttributeError as e:
            print(f"  [OK] {e}")
    print(f"  Координати після спроб змін: {sensor.coordinates}")

    # 2. Спроба встановити некоректну вологість у середовищі
    env = sensor.env
    for bad_value in (-5, 101, 150):
        try:
            env.base_hum = bad_value
        except EnvironmentConfigError as e:
            print(f"  [OK] EnvironmentConfigError: {e}")
    print(f"  Вологість середовища після спроб змін: {env.base_hum} %")


# Головна програма

def main():
    print("=== Об'єктно-орієнтований симулятор сенсорів ===")

    config = configparser.ConfigParser()
    config.read("config.ini", encoding="utf-8")

    try:
        env = Environment(
            base_temp=config.getfloat("environment", "base_temperature", fallback=21.0),
            base_hum=config.getint("environment", "base_humidity", fallback=48),
            base_pres=config.getint("environment", "base_pressure", fallback=101200)
        )
    except EnvironmentConfigError as e:
        print(f"Помилка конфігурації середовища: {e}")
        return

    start_dt = datetime.fromisoformat(config.get("simulation", "start"))
    end_dt = datetime.fromisoformat(config.get("simulation", "end"))
    freq = config.getint("simulation", "frequency", fallback=2)
    step_minutes = int(60 / freq)

    sensors = []

    print("\nІніціалізація сенсорів:")
    for section in config.sections():
        if section.startswith("sensor"):
            name = config.get(section, "name", fallback=None)
            lat = config.getfloat(section, "lat")
            lon = config.getfloat(section, "lon")

            # Зчитуємо тип сенсора (за замовчуванням 'standard')
            sensor_type = config.get(section, "type", fallback="standard").lower().strip()

            # Фабрична логіка вибору класу
            if sensor_type == "smart":
                sensor = SmartAlertSensor(lat=lat, lon=lon, name=name, env=env)
            else:
                sensor = StandardClimateSensor(lat=lat, lon=lon, name=name, env=env)

            sensors.append(sensor)
            # Демонстрація роботи магічних методів __str__ та __repr__
            print(f"Створено: {repr(sensor)} -> {sensor}")

    print(f"\nУсього сенсорів у пулі: {len(sensors)}")

    demonstrate_validation(sensors[0])

    simulate(sensors, start_dt, end_dt, step_minutes)

    print("\nГотово. Дані згруповані у директорії 'sensor_data/'.")


if __name__ == "__main__":
    main()
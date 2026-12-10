# Лабораторна робота №4. Симулятор «Розумний будинок» (ООП, Python)

Курс «Прикладне програмування на Python». **Варіант 8**, архітектурне завдання **H** (валідація даних через магічні методи).

## Параметри варіанта 8
- 15 сенсорів (9 `standard`, 6 `smart`)
- Базові показники: 10.0 °C / 80 % / 99000 Па
- Симуляція: 48 годин, 2 записи на годину (96 кроків, 1440 вимірювань)

## Що реалізовано
- `@dataclass SensorReading`, Singleton `Environment`, абстрактний `AbstractSensor` (ABC),
  `@property`, спадкування й поліморфізм, фабрика за параметром `type` у `config.ini`,
  `__str__`/`__repr__`, `pathlib`.
- **Завдання H:** `AbstractSensor.__setattr__` забороняє перезапис `_lat`/`_lon` після ініціалізації;
  `Environment.__setattr__` не дозволяє встановити вологість поза 0…100 % (`EnvironmentConfigError`).

## Структура
| Файл | Призначення |
|---|---|
| `lab_04_main.py` | класи, симуляція, головна програма |
| `lab_04_plot_results.py` | графіки (matplotlib) |
| `test_lab_04.py` | 14 модульних тестів завдання H |
| `config.ini` | конфігурація варіанта 8 |

## Запуск
```bash
python -m venv venv
venv\Scripts\activate          # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python lab_04_main.py          # генерує sensor_data/*.csv
python lab_04_plot_results.py  # будує графіки
python -m unittest test_lab_04 -v
```
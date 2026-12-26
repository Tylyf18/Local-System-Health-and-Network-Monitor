from types import SimpleNamespace

import pytest

import monitor


def test_alerts_once_when_offline_and_once_when_back(monkeypatch):
    answers = iter([True, False, False, False, False, True, True])
    monkeypatch.setattr(monitor, "is_online", lambda address: next(answers))
    misses, status, alerts = {"NAS": 0}, {"NAS": "unknown"}, []
    changes = [
        monitor.check_devices({"NAS": "192.168.1.10"}, misses, status, alerts) for _ in range(7)
    ]
    assert changes == [False, False, False, True, False, True, False]
    assert "went OFFLINE" in alerts[0]
    assert "online again" in alerts[1]


def test_hottest_uses_only_the_wanted_sensors():
    sensors = {
        "cpu_thermal": [SimpleNamespace(current=48.0), SimpleNamespace(current=51.0)],
        "nvme": [SimpleNamespace(current=70.0)],
        "jc42": [SimpleNamespace(current=39.0)],
    }
    assert monitor.hottest(sensors, monitor.CPU_SENSORS) == 51.0
    assert monitor.hottest(sensors, monitor.RAM_SENSORS) == 39.0
    assert monitor.hottest({}, monitor.RAM_SENSORS) is None


def test_thinkpad_style_sensors(monkeypatch):
    sensors = {
        "k10temp": [SimpleNamespace(label="Tctl", current=52.0)],
        "thinkpad": [
            SimpleNamespace(label="CPU", current=51.0),
            SimpleNamespace(label="", current=0.0),
        ],
    }
    monkeypatch.setattr(monitor.psutil, "sensors_temperatures", lambda: sensors)
    screen = monitor.build_screen({}, {}, {}, [])
    assert "CPU temperature      52 C" in screen
    assert "RAM temperature      not available" in screen
    assert "thinkpad CPU         51 C" in screen
    assert " 0 C" not in screen


def test_example_devices_file_loads():
    devices = monitor.load_devices("devices.example.txt")
    assert devices == {"Router": "192.168.1.1", "NAS": "192.168.1.10"}


@pytest.mark.parametrize("text", ["NAS", "NAS =", "NAS = -f", "NAS = a\nNAS = b"])
def test_mistakes_in_devices_file_are_rejected(tmp_path, text):
    path = tmp_path / "devices.txt"
    path.write_text(text)
    with pytest.raises(ValueError):
        monitor.load_devices(path)

"""A terminal dashboard for this computer and your home network.

HOW_IT_WORKS.md explains the variables and loops in this script.
"""

import os
import subprocess
import sys
import time
from datetime import datetime

import psutil

# ---------- Variables you can change ----------

SECONDS_BETWEEN_CHECKS = 5
MISSES_BEFORE_ALERT = 3  # missed pings in a row before a device counts as offline
HOT_TEMPERATURE = 75  # Celsius
FULL_DISK = 90  # percent
ALERTS_TO_SHOW = 8

# ---------- Variables the script needs ----------

DEVICES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "devices.txt")

# Linux gives each temperature sensor a name. These are the usual ones.
CPU_SENSORS = ["coretemp", "k10temp", "zenpower", "cpu_thermal", "soc_thermal"]
RAM_SENSORS = ["jc42", "spd5118"]

RED = "\033[1;31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
NORMAL = "\033[0m"
CLEAR_SCREEN = "\033[2J\033[H"
BELL = "\a"


# ---------- Reading things ----------


def load_devices(path):
    """Read devices.txt into a dictionary, such as {"NAS": "192.168.1.10"}."""
    devices = {}
    with open(path, encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line == "" or line.startswith("#"):
                continue
            name, equals, address = line.partition("=")
            name = name.strip()
            address = address.strip()
            # ping would read an address that starts with a dash as an option.
            if name == "" or address == "" or address.startswith("-"):
                raise ValueError(f"Write this line as name = address: {line}")
            if name in devices:
                raise ValueError(f"Two devices are named {name}. Give each its own name.")
            devices[name] = address
    return devices


def is_online(address):
    """Send one ping. True means the device answered."""
    command = ["ping", "-n", "-c", "1", "-W", "1", address]
    try:
        result = subprocess.run(command, capture_output=True, timeout=5)
    except subprocess.TimeoutExpired:
        return False
    return result.returncode == 0


def hottest(all_sensors, wanted_names):
    """Return the highest temperature from the wanted sensors, or None."""
    highest = None
    for name in wanted_names:
        for sensor in all_sensors.get(name, []):
            if sensor.current and (highest is None or sensor.current > highest):
                highest = sensor.current
    return highest


# ---------- Checking devices ----------


def check_devices(devices, misses, status, alerts):
    """Ping every device once. Return True if any device went offline or came back."""
    something_changed = False
    for name, address in devices.items():
        old_status = status[name]

        if is_online(address):
            misses[name] = 0
            status[name] = "online"
        else:
            misses[name] = misses[name] + 1
            if misses[name] >= MISSES_BEFORE_ALERT:
                status[name] = "OFFLINE"

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if status[name] == "OFFLINE" and old_status != "OFFLINE":
            alerts.append(f"{RED}{now}  {name} went OFFLINE{NORMAL}")
            something_changed = True
        elif status[name] == "online" and old_status == "OFFLINE":
            alerts.append(f"{GREEN}{now}  {name} is online again{NORMAL}")
            something_changed = True
    return something_changed


# ---------- Building the screen ----------


def temperature_text(temperature):
    if temperature is None:
        return "not available on this computer"
    if temperature >= HOT_TEMPERATURE:
        return f"{RED}{temperature:.0f} C  HOT{NORMAL}"
    return f"{temperature:.0f} C"


def sensor_lines(all_sensors):
    """Return one line of text for each temperature sensor Linux can read."""
    lines = []
    for name, sensors in all_sensors.items():
        for sensor in sensors:
            # Laptops often list unused sensors that always say 0.
            if sensor.current:
                full_name = f"{name} {sensor.label}".strip()
                lines.append(f"  {full_name:<20} {temperature_text(sensor.current)}")
    if not lines:
        lines.append("  none found")
    return lines


def disk_lines():
    """Return one line of text for each mounted drive."""
    lines = []
    seen = []
    for drive in psutil.disk_partitions():
        # Skip read-only app images, and drives that are mounted in a second place.
        if drive.fstype == "squashfs" or drive.device in seen:
            continue
        seen.append(drive.device)
        try:
            usage = psutil.disk_usage(drive.mountpoint)
        except OSError:
            lines.append(f"  {drive.mountpoint:<20} {RED}could not be read{NORMAL}")
            continue
        free_gb = usage.free / 1024**3
        colour = RED if usage.percent >= FULL_DISK else NORMAL
        lines.append(
            f"  {drive.mountpoint:<20} {colour}{usage.percent:.0f}% full{NORMAL}, {free_gb:.1f} GB free"
        )
    return lines


def device_lines(devices, misses, status):
    """Return one line of text for each network device."""
    lines = []
    for name, address in devices.items():
        if status[name] == "OFFLINE":
            text = f"{RED}OFFLINE{NORMAL}"
        elif misses[name] > 0:
            text = f"{YELLOW}no reply, missed {misses[name]}{NORMAL}"
        else:
            text = f"{GREEN}online{NORMAL}"
        lines.append(f"  {name:<20} {address:<20} {text}")
    return lines


def build_screen(devices, misses, status, alerts):
    sensors = psutil.sensors_temperatures()
    memory = psutil.virtual_memory()

    lines = [f"HOME MONITOR   {datetime.now():%H:%M:%S}   (Ctrl+C to quit)", ""]
    lines.append("THIS COMPUTER")
    lines.append(f"  CPU temperature      {temperature_text(hottest(sensors, CPU_SENSORS))}")
    lines.append(f"  RAM temperature      {temperature_text(hottest(sensors, RAM_SENSORS))}")
    lines.append(f"  RAM in use           {memory.percent:.0f}%")
    lines += ["", "ALL TEMPERATURE SENSORS"] + sensor_lines(sensors)
    lines += ["", "DRIVES"] + disk_lines()
    lines += ["", "NETWORK DEVICES"] + device_lines(devices, misses, status)
    lines += ["", "ALERTS"]
    if alerts:
        for alert in alerts[-ALERTS_TO_SHOW:]:
            lines.append(f"  {alert}")
    else:
        lines.append("  none so far")
    return "\n".join(lines)


# ---------- The main program ----------


def main():
    try:
        devices = load_devices(DEVICES_FILE)
    except FileNotFoundError:
        sys.exit("Copy devices.example.txt to devices.txt and list your devices in it first.")
    except ValueError as problem:
        sys.exit(f"There is a mistake in devices.txt. {problem}")

    # If this computer can't ping itself, ping is broken and every device would look offline.
    try:
        ping_works = is_online("127.0.0.1")
    except FileNotFoundError:
        ping_works = False
    if not ping_works:
        sys.exit("The ping command isn't working. Try: sudo apt install iputils-ping")

    misses = {}
    status = {}
    alerts = []
    for name in devices:
        misses[name] = 0
        status[name] = "unknown"

    while True:
        something_changed = check_devices(devices, misses, status, alerts)
        print(CLEAR_SCREEN + build_screen(devices, misses, status, alerts), flush=True)
        if something_changed:
            print(BELL, end="", flush=True)
        time.sleep(SECONDS_BETWEEN_CHECKS)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nMonitor stopped.")

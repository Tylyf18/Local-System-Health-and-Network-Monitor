# How the monitor works

The script does the same few jobs over and over: ping the devices, read the sensors, draw the screen, wait. **Variables** are how it remembers things. **Loops** are how it repeats things.

## Variables

A variable is a name for a value. The ones at the top of `monitor.py` are settings:

```python
SECONDS_BETWEEN_CHECKS = 5
MISSES_BEFORE_ALERT = 3
```

Change the 5 to a 10 and the script checks half as often. Nothing else needs editing, because the rest of the script uses the name and not the number.

Four more variables hold what the script knows while it runs:

| Variable | What it holds | Example |
| --- | --- | --- |
| `devices` | Each device's address | `{"NAS": "192.168.1.10"}` |
| `misses` | How many pings in a row each device has missed | `{"NAS": 2}` |
| `status` | What we last decided about each device | `{"NAS": "online"}` |
| `alerts` | Every alert so far, oldest first | `["... NAS went OFFLINE"]` |

The first three are **dictionaries**: you look up a value by name, so `misses["NAS"]` gives 2. The last one is a **list**: items in order, with new ones added to the end.

## Loops

### The `while` loop keeps the script running

```python
while True:
    something_changed = check_devices(devices, misses, status, alerts)
    print(CLEAR_SCREEN + build_screen(devices, misses, status, alerts), flush=True)
    if something_changed:
        print(BELL, end="", flush=True)
    time.sleep(SECONDS_BETWEEN_CHECKS)
```

A `while` loop repeats as long as its condition is true. `True` is always true, so this one runs until you press Ctrl+C. Each trip round the loop is one refresh of the dashboard.

### A `for` loop visits each device

```python
for name, address in devices.items():
```

A `for` loop runs once for each item in a collection. With a router and a NAS listed, it runs twice: first with `name` set to `"Router"`, then with `name` set to `"NAS"`. If you add a third device to `devices.txt`, it runs three times, with no change to the code.

Other `for` loops work the same way: one visits each line of `devices.txt`, one visits each mounted drive, one visits each temperature sensor, and one visits each alert to show.

### A loop inside a loop finds the hottest sensor

```python
highest = None
for name in wanted_names:
    for sensor in all_sensors.get(name, []):
        if sensor.current and (highest is None or sensor.current > highest):
            highest = sensor.current
```

A CPU can have several sensors. The outer loop goes through the sensor names, and the inner loop goes through the readings under each name. `highest` starts empty and is replaced whenever a hotter reading turns up, so at the end it holds the hottest one. If it is still `None`, there was no sensor, and the dashboard says "not available".

## How the two work together to raise an alert

One missed ping is often just a Wi-Fi hiccup, so the script waits for three in a row. This is what happens to the variables if your NAS is switched off and on again:

| Trip round the loop | Ping answered? | `misses["NAS"]` | `status["NAS"]` | Alert |
| --- | --- | --- | --- | --- |
| 1 | yes | 0 | online | |
| 2 | no | 1 | online | |
| 3 | no | 2 | online | |
| 4 | no | 3 | OFFLINE | NAS went OFFLINE |
| 5 | no | 4 | OFFLINE | |
| 6 | yes | 0 | online | NAS is online again |

Trip 5 has no alert because the script compares the new status with `old_status`, the one from the trip before. It speaks up only when they differ, so you get one alert and not one every five seconds.

## Try it yourself

1. Set `MISSES_BEFORE_ALERT` to 1. Alerts come sooner, but a brief hiccup can now set one off.
2. Add a made-up device to `devices.txt`, such as `Test = 192.168.1.250`, and watch its misses count up to an alert. Pick an address nothing uses.
3. Set `HOT_TEMPERATURE` to 30 and see the CPU temperature turn red, if your computer reports one.

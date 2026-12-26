# Local-System-Health-and-Network-Monitor

A terminal dashboard script for Linux and Raspberry Pi. It checks CPU and RAM temperatures and the disk space on mounted drives, and pings key devices on your network. It alerts you in the terminal if a server or NAS goes offline.

New to Python? [HOW_IT_WORKS.md](HOW_IT_WORKS.md) explains the script through its variables and loops.

## Set up

On Debian, Ubuntu or Raspberry Pi OS:

```sh
sudo apt install git python3-venv iputils-ping
git clone https://github.com/Tylyf18/Local-System-Health-and-Network-Monitor.git
cd Local-System-Health-and-Network-Monitor
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp devices.example.txt devices.txt
```

Edit `devices.txt` and list your own devices. Git ignores this file, so your device names and addresses stay on your computer.

## Run

```sh
.venv/bin/python monitor.py
```

Press Ctrl+C to quit. Alerts appear only while the script is running.

## Good to know

- Many computers have no RAM temperature sensor that Linux can read, including the Raspberry Pi. The dashboard then says "not available on this computer".
- "All temperature sensors" lists every sensor Linux finds, under the name Linux gives it. If one of them is your CPU or RAM and the lines above missed it, add its name to `CPU_SENSORS` or `RAM_SENSORS` in `monitor.py`.
- Some devices, such as sleeping phones and some Windows PCs, don't answer pings, so they show as offline even when they are on.
- To change how often it checks, or when it warns you, edit the variables at the top of `monitor.py`.

## Test

```sh
.venv/bin/pip install pytest
.venv/bin/python -m pytest
```

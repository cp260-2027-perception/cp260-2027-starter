"""Writes labs/00-setup-check.ipynb. Kept so the notebook can be regenerated; students can ignore it."""

import json
from pathlib import Path


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n")}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.strip("\n")}


cells = [
    md("""
# Lab 0: setup check

This notebook checks that your course environment works and that your laptop can get data from your phone. Run the cells in order (Shift+Enter). If a cell fails, the message says what to fix; if you're stuck, ask on the course page.
"""),
    md("""
## 1. The environment

The first run can take a few minutes, while your computer reads the libraries from disk for the first time (OpenCV and Open3D are large). Each package is listed as it loads, with its time. Later runs take seconds.
"""),
    code("""
import importlib
import sys
import time

print("Python", sys.version.split()[0], "at", sys.executable)
ok = True
for name in ["numpy", "scipy", "pandas", "matplotlib", "sklearn", "filterpy", "skimage",
             "cv2", "open3d", "requests", "jupyterlab_aita", "perception_kit"]:
    t = time.perf_counter()
    try:
        mod = importlib.import_module(name)
        print(f"  ok   {name:15} {getattr(mod, '__version__', ''):12} {time.perf_counter() - t:5.1f} s", flush=True)
    except Exception as e:
        ok = False
        print(f"  FAIL {name:15} {type(e).__name__}: {e}", flush=True)

if "cp260-2027" not in sys.executable:
    print("\\nThis kernel is not the cp260-2027 environment. Start JupyterLab from it:"
          "  conda activate cp260-2027  then  jupyter lab")
print("\\nAll good." if ok else "\\nSome packages are missing: conda env update -f environment.yml --prune")
"""),
    md("""
## 2. Your laptop's address

Your phone needs this address when it sends data to the laptop (Sensor Logger, part 4). SensorServer, part 5, works the other way round: the laptop connects to the phone. Phone and laptop must be on the same network. If campus Wi-Fi doesn't let them reach each other, turn on your phone's hotspot and connect the laptop to it.
"""),
    code("""
from perception_kit.phone import laptop_ip

print("Laptop address:", laptop_ip())
"""),
    md("""
## 3. Pull data from phyphox

1. Install **phyphox** on your phone (Play Store or App Store).
2. Open the experiment **Acceleration with g**.
3. In its menu (⋮), turn on **Allow remote access**. phyphox shows an address like `http://192.168.1.23:8080`.
4. Type that address below and run the cell. While it records for 5 seconds, move the phone.
"""),
    code("""
from perception_kit.phone import Phyphox

PHONE = "192.168.1.23:8080"   # <- the address phyphox shows

phone = Phyphox(PHONE)
print("Experiment:", phone.config().get("title"))
print("Buffers:", phone.buffers())
acc = phone.record(5)
acc.head()
"""),
    code("""
import matplotlib.pyplot as plt

t = acc["acc_time"]
fig, ax = plt.subplots(figsize=(8, 3))
for col in ["accX", "accY", "accZ"]:
    if col in acc:
        ax.plot(t, acc[col], label=col)
ax.set_xlabel("time (s)")
ax.set_ylabel("acceleration (m/s²)")
ax.legend()
plt.show()
"""),
    md("""
## 4. Or: let the phone send data (Sensor Logger)

1. Install **Sensor Logger** on your phone.
2. Run the next cell; it prints an address like `http://192.168.1.10:8000/data`.
3. In Sensor Logger: *Settings → Data Streaming → HTTP Push*, turn it on and paste the address.
4. Turn on the Accelerometer, press *Start Recording* for a few seconds, then *Stop*.
5. Run the cell after next. On Windows, allow Python through the firewall if asked.
"""),
    code("""
from perception_kit.phone import SensorLoggerReceiver

rx = SensorLoggerReceiver(port=8000).start()
print("In Sensor Logger, push to:", rx.url)
"""),
    code("""
frames = rx.frames()
print({name: len(df) for name, df in frames.items()})
rx.stop()
frames.get("accelerometer", next(iter(frames.values()), None))
"""),
    md("""
## 5. Or: stream from SensorServer (Android only)

SensorServer is free and open source, with no paid features: you choose the sampling rate, and the laptop gets every reading as the phone takes it. It is not on the Play Store; install it from F-Droid or from its GitHub releases (https://github.com/umer0586/SensorServer/releases). iPhone users: use phyphox or Sensor Logger.

1. Open SensorServer and press **Start**. It shows an address like `ws://192.168.1.23:8080`.
2. Its *Available Sensors* tab lists your phone's sensors. The names below are the usual ones.
3. Type the address below and run the cell. While it records for 5 seconds, move the phone.
"""),
    code("""
from perception_kit.phone import SensorServer

ADDRESS = "192.168.1.23:8080"   # <- the address SensorServer shows

phone = SensorServer(ADDRESS, ["accelerometer", "gyroscope"])
frames = phone.record(5)
for name, df in frames.items():
    seconds = df["t"].iloc[-1]
    rate = f", {(len(df) - 1) / seconds:.0f} per second" if seconds > 0 else ""
    print(f"{name}: {len(df)} readings{rate}")
frames["accelerometer"].head()
"""),
    code("""
import matplotlib.pyplot as plt

fig, axes = plt.subplots(len(frames), 1, figsize=(8, 2.5 * len(frames)), sharex=True, squeeze=False)
for ax, (name, df) in zip(axes[:, 0], frames.items(), strict=True):
    for col in ["x", "y", "z"]:
        ax.plot(df["t"], df[col], label=col)
    ax.set_title(name)
    ax.legend()
axes[-1, 0].set_xlabel("time (s)")
plt.tight_layout()
plt.show()
"""),
    md("""
## 6. Save your work to GitHub

In the Git panel on the left: stage this notebook, write a message such as "Lab 0 works", commit, and push. Run `nbstripout --install` once in this folder first, so plots and outputs stay out of your commits.
"""),
]

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "CP260 (2027)", "language": "python", "name": "cp260-2027"},
        "language_info": {"name": "python"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
# Cell ids, required by nbformat 4.5.
for i, c in enumerate(nb["cells"]):
    c["id"] = f"setup-{i:02d}"

out = Path(__file__).with_name("00-setup-check.ipynb")
out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", out)

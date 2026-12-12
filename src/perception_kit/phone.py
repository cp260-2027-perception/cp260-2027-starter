"""Getting sensor data from a smartphone into a notebook.

Two apps, both free on Android and iPhone:

* **phyphox** (https://phyphox.org). Open an experiment (for example
  "Acceleration with g"), then in its menu turn on *Allow remote access*. The
  app shows an address like ``http://192.168.1.23:8080``. The laptop asks the
  phone for data::

      phone = Phyphox("192.168.1.23:8080")
      df = phone.record(5)          # 5 seconds, one column per buffer

* **Sensor Logger** (https://www.tszheichoi.com/sensorlogger). The phone sends
  data to the laptop. Start a receiver, then put the address it prints into
  Sensor Logger's *Settings → Data Streaming → HTTP Push* and start recording::

      rx = SensorLoggerReceiver().start()
      print(rx.url)                 # e.g. http://192.168.1.10:8000/data
      ...
      frames = rx.frames()          # {"accelerometer": DataFrame, ...}
      rx.stop()

* **SensorServer** (Android only, free and open source, from F-Droid or
  https://github.com/umer0586/SensorServer). The phone runs a WebSocket server
  and streams every reading, at the rate you ask for. Press *Start* in the app;
  it shows an address like ``ws://192.168.1.23:8080``::

      phone = SensorServer("192.168.1.23:8080", ["accelerometer", "gyroscope"])
      frames = phone.record(5)      # {"accelerometer": DataFrame, ...}

The phone and the laptop must be on the same network. Campus Wi-Fi often stops
devices from reaching each other; then turn on the phone's hotspot and join it
from the laptop. On Windows, allow Python through the firewall when asked.
"""

from __future__ import annotations

import json
import socket
import threading
import time
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pandas as pd
import requests
import websocket  # the websocket-client package


def laptop_ip() -> str:
    """The laptop's address on the local network (what the phone should use)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # No packet is sent: connecting a UDP socket only picks the route.
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


# --------------------------------------------------------------------------- phyphox


class PhyphoxError(RuntimeError):
    pass


class Phyphox:
    """Remote control of the phyphox app over Wi-Fi.

    ``address`` is what phyphox shows under *Allow remote access*, with or
    without ``http://``, for example ``"192.168.1.23:8080"``.
    """

    def __init__(self, address: str, timeout: float = 5.0):
        address = address.strip().rstrip("/")
        if not address.startswith(("http://", "https://")):
            address = "http://" + address
        self.url = address
        self.timeout = timeout

    def _get(self, path: str, params: dict | str | None = None) -> dict:
        try:
            r = requests.get(self.url + path, params=params, timeout=self.timeout)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            raise PhyphoxError(
                f"Could not reach phyphox at {self.url} ({e}). Is remote access on, "
                "and are the phone and laptop on the same network?"
            ) from e

    def config(self) -> dict:
        """The open experiment: title, buffers, inputs (``/config``)."""
        return self._get("/config")

    def buffers(self) -> list[str]:
        """Names of the open experiment's data buffers, e.g. ``accX``, ``acc_time``."""
        return [b["name"] for b in self.config().get("buffers", [])]

    def _control(self, cmd: str) -> None:
        if not self._get("/control", {"cmd": cmd}).get("result"):
            raise PhyphoxError(f"phyphox refused '{cmd}'.")

    def start(self) -> None:
        self._control("start")

    def stop(self) -> None:
        self._control("stop")

    def clear(self) -> None:
        self._control("clear")

    def status(self) -> dict:
        """``{"session", "measuring", "timedRun", "countDown"}``."""
        return self._get("/get").get("status", {})

    def read(self, *buffers: str) -> pd.DataFrame:
        """All values recorded so far, one column per buffer (all buffers if none named).

        Buffers of different lengths are padded with NaN at the end.
        """
        names = list(buffers) or self.buffers()
        if not names:
            raise PhyphoxError("The open experiment has no buffers.")
        # Build the query by hand: phyphox wants "name=full" pairs as given.
        query = "&".join(f"{requests.utils.quote(n)}=full" for n in names)
        data = self._get("/get?" + query)["buffer"]
        return pd.DataFrame({n: pd.Series(data[n]["buffer"], dtype=float) for n in names})

    def record(self, seconds: float, *buffers: str) -> pd.DataFrame:
        """Clear, record for ``seconds``, stop, and return the data."""
        self.clear()
        self.start()
        try:
            time.sleep(seconds)
        finally:
            self.stop()
        return self.read(*buffers)


# ------------------------------------------------------------------- Sensor Logger


class SensorLoggerReceiver:
    """Receives Sensor Logger's *HTTP Push* on the laptop.

    Each push is ``{"messageId", "sessionId", "deviceId", "payload": [...]}`` and
    each payload entry is ``{"name": "accelerometer", "time": <ns>, "values":
    {"x": .., "y": .., "z": ..}}``.
    """

    def __init__(self, port: int = 8000, host: str = "0.0.0.0"):
        self.host, self.port = host, port
        self.messages: list[dict] = []
        self._lock = threading.Lock()
        self._server: ThreadingHTTPServer | None = None

    @property
    def url(self) -> str:
        return f"http://{laptop_ip()}:{self.port}/data"

    def start(self) -> SensorLoggerReceiver:
        receiver = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                try:
                    msg = json.loads(self.rfile.read(length) or b"{}")
                except json.JSONDecodeError:
                    self.send_error(400, "Expected JSON")
                    return
                with receiver._lock:
                    receiver.messages.append(msg)
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"success")

            def log_message(self, *args):  # keep the notebook quiet
                pass

        self._server = ThreadingHTTPServer((self.host, self.port), Handler)
        self.port = self._server.server_address[1]  # the real port if 0 was asked for
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    def clear(self) -> None:
        with self._lock:
            self.messages.clear()

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()

    def frames(self) -> dict[str, pd.DataFrame]:
        """One DataFrame per sensor, sorted by time.

        Columns: ``t`` (seconds since the first reading of that sensor),
        ``time_ns`` (the phone's clock), then the sensor's values.
        """
        rows: dict[str, list[dict]] = defaultdict(list)
        with self._lock:
            messages = list(self.messages)
        for msg in messages:
            entries = msg.get("payload", []) if isinstance(msg, dict) else msg
            for e in entries or []:
                if not isinstance(e, dict) or "name" not in e or "time" not in e:
                    continue
                values = e.get("values")
                if not isinstance(values, dict):
                    # Some Android sensors put their fields beside name and time.
                    values = {k: v for k, v in e.items() if k not in ("name", "time")}
                rows[e["name"]].append({"time_ns": int(e["time"]), **values})
        out = {}
        for name, r in rows.items():
            df = pd.DataFrame(r).sort_values("time_ns").reset_index(drop=True)
            df.insert(0, "t", (df["time_ns"] - df["time_ns"].iloc[0]) / 1e9)
            out[name] = df
        return out


# -------------------------------------------------------------------- SensorServer

# Names for the values of common sensors; others get v0, v1, ...
_AXES = {
    "accelerometer": ["x", "y", "z"],
    "gyroscope": ["x", "y", "z"],
    "magnetic_field": ["x", "y", "z"],
    "gravity": ["x", "y", "z"],
    "linear_acceleration": ["x", "y", "z"],
    "rotation_vector": ["x", "y", "z", "w", "heading_accuracy"],
    "game_rotation_vector": ["x", "y", "z", "w"],
    "light": ["lux"],
    "pressure": ["hpa"],
    "proximity": ["cm"],
}


def _short(sensor_type: str) -> str:
    return sensor_type.removeprefix("android.sensor.")


def _full(name: str) -> str:
    return name if "." in name else "android.sensor." + name


class SensorServerError(RuntimeError):
    pass


class SensorServer:
    """Streams sensors from the SensorServer Android app over a WebSocket.

    ``address`` is what the app shows after *Start*, with or without ``ws://``,
    for example ``"192.168.1.23:8080"``. ``sensors`` are Android sensor types,
    short (``"accelerometer"``) or full (``"android.sensor.accelerometer"``);
    the app's *Available Sensors* list shows what your phone has. Add ``"gps"``
    for location (turn on location access for the app first).

    Set the sampling rate in the app's settings. ``record(seconds)`` returns the
    data; or ``start()``, do something, then ``frames()`` and ``stop()``.
    """

    def __init__(self, address: str, sensors=("accelerometer",), timeout: float = 5.0):
        address = address.strip().rstrip("/")
        for prefix in ("ws://", "http://"):
            address = address.removeprefix(prefix)
        self.url = "ws://" + address
        if isinstance(sensors, str):
            sensors = [sensors]
        self.sensors = [s for s in sensors if s != "gps"]
        self.gps = "gps" in sensors
        if not self.sensors and not self.gps:
            raise ValueError("Name at least one sensor.")
        self.timeout = timeout
        self.messages: list[dict] = []   # {"type": ..., plus the app's fields}
        self.errors: list[str] = []
        self._lock = threading.Lock()
        self._sockets: list[websocket.WebSocket] = []
        self._threads: list[threading.Thread] = []
        self._running = False

    def _endpoints(self) -> list[tuple[str, str | None]]:
        out = []
        if self.sensors:
            types = json.dumps([_full(s) for s in self.sensors], separators=(",", ":"))
            out.append((self.url + "/sensors/connect?types=" + requests.utils.quote(types),
                        None))
        if self.gps:
            out.append((self.url + "/gps", "gps"))
        return out

    def _connect(self, url: str) -> websocket.WebSocket:
        try:
            return websocket.create_connection(url, timeout=self.timeout)
        except (OSError, websocket.WebSocketException) as e:
            raise SensorServerError(
                f"Could not reach SensorServer at {self.url} ({e}). Did you press Start "
                "in the app, is the address right, and are the phone and laptop on the "
                "same network?"
            ) from e

    def _listen(self, ws: websocket.WebSocket, kind: str | None) -> None:
        ws.settimeout(0.5)   # wake up regularly to notice stop()
        while self._running:
            try:
                raw = ws.recv()
            except websocket.WebSocketTimeoutException:
                continue
            except (OSError, websocket.WebSocketException) as e:
                if self._running:
                    self.errors.append(f"connection closed: {e}")
                return
            try:
                msg = json.loads(raw)
            except (TypeError, json.JSONDecodeError):
                continue
            if not isinstance(msg, dict):
                continue
            msg.setdefault("type", kind or (_full(self.sensors[0]) if self.sensors else ""))
            with self._lock:
                self.messages.append(msg)

    def start(self) -> SensorServer:
        if self._running:
            return self
        sockets = []
        try:
            for url, kind in self._endpoints():
                sockets.append((self._connect(url), kind))
        except SensorServerError:
            for ws, _ in sockets:
                ws.close()
            raise
        self._running = True
        for ws, kind in sockets:
            t = threading.Thread(target=self._listen, args=(ws, kind), daemon=True)
            t.start()
            self._sockets.append(ws)
            self._threads.append(t)
        return self

    def stop(self) -> None:
        self._running = False
        for t in self._threads:
            t.join(timeout=2)
        for ws in self._sockets:
            try:
                ws.close()
            except Exception:
                pass
        self._sockets, self._threads = [], []

    def clear(self) -> None:
        with self._lock:
            self.messages.clear()

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()

    def record(self, seconds: float) -> dict[str, pd.DataFrame]:
        """Clear, stream for ``seconds``, stop, and return :meth:`frames`."""
        self.clear()
        self.start()
        try:
            time.sleep(seconds)
        finally:
            self.stop()
        return self.frames()

    def frames(self) -> dict[str, pd.DataFrame]:
        """One DataFrame per sensor (short names, e.g. ``"accelerometer"``), sorted by time.

        Sensors: ``t`` (seconds since that sensor's first reading), ``time_ns`` (the
        phone's sensor clock), the values (``x``, ``y``, ``z`` for motion sensors),
        and ``accuracy``. GPS: ``t``, ``time_ms`` (UTC, milliseconds) and the app's fields.
        """
        rows: dict[str, list[dict]] = defaultdict(list)
        with self._lock:
            messages = list(self.messages)
        for m in messages:
            name = _short(str(m.get("type", "")))
            if name == "gps":
                if "time" in m:
                    rows["gps"].append({"time_ms": int(m["time"]),
                                        **{k: v for k, v in m.items()
                                           if k not in ("type", "time")}})
                continue
            values = m.get("values")
            if "timestamp" not in m or not isinstance(values, list):
                continue
            axes = _AXES.get(name, [])
            row = {"time_ns": int(m["timestamp"])}
            for i, v in enumerate(values):
                row[axes[i] if i < len(axes) else f"v{i}"] = v
            if "accuracy" in m:
                row["accuracy"] = m["accuracy"]
            rows[name].append(row)
        out = {}
        for name, r in rows.items():
            clock = "time_ms" if name == "gps" else "time_ns"
            scale = 1e3 if name == "gps" else 1e9
            df = pd.DataFrame(r).sort_values(clock).reset_index(drop=True)
            df.insert(0, "t", (df[clock] - df[clock].iloc[0]) / scale)
            out[name] = df
        return out

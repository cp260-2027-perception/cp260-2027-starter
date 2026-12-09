"""Tests for perception_kit.phone, with a fake phyphox and a fake Sensor Logger."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlparse

import pytest
import requests

from perception_kit.phone import Phyphox, PhyphoxError, SensorLoggerReceiver, laptop_ip


class FakePhyphox:
    """Answers /config, /control and /get like the phyphox app."""

    def __init__(self):
        self.measuring = False
        self.data = {"acc_time": [], "accX": [], "accY": []}
        self.commands = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                u = urlparse(self.path)
                q = parse_qsl(u.query, keep_blank_values=True)
                if u.path == "/config":
                    body = {"title": "Acceleration with g",
                            "buffers": [{"name": n, "size": 0} for n in fake.data]}
                elif u.path == "/control":
                    cmd = dict(q)["cmd"]
                    fake.commands.append(cmd)
                    if cmd == "start":
                        fake.measuring = True
                        # The phone records while measuring; acc_time is one longer.
                        fake.data = {"acc_time": [0.0, 0.01, 0.02], "accX": [1.0, 2.0],
                                     "accY": [3.0, 4.0]}
                    elif cmd == "stop":
                        fake.measuring = False
                    elif cmd == "clear":
                        fake.data = {k: [] for k in fake.data}
                    body = {"result": cmd in ("start", "stop", "clear")}
                elif u.path == "/get":
                    body = {"buffer": {n: {"size": 0, "updateMode": "full",
                                           "buffer": fake.data[n]} for n, _ in q},
                            "status": {"session": "s1", "measuring": fake.measuring,
                                       "timedRun": False, "countDown": 0}}
                else:
                    self.send_error(404)
                    return
                raw = json.dumps(body).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.address = f"127.0.0.1:{self.server.server_address[1]}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def fake_phone():
    f = FakePhyphox()
    yield f
    f.close()


def test_phyphox_buffers_and_record(fake_phone):
    phone = Phyphox(fake_phone.address)
    assert phone.buffers() == ["acc_time", "accX", "accY"]
    df = phone.record(0)
    assert fake_phone.commands == ["clear", "start", "stop"]
    assert list(df.columns) == ["acc_time", "accX", "accY"]
    assert len(df) == 3 and df["accX"].isna().sum() == 1   # shorter buffer padded
    assert phone.read("accX")["accX"].tolist() == [1.0, 2.0]


def test_phyphox_status_and_address_forms(fake_phone):
    assert Phyphox(f"http://{fake_phone.address}/").status()["session"] == "s1"


def test_phyphox_unreachable_says_what_to_check():
    with pytest.raises(PhyphoxError, match="same network"):
        Phyphox("127.0.0.1:9", timeout=0.5).config()


def push(url, payload):
    return requests.post(url, json={"messageId": 0, "sessionId": "s", "deviceId": "d",
                                    "payload": payload}, timeout=5)


def test_sensor_logger_receiver_groups_by_sensor():
    with SensorLoggerReceiver(port=0, host="127.0.0.1") as rx:
        url = f"http://127.0.0.1:{rx.port}/data"
        r = push(url, [
            {"name": "accelerometer", "time": 2_000_000_000, "values": {"x": 2, "y": 0, "z": 9}},
            {"name": "accelerometer", "time": 1_000_000_000, "values": {"x": 1, "y": 0, "z": 9}},
            {"name": "location", "time": 1_500_000_000,
             "values": {"latitude": 13.0, "longitude": 77.5}},
        ])
        assert r.text == "success"
        # Android: some sensors put their fields beside name and time.
        push(url, [{"name": "light", "time": 5, "lux": 120.0, "accuracy": 3}])
        assert requests.post(url, data="not json", timeout=5).status_code == 400
        frames = rx.frames()

    acc = frames["accelerometer"]
    assert acc["x"].tolist() == [1, 2]                    # sorted by time
    assert acc["t"].tolist() == [0.0, 1.0]
    assert frames["location"]["latitude"].iloc[0] == 13.0
    assert frames["light"]["lux"].iloc[0] == 120.0


def test_laptop_ip_is_an_address():
    assert laptop_ip().count(".") == 3

"""串口探测与读取单测：自动选口、跨平台端口名回退、断线/插拔重连。

不依赖真实硬件：用一个假的 serial 模块喂帧。
"""

from __future__ import annotations

import types

import pytest

from arm_mirror import config, protocol, serial_link

# ---------------- 端口探测 ----------------

def _touch(tmp_path, name="ttyFAKE0"):
    p = tmp_path / name
    p.write_text("", encoding="utf-8")
    return str(p)


def test_resolve_port_uses_existing_explicit_port(tmp_path):
    fake = _touch(tmp_path)
    assert config.resolve_port(fake) == fake


def test_resolve_port_falls_back_when_configured_name_is_foreign(tmp_path, monkeypatch):
    """配置里留着 Windows 的 COM8，在 Linux 上应该回退到探测结果。"""
    fake = _touch(tmp_path)
    monkeypatch.setattr(config, "candidate_ports", lambda: [fake])
    assert config.resolve_port("COM8") == fake


def test_resolve_port_none_when_nothing_found(monkeypatch):
    monkeypatch.setattr(config, "candidate_ports", list)
    assert config.resolve_port("COM8") is None


def test_resolve_port_skips_missing_candidates(tmp_path, monkeypatch):
    good = _touch(tmp_path)
    monkeypatch.setattr(config, "candidate_ports", lambda: ["/dev/does-not-exist", good])
    assert config.resolve_port(None) == good


def test_candidate_ports_prefers_by_id(monkeypatch):
    """by-id 软链排在最前（插拔不变名）。"""
    def fake_glob(pattern):
        return {
            "/dev/serial/by-id/*": ["/dev/serial/by-id/usb-BOARD"],
            "/dev/ttyUSB*": ["/dev/ttyUSB0"],
            "/dev/ttyACM*": [],
            "/dev/ttyAMA*": ["/dev/ttyAMA0"],
        }[pattern]

    monkeypatch.setattr(config.glob, "glob", fake_glob)
    assert config.candidate_ports() == [
        "/dev/serial/by-id/usb-BOARD", "/dev/ttyUSB0", "/dev/ttyAMA0"]


def test_candidate_ports_ignores_phantom_ttys(monkeypatch):
    """/dev/ttyS* 不参与自动探测（x86 上大多是打不开的幽灵口）。"""
    def fake_glob(pattern):
        return ["/dev/ttyS0", "/dev/ttyS1"] if pattern == "/dev/ttyS*" else []

    monkeypatch.setattr(config.glob, "glob", fake_glob)
    assert "/dev/ttyS0" not in config.candidate_ports()


def test_port_present(tmp_path):
    assert serial_link.port_present(_touch(tmp_path))
    assert not serial_link.port_present("COM8")
    assert not serial_link.port_present("")


def test_quoted_port_value(tmp_path):
    p = tmp_path / "joints.yaml"
    p.write_text('serial:\n  port: "/dev/ttyUSB0"\n  baud: 115200\n', encoding="utf-8")
    assert config.serial(p)["port"] == "/dev/ttyUSB0"


def test_empty_port_means_auto(tmp_path):
    p = tmp_path / "joints.yaml"
    p.write_text("serial:\n  port:\n  baud: 115200\n", encoding="utf-8")
    assert config.serial(p)["port"] == ""


def test_missing_port_message_mentions_dialout():
    msg = serial_link.missing_port_message("COM8", 115200)
    assert "COM8" in msg and "dialout" in msg


# ---------------- 读帧 / 重连（假 serial） ----------------

class FakeSerialException(Exception):
    pass


class FakePort:
    """读空之后抛断线异常，模拟拔掉 USB。"""

    def __init__(self, payloads):
        self.buf = bytearray(b"".join(payloads))
        self.closed = False

    def read(self, size):
        if not self.buf:
            raise FakeSerialException("device disconnected")
        chunk = bytes(self.buf[:size])
        del self.buf[:size]
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True
        return False


def _fake_serial(monkeypatch, payloads):
    seq = list(payloads)
    opened = []

    class FakeSerial(FakePort):
        def __init__(self, port, baud, timeout=None):
            opened.append(port)
            super().__init__(seq.pop(0) if seq else [])

    fake_module = types.SimpleNamespace(Serial=FakeSerial,
                                        SerialException=FakeSerialException)
    monkeypatch.setattr(serial_link, "serial", fake_module)
    return opened


def test_read_frames_streams(monkeypatch, tmp_path):
    frames = [protocol.encode(i, i * 10, [0.1 * i] * 6, [0.0] * 6) for i in range(3)]
    _fake_serial(monkeypatch, [frames])
    port = _touch(tmp_path)
    got = []
    gen = serial_link.read_frames(port)
    with pytest.raises(FakeSerialException):
        for frame in gen:
            got.append(frame.seq)
    assert got == [0, 1, 2]


def test_read_frames_reconnects_after_unplug(monkeypatch, tmp_path):
    first = [protocol.encode(1, 10, [0.0] * 6, [0.0] * 6)]
    second = [protocol.encode(2, 20, [0.0] * 6, [0.0] * 6)]
    opened = _fake_serial(monkeypatch, [first, second])
    monkeypatch.setattr(serial_link.time, "sleep", lambda _s: None)
    port = _touch(tmp_path)

    msgs = []
    gen = serial_link.read_frames(port, reconnect=True, on_status=msgs.append)
    got = [next(gen).seq, next(gen).seq]
    gen.close()

    assert got == [1, 2]
    assert opened == [port, port]
    assert sum("已连接" in m for m in msgs) == 2
    assert any("断开" in m for m in msgs)


def test_read_frames_waits_for_device_then_connects(monkeypatch, tmp_path):
    """插件没插时等待，插上后自动连上（第一个候选为 None）。"""
    payload = [protocol.encode(7, 70, [0.0] * 6, [0.0] * 6)]
    _fake_serial(monkeypatch, [payload])
    port = _touch(tmp_path)
    calls = {"n": 0}

    def fake_resolve(preferred=None):
        calls["n"] += 1
        return None if calls["n"] == 1 else port

    monkeypatch.setattr(serial_link, "resolve_port", fake_resolve)
    monkeypatch.setattr(serial_link.time, "sleep", lambda _s: None)

    msgs = []
    gen = serial_link.read_frames(None, reconnect=True, on_status=msgs.append)
    assert next(gen).seq == 7
    gen.close()
    assert any("等待插入" in m for m in msgs)


def test_read_frames_honours_should_stop_while_waiting(monkeypatch):
    """等待重连期间 --seconds 到点要能退出。"""
    monkeypatch.setattr(serial_link, "resolve_port", lambda preferred=None: None)
    monkeypatch.setattr(serial_link.time, "sleep", lambda _s: None)
    calls = {"n": 0}

    def stop():
        calls["n"] += 1
        return calls["n"] > 2

    msgs = []
    got = list(serial_link.read_frames(None, reconnect=True,
                                       on_status=msgs.append, should_stop=stop))
    assert got == []
    assert msgs and "等待插入" in msgs[0]


def test_read_frames_raises_without_reconnect(monkeypatch):
    monkeypatch.setattr(serial_link, "resolve_port", lambda preferred=None: None)
    with pytest.raises(serial_link.SerialPortMissing):
        next(serial_link.read_frames("COM8"))

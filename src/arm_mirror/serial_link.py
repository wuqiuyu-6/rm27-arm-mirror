"""串口读取：自动定位设备，把串口字节流变成协议帧。

- 端口为空或不存在时自动探测（见 config.resolve_port）；
- `reconnect=True` 时设备没插 / 掉线都会等待重连（网页端和 CLI 默认都用这个）；
- 读串口不向真机发任何数据。
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable, Iterator

import serial
import serial.tools.list_ports

from .config import BY_ID_GLOB, candidate_ports, port_exists, resolve_port
from .protocol import Frame, iter_frames

DEFAULT_BAUD = 115200
DEFAULT_PORT = ""          # 运行期由 resolve_port() 决定；空 = 自动探测

READ_TIMEOUT = 0.05
RETRY_DELAY = 1.0


class SerialPortMissing(RuntimeError):
    """一个可用串口都没有（或指定的端口不存在）。"""


def _comports() -> list:
    """pyserial 的端口枚举；后端不可用时返回空表而不是崩掉。"""
    try:
        return list(serial.tools.list_ports.comports())
    except Exception:  # pragma: no cover - 依赖驱动的边缘情况
        return []


def available_ports() -> list[str]:
    """pyserial 枚举到的端口 + Linux 的 by-id 软链（comports 不列这些）。"""
    ports = [p.device for p in _comports()]
    if sys.platform.startswith("win"):
        return ports
    for path in candidate_ports():
        if path not in ports:
            ports.append(path)
    return ports


def _unnamed(port: object) -> bool:
    desc = (getattr(port, "description", "") or "").strip().lower()
    return desc in ("", "n/a")


def describe_ports() -> str:
    """给报错信息用：`/dev/ttyUSB0 (USB-Serial Controller)` 这样的列表。

    主板上的幽灵串口（描述为 n/a）不列出来，免得刷屏；`--list` 会显示全部。
    """
    comports = _comports()
    names = {p.device for p in comports}
    items = [f"{p.device} ({p.description})" for p in comports if not _unnamed(p)]
    items += [path for path in candidate_ports() if path not in names]
    if items:
        return ", ".join(items)
    hidden = sum(1 for p in comports if _unnamed(p))
    return f"（无；另有 {hidden} 个无描述端口，可 --port 手动指定）" if hidden else "（无）"


def port_present(port: str | None) -> bool:
    """端口当前是否可用（网页端轮询用，不会真的打开端口）。"""
    if not port:
        return False
    return port in available_ports() or port_exists(port)


def missing_port_message(preferred: str | None, baud: int) -> str:
    wanted = f"指定的 {preferred} 不存在" if preferred else "没有检测到串口"
    return (
        f"{wanted}（当前可用：{describe_ports()}）。\n"
        "  1) 检查 USB 线 / 板子是否上电，设备应出现在上面的列表里；\n"
        "  2) 显式指定端口：--port /dev/ttyUSB0（板载 UART：/dev/ttyS0 或 /dev/ttyAMA0）；\n"
        "  3) 打开时 Permission denied：sudo usermod -aG dialout $USER 后重新登录。\n"
        f"  波特率 {baud}，by-id 名字形如 {BY_ID_GLOB}，插拔不变名。"
    )


def _chunks(ser: serial.Serial, read_size: int) -> Iterator[bytes]:
    while True:
        data = ser.read(read_size)
        if data:
            yield data


def open_serial(port: str, baud: int = DEFAULT_BAUD) -> serial.Serial:
    return serial.Serial(port, baud, timeout=READ_TIMEOUT)


def read_frames(port: str | None = None, baud: int = DEFAULT_BAUD,
                check_crc: bool = True, read_size: int = 512,
                reconnect: bool = False,
                on_status: Callable[[str], None] | None = None,
                should_stop: Callable[[], bool] | None = None) -> Iterator[Frame]:
    """持续读帧。

    port 为空或不存在时自动探测；reconnect=True 时插拔/掉线都会自动重连，
    否则端口不可用立刻抛 SerialPortMissing。
    should_stop 用来在等待重连期间按时退出（例如 `--seconds` 到点）。
    """
    say = on_status or (lambda msg: None)
    last_msg: str | None = None

    def say_once(msg: str) -> None:
        """同一条状态别每秒刷屏（例如权限没开的无限重试）。"""
        nonlocal last_msg
        if msg != last_msg:
            last_msg = msg
            say(msg)

    while True:
        if should_stop is not None and should_stop():
            return
        target = resolve_port(port)
        if target is None:
            if not reconnect:
                raise SerialPortMissing(missing_port_message(port, baud))
            say_once(missing_port_message(port, baud).splitlines()[0] + "，等待插入…")
            time.sleep(RETRY_DELAY)
            continue

        try:
            ser = open_serial(target, baud)
        except (serial.SerialException, OSError) as exc:
            if not reconnect:
                if isinstance(exc, serial.SerialException):
                    raise
                raise serial.SerialException(str(exc)) from exc
            say_once(f"打不开 {target}：{exc}；{RETRY_DELAY:g} 秒后重试…")
            time.sleep(RETRY_DELAY)
            continue

        say_once(f"已连接 {target} @ {baud}")
        try:
            with ser:
                yield from iter_frames(_chunks(ser, read_size), check_crc=check_crc)
        except (serial.SerialException, OSError) as exc:
            if not reconnect:
                raise
            say_once(f"{target} 断开：{exc}；等待重连…")
            time.sleep(RETRY_DELAY)

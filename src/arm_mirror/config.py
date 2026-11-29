"""配置读取：六轴映射（sign/zero）与串口参数。

`config/joints.yaml` 是唯一来源；CLI 参数只做临时覆盖。
不依赖 PyYAML —— 本文件结构固定（两层键值），用极简解析即可。

串口定位规则（`resolve_port`）：

1. 配置 / `--port` 给了端口且**确实存在** → 用它；
2. 否则自动探测，Linux 顺序为
   `/dev/serial/by-id/*` → `/dev/ttyUSB*` → `/dev/ttyACM*` → `/dev/ttyAMA*`，
   Windows 取 COM 口、USB 串口优先；
3. 都没有 → 返回 None，由调用方给出提示。

所以配置里留着 Windows 的 `COM8` 在 Ubuntu 上不会卡死：探测不到就自动换成本机设备。
x86 上的 `/dev/ttyS*` 大多是主板上的“幽灵”串口（打开即超时），不参与自动探测，
板载 UART 请显式写 `--port /dev/ttyS0`（树莓派等为 `/dev/ttyAMA0`，已在探测范围内）。
"""

from __future__ import annotations

import glob
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "config" / "joints.yaml"

JOINT_NAMES = ("joint1", "joint2", "joint3", "joint4", "joint5", "joint6")

BY_ID_GLOB = "/dev/serial/by-id/*"
LINUX_PORT_GLOBS = ("/dev/ttyUSB*", "/dev/ttyACM*", "/dev/ttyAMA*")


def _scalar(text: str) -> Any:
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    try:
        return float(text) if any(c in text for c in ".eE") else int(text)
    except ValueError:
        return text


def parse(text: str) -> dict[str, dict[str, Any]]:
    """解析两层 YAML（section: 下面一排 key: value），忽略注释与空行。"""
    data: dict[str, dict[str, Any]] = {}
    section: str | None = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if not line.startswith((" ", "\t")) and line.rstrip().endswith(":"):
            section = line.strip()[:-1]
            data[section] = {}
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        if section is None:
            continue
        data[section][key.strip()] = _scalar(value)
    return data


def load(path: Path | str | None = None) -> dict[str, dict[str, Any]]:
    p = Path(path) if path else DEFAULT_CONFIG
    if not p.is_file():
        raise FileNotFoundError(f"找不到配置文件 {p}")
    return parse(p.read_text(encoding="utf-8"))


def joint_map(path: Path | str | None = None) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """返回 (sign, zero)，各 6 个值；缺项按恒等/零处理。"""
    cfg = load(path)
    sign_cfg = cfg.get("sign", {})
    zero_cfg = cfg.get("zero", {})
    sign = tuple(float(sign_cfg.get(n, 1.0)) for n in JOINT_NAMES)
    zero = tuple(float(zero_cfg.get(n, 0.0)) for n in JOINT_NAMES)
    return sign, zero


def is_windows() -> bool:
    return sys.platform.startswith("win")


def _linux_candidates() -> list[str]:
    """按优先级列出 Linux 上可能是控制板的串口（by-id 软链最稳，插拔不变名）。"""
    found = sorted(glob.glob(BY_ID_GLOB))
    for pattern in LINUX_PORT_GLOBS:
        found += sorted(glob.glob(pattern))
    return found


def _windows_candidates() -> list[str]:
    try:
        from serial.tools import list_ports
    except Exception:  # pragma: no cover - 没装 pyserial 时降级
        return []

    def order(port: Any) -> tuple[int, int, str]:
        device = port.device or ""
        m = re.search(r"(\d+)$", device)
        usb = "usb" in (port.hwid or "").lower()
        return (0 if usb else 1, int(m.group(1)) if m else 10 ** 6, device)

    return [p.device for p in sorted(list_ports.comports(), key=order)]


def candidate_ports() -> list[str]:
    """自动探测的候选端口（按优先级，未去重校验存在性）。"""
    return _windows_candidates() if is_windows() else _linux_candidates()


def default_port() -> str:
    """没显式配置时的首选端口；找不到返回空串。"""
    ports = candidate_ports()
    return ports[0] if ports else ""


def port_exists(port: str | None) -> bool:
    """端口是否真的可用（Linux 看设备节点，Windows 看 pyserial 枚举）。"""
    port = (port or "").strip()
    if not port:
        return False
    if is_windows():
        try:
            from serial.tools import list_ports
            return any((p.device or "").lower() == port.lower() for p in list_ports.comports())
        except Exception:  # pragma: no cover
            return False
    return Path(port).exists()


def resolve_port(preferred: str | None = None) -> str | None:
    """确定实际要用的串口：优先 preferred（存在才用），否则自动探测。

    返回 None 表示当前没有任何可用串口。配置里写的是别的平台的端口名
    （如 Ubuntu 上的 `COM8`）时会自动回退到本机探测结果。
    """
    preferred = (preferred or "").strip()
    if preferred and port_exists(preferred):
        return preferred
    for port in candidate_ports():
        if port != preferred and port_exists(port):
            return port
    return None


def serial(path: Path | str | None = None) -> dict[str, Any]:
    """读 serial 段；port 为空表示“自动探测”（不在这里替用户选）。"""
    cfg = load(path).get("serial", {})
    return dict(port=str(cfg.get("port") or ""),
                baud=int(cfg.get("baud", 115200)))

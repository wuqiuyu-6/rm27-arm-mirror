"""网页上位机：串口帧 → 位姿会话 → 网页界面。

现在这里只做**串口到会话的接线**：MuJoCo、页面、HTTP 全部由 `armview` 提供。
同样的页面也能被 CAN（arm-pc-sim）或回放数据驱动。

    python -m arm_mirror.web --port 8007
    python -m arm_mirror.web --port 8007 --no-serial     # 没有真机也能看页面
"""

from __future__ import annotations

import argparse
import threading
import time

import numpy as np
from armview import ArmModel, PoseSession, PoseViewer

from .config import joint_map as _joint_map
from .config import resolve_port
from .config import serial as _serial_cfg


def _serial_loop(session: PoseSession, sign: np.ndarray, zero: np.ndarray,
                 port: str | None, baud: int) -> None:
    """串口线程：断线/拔插自动重连，重连期间只更新状态，不动仿真。"""
    from .serial_link import describe_ports, read_frames

    while True:
        target = resolve_port(port)
        if target is None:
            listing = describe_ports()
            message = "未检测到串口，插上后自动连接"
            if listing != "（无）":
                message += f"（当前：{listing}）"
            session.set_status(False, message, port="", source="serial")
            time.sleep(2.0)
            continue

        session.set_status(True, f"已连接 {target}", port=target, source="serial")
        try:
            for frame in read_frames(target, baud):
                session.feed(sign * np.asarray(frame.q) + zero,
                             tau=frame.tau, raw=frame.q, source="serial")
        except Exception as exc:      # 掉线重连
            session.set_status(False, f"断开：{exc}", port=target, source="serial")
            time.sleep(1.0)


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="arm_mirror.web", description="RM27 网页上位机")
    ap.add_argument("--port", type=int, default=8007, help="网页监听端口")
    ap.add_argument("--serial-port", default=None,
                    help="串口（默认读 config/joints.yaml；留空/不存在则自动探测）")
    ap.add_argument("--model", default=None,
                    help="MJCF 路径（默认 armview 自带的 arm_v7_scene.xml）")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--no-serial", action="store_true", help="不接串口，只驱动仿真")
    return ap


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)

    sign, zero = _joint_map()
    sign = np.asarray(sign, dtype=float)
    zero = np.asarray(zero, dtype=float)

    port = args.serial_port
    if port is None:
        port = _serial_cfg()["port"]

    model = ArmModel(args.model) if args.model else ArmModel()
    session = PoseSession(model)
    viewer = PoseViewer(session, port=args.port, title="RM27 · 真机姿态镜像").start()

    print(f"网页上位机: {viewer.url}")
    print(f"模型 {model.path}")
    if not args.no_serial:
        chosen = resolve_port(port)
        print(f"串口 {chosen or '未检测到（插上会自动连接）'}"
              + (f"（配置 {port}）" if port else ""))
        threading.Thread(target=_serial_loop, args=(session, sign, zero, port, args.baud),
                         name="arm-mirror-serial", daemon=True).start()

    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        viewer.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

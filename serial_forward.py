#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
串口双向转发：将端口 A 收到的数据写入端口 B，端口 B 收到的数据写入端口 A。

示例:
  python serial_forward.py COM1 COM11
  python serial_forward.py COM1 COM11 --baud 115200
  python serial_forward.py COM1 COM11 --no-log   # 关闭控制台打印

依赖: pip install pyserial
"""

from __future__ import annotations

import argparse
import sys
import threading
import time
from datetime import datetime

try:
    import serial
except ImportError:
    print("请先安装 pyserial: pip install pyserial", file=sys.stderr)
    sys.exit(1)


def _format_payload(data: bytes, max_bytes: int = 128) -> str:
    head = data[:max_bytes]
    spaced = " ".join(f"{b:02x}" for b in head)
    if len(data) > max_bytes:
        spaced += f" ...(+{len(data) - max_bytes} B)"
    return spaced


def _log_forward(
    src_label: str,
    dst_label: str,
    chunk: bytes,
    log_lock: threading.Lock,
) -> None:
    ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    line = f"[{ts}] {src_label} -> {dst_label} | {len(chunk)} B | {_format_payload(chunk)}"
    with log_lock:
        print(line, flush=True)


def _forward_loop(
    src: serial.Serial,
    dst: serial.Serial,
    src_label: str,
    dst_label: str,
    stop: threading.Event,
    poll_sleep: float,
    log_lock: threading.Lock,
    enable_log: bool,
) -> None:
    while not stop.is_set():
        try:
            n = src.in_waiting
            if n:
                chunk = src.read(n)
                if chunk:
                    if enable_log:
                        _log_forward(src_label, dst_label, chunk, log_lock)
                    dst.write(chunk)
                    dst.flush()
            else:
                time.sleep(poll_sleep)
        except serial.SerialException:
            if not stop.is_set():
                raise


def run_forward(
    port_a: str,
    port_b: str,
    baudrate: int,
    bytesize: int,
    parity: int,
    stopbits: float,
    poll_sleep: float,
    enable_log: bool = True,
) -> None:
    ser_a = serial.Serial(
        port=port_a,
        baudrate=baudrate,
        bytesize=bytesize,
        parity=parity,
        stopbits=stopbits,
        timeout=0,
        write_timeout=None,
    )
    ser_b = serial.Serial(
        port=port_b,
        baudrate=baudrate,
        bytesize=bytesize,
        parity=parity,
        stopbits=stopbits,
        timeout=0,
        write_timeout=None,
    )

    stop = threading.Event()
    log_lock = threading.Lock()

    t_ab = threading.Thread(
        target=_forward_loop,
        args=(ser_a, ser_b, port_a, port_b, stop, poll_sleep, log_lock, enable_log),
        daemon=True,
        name=f"{port_a}->{port_b}",
    )
    t_ba = threading.Thread(
        target=_forward_loop,
        args=(ser_b, ser_a, port_b, port_a, stop, poll_sleep, log_lock, enable_log),
        daemon=True,
        name=f"{port_b}->{port_a}",
    )

    if enable_log:
        print(f"转发已启动: {port_a} <-> {port_b}，波特率 {baudrate}（每次转发会打印）。按 Ctrl+C 退出。")
    else:
        print(f"转发已启动: {port_a} <-> {port_b}，波特率 {baudrate}。按 Ctrl+C 退出。")
    t_ab.start()
    t_ba.start()

    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n正在关闭串口…")
    finally:
        stop.set()
        t_ab.join(timeout=2.0)
        t_ba.join(timeout=2.0)
        ser_a.close()
        ser_b.close()
        print("已退出。")


def main() -> None:
    parser = argparse.ArgumentParser(description="串口双向转发（A<->B）")
    parser.add_argument("port_a", help="串口 A，例如 COM1 或 /dev/ttyUSB0")
    parser.add_argument("port_b", help="串口 B，例如 COM11")
    parser.add_argument("--baud", type=int, default=9600, help="波特率，默认 9600")
    parser.add_argument("--bytesize", type=int, default=8, choices=[5, 6, 7, 8])
    parser.add_argument(
        "--parity",
        default="N",
        choices=["N", "E", "O", "M", "S"],
        help="校验：N 无 E 偶 O 奇，默认 N",
    )
    parser.add_argument("--stopbits", type=float, default=1.0, choices=[1.0, 1.5, 2.0])
    parser.add_argument(
        "--poll-ms",
        type=float,
        default=1.0,
        help="无数据时轮询休眠毫秒，默认 1",
    )
    parser.add_argument(
        "--no-log",
        action="store_true",
        help="关闭转发过程打印",
    )

    args = parser.parse_args()
    parity_map = {
        "N": serial.PARITY_NONE,
        "E": serial.PARITY_EVEN,
        "O": serial.PARITY_ODD,
        "M": serial.PARITY_MARK,
        "S": serial.PARITY_SPACE,
    }
    parity_const = parity_map[args.parity]
    stopbits_map = {1.0: serial.STOPBITS_ONE, 1.5: serial.STOPBITS_ONE_POINT_FIVE, 2.0: serial.STOPBITS_TWO}
    stopbits_const = stopbits_map[args.stopbits]
    bytesize_map = {5: serial.FIVEBITS, 6: serial.SIXBITS, 7: serial.SEVENBITS, 8: serial.EIGHTBITS}
    bytesize_const = bytesize_map[args.bytesize]

    try:
        run_forward(
            args.port_a,
            args.port_b,
            baudrate=args.baud,
            bytesize=bytesize_const,
            parity=parity_const,
            stopbits=stopbits_const,
            poll_sleep=max(args.poll_ms / 1000.0, 0.0005),
            enable_log=not args.no_log,
        )
    except serial.SerialException as e:
        print(f"串口错误: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Update the GameMax Sigma 520 Digital cooler screen with CPU temperature."""

from __future__ import annotations

import signal
import sys
import time
from typing import Iterable, Optional

import hid
import psutil

PRIMARY_DEVICE = (0x5131, 0x2007, "MSR/HID display")
FALLBACK_DEVICE = (0x320F, 0x5055, "RDR Fusion")
POLL_SECONDS = 2.0
running = True


def stop(_signum, _frame):
    global running
    running = False


signal.signal(signal.SIGINT, stop)
signal.signal(signal.SIGTERM, stop)


def temperature_candidates() -> Iterable[int]:
    temps = psutil.sensors_temperatures()

    for chip_name, preferred_labels in (
        ("k10temp", ("Tctl", "Tdie", "Tccd1")),
        ("coretemp", ("Package id 0",)),
        ("nct6687", ("AMD TSI Addr 98h",)),
    ):
        for label in preferred_labels:
            for entry in temps.get(chip_name, []):
                if entry.label == label and entry.current is not None:
                    yield int(round(entry.current))

    for chip_entries in temps.values():
        for entry in chip_entries:
            if entry.current is not None:
                yield int(round(entry.current))


def get_cpu_temp() -> int:
    for temp in temperature_candidates():
        return max(0, min(99, temp))
    raise RuntimeError("No temperature sensor available from psutil.sensors_temperatures()")


def open_device() -> tuple[hid.device, tuple[int, int, str]]:
    last_error: Optional[Exception] = None
    for candidate in (PRIMARY_DEVICE, FALLBACK_DEVICE):
        vid, pid, _label = candidate
        try:
            dev = hid.device()
            dev.open(vid, pid)
            dev.set_nonblocking(1)
            return dev, candidate
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    raise RuntimeError(f"Could not open cooler HID device: {last_error!r}")


def build_payload(device_id: tuple[int, int, str], temp: int) -> list[int]:
    vid, pid, _label = device_id
    if (vid, pid) == PRIMARY_DEVICE[:2]:
        return [0x00, 0x01, temp, 0, 0, 0, 0, 0]

    payload = [0] * 64
    payload[1] = 0x5A
    payload[2] = 0x4B
    payload[3] = 0x01
    payload[4] = temp
    return payload


def send_once(verbose: bool = False) -> tuple[int, tuple[int, int, str], int]:
    temp = get_cpu_temp()
    dev, device_id = open_device()
    try:
        payload = build_payload(device_id, temp)
        written = dev.write(payload)
    finally:
        dev.close()

    if verbose:
        vid, pid, label = device_id
        print(f"device={vid:04x}:{pid:04x} ({label}) temp={temp}C bytes_written={written}")
    return temp, device_id, written


def main() -> int:
    if "--once" in sys.argv:
        send_once(verbose=True)
        return 0

    backoff = POLL_SECONDS
    last_log = None
    while running:
        try:
            temp, device_id, written = send_once(verbose=False)
            backoff = POLL_SECONDS
            state = (temp, device_id[:2], written)
            if state != last_log:
                vid, pid, label = device_id
                print(
                    f"[{time.strftime('%F %T')}] {temp}C -> {vid:04x}:{pid:04x} ({label}), bytes={written}",
                    flush=True,
                )
                last_log = state
        except Exception as exc:  # noqa: BLE001
            print(f"[{time.strftime('%F %T')}] error: {exc}", flush=True)
            time.sleep(min(backoff, 10.0))
            backoff = min(backoff * 2, 10.0)
            continue

        time.sleep(POLL_SECONDS)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

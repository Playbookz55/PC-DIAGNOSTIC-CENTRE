"""Local read-only collectors."""
import ctypes
import json
import os
import platform
import subprocess
import time
from pathlib import Path

import psutil

SECTIONS = 'cpu gpu board memory drives devices drivers startup events disks smart'.split()
GIB = 1024 ** 3


def windows(stop, progress, timeout=75):
    if os.name != 'nt' or stop.is_set():
        return
    folder = ctypes.create_unicode_buffer(32768)
    if not ctypes.windll.kernel32.GetSystemDirectoryW(folder, len(folder)):
        return
    shell = Path(folder.value) / 'WindowsPowerShell/v1.0/powershell.exe'
    script = Path(__file__).with_name('windows.ps1').read_text(encoding='utf-8-sig')
    with subprocess.Popen(
        [str(shell), '-NoLogo', '-NonInteractive', '-NoProfile', '-Command', script],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW, cwd=folder.value
    ) as proc:
        deadline = time.monotonic() + timeout
        while True:
            try:
                data = proc.communicate(timeout=.35)[0]
                break
            except subprocess.TimeoutExpired:
                if stop.is_set() or time.monotonic() >= deadline:
                    # Clean up only our own query helper.
                    proc.kill()
                    data = proc.communicate()[0]
                    break
    for line in data.splitlines():
        try:
            obj = json.loads(line)
            if obj['name'] in SECTIONS:
                progress(obj['name'], obj['rows'])
        except (ValueError, TypeError, KeyError):
            continue


def attempt(fn):
    try:
        return fn()
    except (OSError, psutil.Error, RuntimeError, ValueError, AttributeError):
        return None


def volumes():
    result = []
    for part in psutil.disk_partitions():
        if 'fixed' in part.opts:
            stat = attempt(lambda: psutil.disk_usage(part.mountpoint))
            result.append(dict(path=part.mountpoint, used=stat.percent if stat else None,
                               total=stat.total if stat else None))
    return result


def processes():
    rows = []
    for proc in psutil.process_iter(['name', 'memory_info']):
        mem = proc.info['memory_info']
        if mem and proc.pid:
            rows.append((mem.rss, proc.info['name'] or 'Unknown'))
    return sorted(rows, reverse=True)[:8]


class Monitor:
    def __init__(self):
        self.last = None

    def sample(self):
        now = time.monotonic()
        disk = attempt(psutil.disk_io_counters)
        net = attempt(psutil.net_io_counters)
        mem = attempt(psutil.virtual_memory)
        cpu = attempt(psutil.cpu_percent)
        values = dict(cpu=cpu if self.last else None, ram=mem.percent if mem else None,
                      total=mem.total if mem else None, disk=None, network=None)
        if self.last:
            then, old_disk, old_net = self.last
            for key, current, old, fields in (
                ('disk', disk, old_disk, ('read_bytes', 'write_bytes')),
                ('network', net, old_net, ('bytes_sent', 'bytes_recv'))
            ):
                if current and old and now > then:
                    delta = sum(getattr(current, f) - getattr(old, f) for f in fields)
                    if delta >= 0:
                        values[key] = delta / (now - then) / 1048576
        self.last = now, disk, net
        return values


def scan(stop, progress):
    progress('os', f'Windows {platform.release()}   •   {platform.version()}   •   {platform.machine()}')
    progress('volumes', attempt(volumes))
    windows(stop, progress)

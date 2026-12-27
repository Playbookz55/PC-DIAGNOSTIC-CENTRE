"""Local read-only collectors."""
import ctypes
import json
import os
import platform
import subprocess
import time
import threading
from pathlib import Path

import psutil

SECTIONS = 'cpu gpu board memory drives devices drivers startup events disks smart temperatures'.split()
GIB = 1024 ** 3


STATIC = ('cpu', 'board', 'memory')


def decode(line):
    try:
        obj = json.loads(line)
        name, rows = obj['name'], obj['rows']
        if name not in SECTIONS:
            return None
        if not isinstance(rows, list) or len(rows) > 1500:
            return name, None
        for row in rows:
            if not isinstance(row, dict) or any(isinstance(v, (list, dict)) for v in row.values()):
                return name, None
            for key, value in row.items():
                if isinstance(value, str):
                    row[key] = value[:1024].encode('utf8', 'replace').decode()
                if key in ('ConfigManagerErrorCode', 'Id', 'HealthStatus', 'Temperature', 'Code',
                           'Capacity', 'Size') and value is not None:
                    if type(value) is not int or not 0 <= value <= 2**64:
                        row[key] = None
            if name == 'temperatures' and not 0 < (row.get('Temperature') or 0) <= 125:
                row['Temperature'] = None
            if name == 'smart' and type(row.get('PredictFailure')) is not bool:
                row['PredictFailure'] = None
        return name, rows
    except (TypeError, KeyError, ValueError, RecursionError):
        return None


def consume(proc, stop, progress, timeout):
    # Drain the pipe concurrently so waiting for a provider never blocks cancellation.
    failed = threading.Event()

    def read_output():
        try:
            for _ in range(len(SECTIONS) + 1):
                line = proc.stdout.readline(4194305)
                if not line:
                    return
                if len(line) > 4194304:
                    break
                result = decode(line)
                if result and not stop.is_set():
                    progress(*result)
        except (OSError, ValueError):
            pass
        failed.set()

    reader = threading.Thread(target=read_output)
    reader.start()
    deadline = time.monotonic() + timeout
    try:
        while proc.poll() is None:
            if stop.wait(.1) or failed.is_set() or time.monotonic() >= deadline:
                proc.kill()
                proc.wait()
                if not stop.is_set():
                    progress('failure', None)
                return
        if proc.returncode:
            progress('failure', None)
    finally:
        reader.join()


def windows(stop, progress, timeout=75, cached=False):
    if os.name != 'nt' or stop.is_set():
        return
    folder = ctypes.create_unicode_buffer(32768)
    if not ctypes.windll.kernel32.GetSystemDirectoryW(folder, len(folder)):
        return
    shell = Path(folder.value) / 'WindowsPowerShell/v1.0/powershell.exe'
    script = Path(__file__).with_name('windows.ps1').read_text(encoding='utf-8-sig')
    if cached:
        script = '$cached = $true\n' + script
    environment = os.environ.copy()
    environment['PSModulePath'] = str(shell.parent / 'Modules')
    with subprocess.Popen(
        [str(shell), '-NoLogo', '-NonInteractive', '-NoProfile', '-Command', script],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW, cwd=folder.value, env=environment
    ) as proc:
        consume(proc, stop, progress, timeout)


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


def scan(stop, progress, cached=False):
    progress('os', f'Windows {platform.release()}   •   {platform.version()}   •   {platform.machine()}')
    progress('volumes', attempt(volumes))
    if cached:
        windows(stop, progress, cached=True)
    else:
        windows(stop, progress)

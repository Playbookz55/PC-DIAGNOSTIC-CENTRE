"""Interpret only recognized Windows providers and validated numeric codes."""
from datetime import datetime

STOPS = {
    0x0A: 'Invalid memory access at elevated interrupt priority',
    0x1A: 'Windows detected a memory management error',
    0x1E: 'An unhandled exception occurred in the kernel',
    0x3B: 'A system service encountered an exception',
    0x50: 'Windows could not access required resident memory',
    0x7A: 'Windows could not load kernel data from storage',
    0x7B: 'The boot device became inaccessible',
    0x7E: 'A system thread encountered an unhandled exception',
    0x9F: 'A driver did not complete a power transition correctly',
    0xD1: 'A driver accessed invalid memory at elevated priority',
    0xEF: 'A critical system process stopped',
    0x116: 'Windows could not recover the display adapter',
    0x124: 'Windows received a fatal hardware error report',
    0x133: 'High-priority work ran too long',
    0x139: 'Windows detected corruption of a kernel data structure',
    0x154: 'The memory store encountered an unexpected exception',
}

DEVICE = {
    0: 'No error reported', 1: 'Device configuration incomplete',
    10: 'Device could not start', 12: 'Insufficient free hardware resources',
    14: 'Windows requests a restart', 18: 'Windows requests driver reinstallation',
    19: 'Configuration information is incomplete or damaged',
    21: 'Windows is removing this device', 22: 'Disabled, possibly intentional',
    24: 'Device unavailable or not working', 28: 'Driver missing',
    31: 'Required drivers could not load', 32: 'Driver service disabled',
    39: 'Driver missing or damaged', 43: 'Device reported a problem',
    45: 'Currently disconnected', 52: 'Windows could not verify the signature'
}


def device_status(code):
    if type(code) is not int:
        return 'Unavailable'
    return DEVICE.get(code, 'Check Device Manager for details')


def stop_code(row):
    code = row.get('Code')
    return code if type(code) is int and 0 < code <= 0xffffffff else None


def explain(code):
    if not code:
        return 'Stop code unavailable'
    return f'0x{code:08X} · ' + STOPS.get(code, 'See Microsoft Bug Check Code Reference')


def when(row):
    try:
        return datetime.strptime(row['Time'], '%Y-%m-%d %H:%M:%S')
    except (ValueError, TypeError, KeyError):
        return None


def incidents(records):
    """Cluster complementary provider records within a two-minute boot window."""
    groups = []
    for title, row in sorted(records, key=lambda pair: when(pair[1]) or datetime.min, reverse=True):
        event = row['Id']
        if event not in (41, 6008, 1001):
            continue
        date = when(row)
        code = stop_code(row) if event != 6008 else None
        last = groups[-1] if groups else None
        if (not last or not date or not last['date'] or
                (last['date'] - date).total_seconds() > 120 or event in last['ids']
                or (code and last['code'] and code != last['code'])):
            last = dict(date=date, code=None, ids=[], confirmed=False)
            groups.append(last)
        last['ids'].append(event)
        last['confirmed'] |= title == 'Bug check'
        last['code'] = code or last['code']
    return groups


def device_key(row):
    value = row.get('DeviceID')
    return value.casefold() if isinstance(value, str) else ''

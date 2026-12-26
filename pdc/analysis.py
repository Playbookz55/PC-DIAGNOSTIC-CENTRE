"""Evidence rules. Export only trusted phrases and numeric aggregates."""
from .collect import SECTIONS

EVENTS = {
    ('microsoft-windows-kernel-power', 41): 'Unexpected restart',
    ('eventlog', 6008): 'Unexpected shutdown',
    ('microsoft-windows-wer-systemerrorreporting', 1001): 'Bug check',
    ('microsoft-windows-kernel-pnp', 219): 'Driver load failed',
    ('display', 4101): 'Display driver recovered',
    ('microsoft-windows-driverframeworks-usermode', 10110): 'Driver host failure',
    ('microsoft-windows-driverframeworks-usermode', 10111): 'Device offline',
    **{('disk', n): 'Disk I/O event' for n in (7, 51, 153)}
}


def events(data):
    for row in data.get('events') or []:
        title = EVENTS.get((str(row.get('Provider')).lower(), row.get('Id')))
        if title:
            if row['Id'] == 41 and row.get('Code'):
                title = 'Bug check'
            yield title, row


def missing(data):
    return [k for k in SECTIONS + ['volumes'] if data.get(k) is None
            or (not data[k] and k not in ('startup', 'events'))]


def diagnose(data, history):
    issues = []
    names = [name for name, _ in events(data)]
    if any(r.get('PredictFailure') is True for r in data.get('smart') or []):
        issues.append(('Urgent', 'High', 'SMART predicts failure',
                       'A storage sensor flagged a risk. Back up important files now and contact support.'))
    if any(r.get('HealthStatus') in (1, 2) for r in data.get('disks') or []):
        issues.append(('Urgent', 'High', 'Windows reports a disk warning',
                       'Back up important files and ask the drive manufacturer for advice.'))
    if 'Disk I/O event' in names:
        issues.append(('Review', 'Medium', 'Windows reported disk access issues',
                       'A connection or drive problem is possible. Check backups and compare event times with freezes.'))
    for i, row in enumerate(data.get('volumes') or [], 1):
        used = row.get('used')
        if isinstance(used, (int, float)) and used >= 90:
            issues.append(('Review', 'High', f'Volume {i} is {used:.0f}% full',
                           'Limited space can interrupt updates. Review large files in Windows Storage settings.'))
    if 'Bug check' in names:
        issues.append(('Review', 'High', 'Windows recorded a stop error',
                       'A bug check confirms a crash. Compare its time with recent changes and share the stop code with support.'))
    if any(n.startswith('Unexpected') for n in names):
        issues.append(('Review', 'High', 'Windows recorded an unclean shutdown',
                       'Power loss, a freeze or a forced restart can leave this record. Check what happened at that time.'))
    errors = [r for r in data.get('devices') or [] if r.get('ConfigManagerErrorCode') not in (None, 0, 22)]
    driver = any(n in names for n in ['Driver load failed', 'Display driver recovered',
                                      'Driver host failure', 'Device offline'])
    if any(r.get('ConfigManagerErrorCode') == 28 for r in errors):
        issues.append(('Review', 'High', 'Windows reports a missing driver (code 28)',
                       'Check the affected device in Device Manager. Consult its manufacturer for compatible drivers.'))
    if driver or any(r.get('ConfigManagerErrorCode') != 28 for r in errors):
        reason = ('Current device errors and past driver events may be related. The device match is unconfirmed.'
                  if errors and driver else 'A device or driver reported a problem. It may be temporary.')
        issues.append(('Review', 'Low' if errors and driver else 'Medium', 'Check device status',
                       reason + ' Compare Drivers with Device Manager before making changes.'))
    for k, label, tip in [('ram', 'Memory', 'Check the largest apps in Performance.'),
                          ('cpu', 'CPU', 'Check Task Manager for ongoing CPU work.')]:
        if len(history) >= 5 and all((r.get(k) or 0) >= 90 for r in list(history)[-5:]):
            issues.append(('Review', 'Medium', label + ' use stayed at or above 90%',
                           'Five consecutive readings suggest possible slowdowns. ' + tip))
    return issues


def report(data, history):
    lines = ['PC Diagnostic Centre', 'Local summary  /  identifiers omitted', '',
             'Unavailable sources — ' + (', '.join(missing(data)) or 'none detected'),
             'System event filter — last 30 days, up to 300 candidate records',
             f'Matching event records — {len(list(events(data)))}',
             f'Startup entries — {len(data["startup"])}' if data.get('startup') is not None else 'Startup unavailable']
    for key in ('cpu', 'ram'):
        value = history[-1].get(key) if history else None
        if isinstance(value, (int, float)):
            lines.append(f'{key.upper()} usage — {value:.1f}%')
    for i, row in enumerate(data.get('volumes') or [], 1):
        used = row.get('used')
        if isinstance(used, (int, float)):
            lines.append(f'Volume {i} — {used:.1f}% used')
    lines.extend(['', 'Findings'])
    findings = diagnose(data, history)
    for level, confidence, title, tip in findings:
        lines.extend([f'{level}  /  {confidence} confidence  /  {title}', tip, ''])
    if not findings:
        lines.append('No rules triggered on available evidence. Coverage may be incomplete.')
    return '\n'.join(lines)

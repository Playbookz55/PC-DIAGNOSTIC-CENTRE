"""Evidence rules. Export only trusted phrases and numeric aggregates."""
from datetime import datetime
from html import escape

from . import VERSION
from .collect import SECTIONS
from .evidence import incidents, stop_code, explain


def rows(data, key):
    items = data.get(key)
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def percent(value):
    return type(value) in (float, int) and 0 <= value <= 100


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
    for row in rows(data, 'events'):
        if type(row.get('Id')) is not int:
            continue
        title = EVENTS.get((str(row.get('Provider')).lower(), row.get('Id')))
        if title:
            if row['Id'] == 41 and stop_code(row):
                title = 'Bug check'
            yield title, row


def missing(data):
    return [k for k in SECTIONS + ['volumes'] if not isinstance(data.get(k), list)
            or (not rows(data, k) and k not in ('startup', 'events'))
            or (k == 'temperatures' and any(not r.get('Temperature') for r in rows(data, k)))
            or (k == 'smart' and any(type(r.get('PredictFailure')) is not bool for r in rows(data, k)))
            or (k == 'volumes' and any(not percent(r.get('used')) for r in rows(data, k)))
            or (k == 'disks' and any(r.get('HealthStatus') not in (0, 1, 2) for r in rows(data, k)))]


def diagnose(data, history):
    issues = []
    names = [name for name, _ in events(data)]
    if any(r.get('PredictFailure') is True for r in rows(data, 'smart')):
        issues.append(('Urgent', 'High', 'SMART predicts failure',
                       'A storage sensor flagged a risk. Back up important files now and contact support.'))
    if any(type(r.get('HealthStatus')) is int and r.get('HealthStatus') in (1, 2) for r in rows(data, 'disks')):
        level = 'Urgent' if any(r.get('HealthStatus') == 2 for r in rows(data, 'disks')) else 'Review'
        issues.append((level, 'High', 'Windows reports a disk warning',
                       'Back up important files and ask the drive manufacturer for advice.'))
    if 'Disk I/O event' in names:
        issues.append(('Review', 'Medium', 'Windows reported disk access issues',
                       'A connection or drive problem is possible. Check backups and compare event times with freezes.'))
    for i, row in enumerate(rows(data, 'volumes'), 1):
        used = row.get('used')
        if percent(used) and used >= 90:
            issues.append(('Review', 'High', f'Volume {i} is {used:.0f}% full',
                           'Limited space can interrupt updates. Review large files in Windows Storage settings.'))
    groups = incidents(events(data))
    confirmed = [g for g in groups if g['confirmed']]
    if confirmed:
        issues.append(('Review', 'High', 'Windows recorded a stop error',
                       f"Bug check evidence in {len(confirmed)} {'group' if len(confirmed) == 1 else 'groups'}. "
                       + explain(confirmed[0]['code']) + '. Compare the time with recent changes. Cause unknown.'))
    if len(groups) > len(confirmed):
        issues.append(('Review', 'High', 'Windows recorded an unclean shutdown',
                       'Event 41 or 6008 without a matching bug check. Power loss or a freeze is possible. Check the timing in Crashes.'))
    errors = [r for r in rows(data, 'devices') if type(r.get('ConfigManagerErrorCode')) is int and r['ConfigManagerErrorCode'] > 0 and r['ConfigManagerErrorCode'] not in (22, 45)]
    driver = any(n in names for n in ['Driver load failed', 'Display driver recovered',
                                      'Driver host failure', 'Device offline'])
    if any(r.get('ConfigManagerErrorCode') == 28 for r in errors):
        issues.append(('Review', 'High', 'Windows reports a missing driver (code 28)',
                       'Check the affected device in Device Manager. Consult its manufacturer for compatible drivers.'))
    if driver or any(r.get('ConfigManagerErrorCode') != 28 for r in errors):
        reason = ('Device errors and past driver events were observed. Any causal link is unconfirmed.'
                  if errors and driver else 'A device or driver reported a problem. It may be temporary.')
        issues.append(('Review', 'Low' if errors and driver else 'Medium', 'Check device status',
                       reason + ' Compare Drivers with Device Manager before making changes.'))
    recoveries = names.count('Display driver recovered')
    if recoveries >= 2:
        issues.append(('Review', 'Medium', 'Repeated display recoveries',
                       f'Event 4101 appeared {recoveries} times. Compare these times with screen flicker. A crash link is unconfirmed.'))
    return issues + pressure(history)


def pressure(history):
    issues = []
    for k, label, tip in [('ram', 'Memory', 'Check the largest apps in Performance.'),
                          ('cpu', 'CPU', 'Check Task Manager for ongoing CPU work.')]:
        if len(history) >= 5 and all(percent(r.get(k)) and r[k] >= 90 for r in list(history)[-5:]):
            issues.append(('Review', 'Medium', label + ' use stayed at or above 90%',
                           'Five consecutive readings suggest possible slowdowns. ' + tip))
    return issues


def report(data, history):
    date = data.get('scanned')
    stamp = date.strftime('%Y-%m-%d %H:%M:%S') if type(date) is datetime else 'Unavailable'
    lines = [f'PC Diagnostic Centre {VERSION}', 'Scan time (local) — ' + stamp,
             'Scan result — ' + (data.get('state') if data.get('state') in ('Cancelled','Partial','Scanned','Failed') else 'Unavailable'), 'Local summary  /  identifiers omitted', '',
             'Unavailable sources — ' + (', '.join(missing(data)) or 'none detected'),
             'System event filter — last 30 days, up to 300 candidate records',
             f'Matching event records — {len(list(events(data)))}',
             f'Startup entries — {len(data["startup"])}' if isinstance(data.get('startup'), list) else 'Startup unavailable']
    for key in ('cpu', 'ram'):
        value = history[-1].get(key) if history else None
        if percent(value):
            lines.append(f'{key.upper()} usage — {value:.1f}%')
    for i, row in enumerate(rows(data, 'volumes'), 1):
        used = row.get('used')
        if percent(used):
            lines.append(f'Volume {i} — {used:.1f}% used')
    lines.extend(['', 'Evidence windows are limited. Grouped records may describe the same incident.',
                  'CPU and GPU temperature sensors unavailable. Disk temperature coverage may vary.',
                  '', 'Findings and guidance'])
    findings = diagnose(data, history)
    for level, confidence, title, tip in findings:
        lines.extend([f'{level}  /  {confidence} confidence  /  {title}', tip, ''])
    if not findings:
        lines.append('No rules triggered on available evidence. Coverage may be incomplete.')
    return '\n'.join(lines)

def html_report(text):
    return ('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src &apos;none&apos;; style-src &apos;unsafe-inline&apos;">'
            '<title>PC Diagnostic Centre</title><style>body{font:16px/1.6 system-ui;'
            'max-width:48rem;margin:4% auto;padding:1rem;color:#14334a}h1{color:#087e73}'
            'pre{font:inherit;white-space:pre-wrap;overflow-wrap:anywhere}</style>'
            '<body><h1>Diagnostic summary</h1><pre>' + escape(text) + '</pre></body></html>')

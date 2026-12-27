import io
import json
import threading
import unittest
from datetime import datetime
from unittest.mock import Mock

from pdc.analysis import diagnose, events, html_report, missing, report
from pdc.collect import consume, decode
from pdc.evidence import device_key, device_status, explain, incidents


def entry(event, second, code=None):
    provider = {41: 'Microsoft-Windows-Kernel-Power', 6008: 'EventLog',
                1001: 'Microsoft-Windows-WER-SystemErrorReporting'}[event]
    return dict(Id=event, Provider=provider, Code=code,
                Time=f'2020-01-01 01:{second // 60:02}:{second % 60:02}')


def group(*records):
    return incidents(events(dict(events=list(records))))


class IncidentTests(unittest.TestCase):
    def test_same_reboot(self):
        raw = [entry(41, 5, 159), entry(6008, 15), entry(1001, 40, 159)]
        summary, = group(*raw)
        self.assertTrue(summary['confirmed'])
        self.assertIn('0x0000009F', explain(summary['code']))
        self.assertIn('power transition', explain(summary['code']))
        self.assertEqual(len(diagnose(dict(events=raw), [])), 1)

    def test_time_limit_duplicate_and_disagreement(self):
        for other in [entry(6008, 121), entry(41, 1, 159), entry(1001, 2, 10)]:
            self.assertEqual(len(group(entry(41, 0, 159), other)), 2)

    def test_malformed_time_and_code(self):
        bad = entry(41, 0, '0')
        bad['Time'] = None
        groups = group(entry(6008, 1), bad)
        self.assertEqual(len(groups), 2)
        self.assertFalse(any(g['confirmed'] for g in groups))
        self.assertFalse(list(events({'events': [None, {}, {'Id': []}]})))

    def test_device_evidence(self):
        self.assertEqual(device_key({'DeviceID': 'Fixture'}), device_key({'DeviceID': 'FIXTURE'}))
        self.assertIn('Disabled', device_status(22))
        self.assertFalse(diagnose({'devices': [{'ConfigManagerErrorCode': 22}]}, []))
        self.assertIn('missing', device_status(28))
        self.assertIn('signature', device_status(52))
        self.assertIn('Unavailable', device_status(None))

    def test_sensors(self):
        for value in [None, 0, 255, -1, '45', True]:
            name, items = decode(json.dumps(dict(name='temperatures', rows=[dict(Temperature=value)])))
            self.assertIn(name, missing({name: items}))
        self.assertNotIn('temperatures', missing({'temperatures': [dict(Temperature=42)]}))
        data = dict(smart=[dict(PredictFailure=True)], disks=[dict(HealthStatus=0)])
        self.assertEqual(diagnose(data, [])[0][0], 'Urgent')
        self.assertFalse(diagnose({'smart': None, 'disks': [{'HealthStatus': 5}]}, []))

    def test_privacy_and_html(self):
        private = ['SyntheticUser', 'FAKE-SERIAL-TEST', 'device.example.invalid',
                   'user' + '@example.invalid', '<script>alert(1)</script>',
                   r'Fixture\Profiles\SyntheticUser\Example.exe',
                   '.'.join(map(str, [192, 0, 2, 22])), 'AA-BB-CC-DD-EE-FF']
        data = {k: [dict(Name=v, DeviceID=v, Model=v, Provider=v, path=v, Id=41)
                    for v in private] for k in ('devices', 'events', 'volumes', 'drives', 'startup')}
        data['scanned'] = datetime(2020, 1, 2, 3, 4)
        plain = report(data, [])
        self.assertIn('2020-01-02 03:04', plain)
        for value in private:
            self.assertNotIn(value, plain)
            self.assertNotIn(value, html_report(plain))
        markup = html_report(private[4])
        self.assertIn('&lt;script&gt;', markup)
        self.assertNotIn('<script', markup)
        self.assertNotIn('https://', markup)


class QueryTests(unittest.TestCase):
    def test_provider_boundary(self):
        for line in [b'{', b'null', b'[]', b'{"name":"unknown","rows":[]}']:
            self.assertIsNone(decode(line))
        for rows in [False, ['wrong'], [{'Name': {}}], [{}] * 1501]:
            self.assertEqual(decode(json.dumps(dict(name='devices', rows=rows))), ('devices', None))

    def test_timeout_and_cancellation(self):
        for cancelled in (False, True):
            proc = Mock(stdout=io.BytesIO(b''))
            proc.poll.return_value = None
            stop = threading.Event()
            if cancelled:
                stop.set()
            send = Mock()
            consume(proc, stop, send, 0)
            proc.kill.assert_called_once()
            proc.wait.assert_called_once()
            if cancelled:
                send.assert_not_called()
            else:
                send.assert_called_once_with('failure', None)

    def test_partial_capture(self):
        proc = Mock(stdout=io.BytesIO(b'bad\n{"name":"events","rows":[]}\n'), returncode=0)
        proc.poll.return_value = 0
        send = Mock()
        consume(proc, threading.Event(), send, 1)
        send.assert_called_once_with('events', [])
        proc.kill.assert_not_called()

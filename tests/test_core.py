import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from pdc.analysis import diagnose, events, report
from pdc.collect import Monitor, scan


class Rules(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(diagnose({}, []), [])
        self.assertIn('Unavailable', report({}, []))

    def test_provider(self):
        self.assertFalse(list(events({'events': [dict(Id=41, Provider='Other')]})))

    def test_restart(self):
        row = dict(Id=41, Provider='Microsoft-Windows-Kernel-Power', Code=0)
        data = dict(events=[row])
        self.assertIn('unclean', report(data, []))
        self.assertNotIn('stop error', report(data, []))
        row['Code'] = 42
        self.assertIn('stop error', report(data, []))

    def test_sensitive(self):
        marker = 'PRIVATE_FIXTURE'
        data = {key: [dict(Name=marker, path=marker, Serial=marker, used=92)]
                for key in ['devices', 'startup', 'volumes', 'events']}
        self.assertNotIn(marker, report(data, []))
        self.assertIn('92%', report(data, []))

    def test_pressure(self):
        self.assertFalse(diagnose({}, [dict(cpu=99)] * 4))
        self.assertEqual(len(diagnose({}, [dict(cpu=90, ram=93)] * 5)), 2)

    def test_disk(self):
        self.assertEqual(diagnose(dict(smart=[dict(PredictFailure=True)]), [])[0][0], 'Urgent')

    def test_correlation(self):
        data = dict(devices=[dict(ConfigManagerErrorCode=28)], events=[dict(Id=4101, Provider='Display')])
        self.assertIn('unconfirmed', report(data, []))


class Collectors(unittest.TestCase):
    @patch('pdc.collect.windows')
    @patch('pdc.collect.psutil.disk_partitions')
    @patch('pdc.collect.psutil.disk_usage', side_effect=PermissionError)
    def test_scan(self, usage, parts, windows):
        parts.return_value = [SimpleNamespace(opts='rw,fixed', mountpoint='fixture')]
        windows.side_effect = lambda stop, emit: emit('cpu', [])
        data = {}
        with patch('pdc.collect.platform') as system:
            system.release.return_value = system.version.return_value = system.machine.return_value = 'fixture'
            scan(threading.Event(), data.__setitem__)
        self.assertIsNone(data['volumes'][0]['used'])
        self.assertEqual(data['cpu'], [])

    @patch('pdc.collect.time')
    @patch('pdc.collect.psutil')
    def test_rates(self, api, clock):
        clock.monotonic.side_effect = [1, 3]
        api.disk_io_counters.side_effect = [SimpleNamespace(read_bytes=n, write_bytes=0)
                                            for n in (0, 2097152)]
        api.net_io_counters.return_value = None
        monitor = Monitor()
        self.assertIsNone(monitor.sample()['disk'])
        self.assertEqual(monitor.sample()['disk'], 1)

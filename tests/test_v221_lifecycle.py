import contextlib
import json
from pathlib import Path
import tempfile
import unittest
from lib.v221_lifecycle import Lifecycle, LifecycleError, Role


class LifecycleTests(unittest.TestCase):
    def test_reverse_stop_and_recovery(self):
        events = []
        @contextlib.contextmanager
        def adapter(name, generation):
            events.append(('start', name, generation))
            try:
                yield lambda: not (name == 'client' and generation == 'bad')
            finally:
                events.append(('stop', name, generation))
        with tempfile.TemporaryDirectory() as d:
            roles = [Role('server', (), lambda g: adapter('server', g)),
                     Role('client', ('server',), lambda g: adapter('client', g))]
            with Lifecycle(d, roles, lambda: 'state').session() as ctl:
                ctl.activate('one')
                ctl.activate('two')
                with self.assertRaises(LifecycleError):
                    ctl.activate('bad')
                self.assertEqual(ctl.current, 'two')
                self.assertTrue(ctl.health())
                self.assertEqual(json.loads((Path(d)/'lifecycle.json').read_text())['state'], 'ROLLED_BACK')
            self.assertEqual(events, [(op,n,g) for g in ('one','two','bad','two')
                for op,n in (('start','server'),('start','client'),('stop','client'),('stop','server'))])
            self.assertEqual(json.loads((Path(d)/'lifecycle.json').read_text())['state'], 'STOPPED')
            with self.assertRaises(LifecycleError):
                with Lifecycle(d, roles, lambda: 'state').session():
                    pass

    def test_invalid_graph(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(LifecycleError):
                Lifecycle(d, [Role('client', ('server',), None)], lambda: None)

    def test_failed_cleanup_is_hold(self):
        @contextlib.contextmanager
        def adapter(g):
            yield lambda: True
            raise OSError('stop failed')
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(LifecycleError):
                with Lifecycle(d, [Role('service', (), adapter)], lambda: None).session() as ctl:
                    ctl.activate('one')
                    ctl.activate('two')
            self.assertEqual(json.loads((Path(d)/'lifecycle.json').read_text())['state'], 'HOLD_STOP_FAILED')

    def test_changed_state_not_overwritten(self):
        state = []
        @contextlib.contextmanager
        def adapter(g):
            state.append('mutation')
            yield lambda: False
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(LifecycleError):
                with Lifecycle(d, [Role('service', (), adapter)], lambda: tuple(state)).session() as ctl:
                    ctl.activate('one')
            self.assertEqual(state, ['mutation'])
            self.assertEqual(json.loads((Path(d)/'lifecycle.json').read_text())['state'], 'HOLD_STATE_CHANGED')

if __name__ == '__main__':
    unittest.main()

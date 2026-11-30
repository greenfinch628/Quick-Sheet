"""Exercise real process races on each platform's native file lock."""
import json
import multiprocessing
from pathlib import Path
import tempfile
import unittest
from session_storage import update_state


def stale_writer(path, index):
    for attempt in range(3):
        update_state(path, {'path':f'book-{index}.qsheet', 'dirty':False,
                           'default_decimal_places':2, 'recent':[f'book-{index}.qsheet']})


class SessionStorageTests(unittest.TestCase):
    def test_concurrent_processes_preserve_preferences_and_valid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'session.json'
            update_state(path, {'path':'first.qsheet', 'default_decimal_places':7}, preference_changed=True)
            context = multiprocessing.get_context('spawn')
            processes = [context.Process(target=stale_writer, args=(path, i)) for i in range(4)]
            for process in processes: process.start()
            for process in processes:
                process.join(timeout=20)
                if process.is_alive():
                    process.terminate()
                    process.join()
                    self.fail('Concurrent session writer timed out')
                self.assertEqual(process.exitcode, 0)
            state = json.loads(path.read_text())
            self.assertEqual(state['default_decimal_places'], 7)
            self.assertEqual(len(state['recent']), 4)
            self.assertEqual(list(Path(folder).glob('*.tmp')), [])

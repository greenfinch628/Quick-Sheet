"""Real concurrent writers/claims on the platform's native file lock."""
import json
import multiprocessing
from pathlib import Path
import tempfile
import unittest
from session_storage import Store


def writer(path, index):
    store = Store(path)
    for attempt in range(3):
        store.change_preferences({f'preference-{index}':attempt})
        store.snapshot(f'window-{index}',{'dirty':True,'sheet':{'cells':{'A1':str(index)}}},closed=True)


def claimant(path, queue, release):
    store=Store(path)
    queue.put(bool(store.claim('window-0')))
    # Keep the owner alive until all claimants have made their attempt.
    if not release.wait(20):
        raise TimeoutError('Claimants did not finish')


class SessionStorageTests(unittest.TestCase):
    def test_concurrent_processes_preserve_preferences_and_valid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'session.json'
            store=Store(path)
            store.change_preferences({'default_decimal_places':7})
            context=multiprocessing.get_context('spawn')
            processes=[context.Process(target=writer,args=(path,i)) for i in range(4)]
            for process in processes: process.start()
            for process in processes:
                process.join(20)
                if process.is_alive(): process.terminate(); process.join(); self.fail('Writer timed out')
                self.assertEqual(process.exitcode,0)
            self.assertEqual(store.prefs()['default_decimal_places'],7)
            self.assertTrue(all(store.prefs()[f'preference-{i}']==2 for i in range(4)))
            self.assertEqual(len(store.available()),4)
            queue=context.Queue()
            release = context.Event()
            processes=[context.Process(target=claimant,args=(path,queue,release)) for i in range(3)]
            for process in processes: process.start()
            try:
                claims = sum(queue.get(timeout=20) for process in processes)
            finally:
                release.set()
                for process in processes:
                    process.join(10)
                    if process.is_alive():
                        process.terminate()
                        process.join()
            self.assertEqual(claims,1)
            for process in processes: self.assertEqual(process.exitcode,0)
            self.assertEqual(len(store.available()),4)  # Crashed/dead owners are recoverable.
            self.assertEqual(list(Path(folder).rglob('*.tmp')),[])

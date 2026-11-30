"""Cross-platform serialized, atomic recovery and preference storage."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import tempfile


@contextmanager
def state_lock(path):
    # A stable sidecar survives replacement of the JSON file itself.
    with path.with_suffix('.lock').open('a+b') as lock:
        if os.name == 'nt':
            import msvcrt
            if lock.seek(0, os.SEEK_END) == 0:
                lock.write(b'\0')
                lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == 'nt':
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def update_state(path, state, preference_changed=False, discard=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with state_lock(path):
        try:
            previous = json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(previous, dict): previous = {}
        except (OSError, ValueError):
            previous = {}
        if not preference_changed and 'default_decimal_places' in previous:
            state['default_decimal_places'] = previous['default_decimal_places']
        state['recent'] = list(dict.fromkeys(state.get('recent', []) + previous.get('recent', [])))[:10]
        last_file = state.get('path') or previous.get('last_file') or previous.get('path')
        if discard or (not state.get('path') and not state.get('dirty')):
            # Empty windows must not replace another window's recovery document.
            if discard and previous.get('window_id') == state.get('window_id'):
                previous = {'path': last_file, 'dirty': False}
            if previous:
                preferences = {key: state[key] for key in
                               ('default_decimal_places', 'geometry', 'maximized', 'recent') if key in state}
                state = dict(previous, **preferences)
            elif discard:
                state = {key: state[key] for key in ('default_decimal_places', 'geometry', 'maximized', 'recent') if key in state}
        state['last_file'] = last_file
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                             prefix=path.name+'.', suffix='.tmp', delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(state, stream, ensure_ascii=False)
            temporary.replace(path)
        finally:
            if temporary is not None: temporary.unlink(missing_ok=True)

"""Atomic, serialized session writes that preserve preferences from other windows."""
import json
import os
from pathlib import Path
import tempfile


def update_state(path, state, preference_changed=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix('.lock').open('a') as lock:
        if os.name == 'posix':
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            previous = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            previous = {}
        if not preference_changed and 'default_decimal_places' in previous:
            state['default_decimal_places'] = previous['default_decimal_places']
        state['recent'] = list(dict.fromkeys(state.get('recent', []) + previous.get('recent', [])))[:10]
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                             prefix=path.name+'.', suffix='.tmp', delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(state, stream, ensure_ascii=False)
            temporary.replace(path)
        finally:
            if temporary is not None: temporary.unlink(missing_ok=True)

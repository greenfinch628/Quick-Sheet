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


# Version 1.5 separates preferences from independently owned window snapshots.
def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix=path.name+'.', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None: temporary.unlink(missing_ok=True)


def read_json(path, default=None):
    try:
        value = json.loads(Path(path).read_text(encoding='utf-8'))
        if not isinstance(value, dict): raise ValueError('Invalid settings/recovery record: '+str(path))
        return value
    except FileNotFoundError:
        return {} if default is None else default


class Store:
    def __init__(self, legacy):
        self.root = Path(legacy).parent
        self.preferences = self.root / 'preferences.json'
        self.recovery = self.root / 'recovery'
        self.recovery.mkdir(parents=True, exist_ok=True)
        with state_lock(self.preferences):
            if not self.preferences.exists():
                old = read_json(legacy)
                prefs = {k:v for k,v in old.items() if k not in
                         ('workbook','sheet','worksheet_views','undo','redo','active','anchor',
                          'top','left','keyboard_end','path','last_file','dirty','window_id','search',
                          'geometry','maximized')}
                sheet = old.get('sheet', {})
                for key in ('ui_font','ui_size','cell_font','cell_size'):
                    if key in sheet: prefs.setdefault(key, sheet[key])
                if old.get('workbook') or old.get('sheet'):
                    old['owner'] = None
                    atomic_json(self.recovery / 'legacy.json', old)
                atomic_json(self.preferences, prefs)

    def prefs(self):
        return read_json(self.preferences)

    def change_preferences(self, changes):
        with state_lock(self.preferences):
            prefs = self.prefs()
            prefs.update(changes)
            atomic_json(self.preferences, prefs)
        return prefs

    def recent(self, path=None, clear=False):
        with state_lock(self.preferences):
            prefs = self.prefs()
            history = [] if clear else prefs.get('recent', [])
            if not isinstance(history, list): history = []
            if path: history = [str(Path(path).resolve())] + history
            unique = {}
            for entry in history:
                if isinstance(entry, str) and entry:
                    resolved = os.path.abspath(entry)
                    unique.setdefault(os.path.normcase(resolved), resolved)
            history = list(unique.values())[:30]
            if history != prefs.get('recent', []):
                prefs['recent'] = history
                atomic_json(self.preferences, prefs)
        return history

    @staticmethod
    def alive(pid):
        expected = pid.get('token') if isinstance(pid,dict) else None
        pid = pid.get('pid') if isinstance(pid,dict) else pid
        actual = Store.process_token(pid) if expected is not None else None
        if expected is not None and actual is not None and expected != actual: return False
        if not pid: return False
        if os.name == 'nt':
            import ctypes
            from ctypes import wintypes
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            kernel.OpenProcess.restype = wintypes.HANDLE
            kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            handle = kernel.OpenProcess(0x1000, False, pid)
            if not handle: return ctypes.get_last_error() != 87
            try:
                code = wintypes.DWORD()
                return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
            finally: kernel.CloseHandle(handle)
        try: os.kill(pid, 0); return True
        except ProcessLookupError: return False
        except PermissionError: return True

    @staticmethod
    def process_token(pid):
        # A reused PID after reboot must not hide another window's recovery.
        if os.name != 'nt':
            try:
                boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
                start = Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()[19]
                return boot + ':' + start
            except OSError: return None
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)]*4
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x1000,False,pid)
        if not handle: return None
        try:
            times = [wintypes.FILETIME() for _ in range(4)]
            if kernel.GetProcessTimes(handle,*(ctypes.byref(t) for t in times)):
                return str((times[0].dwHighDateTime << 32) | times[0].dwLowDateTime)
        finally: kernel.CloseHandle(handle)
        return None

    @staticmethod
    def owner():
        return {'pid':os.getpid(),'token':Store.process_token(os.getpid())}

    def available(self):
        with state_lock(self.recovery / 'index.json'):
            return [p.stem for p in sorted(self.recovery.glob('*.json'))
                    if not self.alive(read_json(p).get('owner'))]

    def claim(self, identity):
        if not identity or not all(c.isalnum() or c == '-' for c in identity):
            raise ValueError('Invalid recovery identity')
        with state_lock(self.recovery / 'index.json'):
            path = self.recovery / (identity+'.json')
            state = read_json(path)
            if not state or self.alive(state.get('owner')): return None
            state['owner'] = self.owner()
            atomic_json(path, state)
            return state

    def snapshot(self, identity, state, closed=False):
        with state_lock(self.recovery / 'index.json'):
            path = self.recovery / (identity+'.json')
            previous = read_json(path)
            if previous.get('owner') not in (None, os.getpid(), self.owner()) and self.alive(previous['owner']):
                raise RuntimeError('Recovery record belongs to another running process')
            atomic_json(path, dict(state, owner=None if closed else self.owner()))

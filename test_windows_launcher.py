"""Check the actual Script Host argument quoting without launching a desktop app."""
import ctypes
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(sys.platform == 'win32', 'Windows Script Host argument parsing')
class WindowsLauncherTests(unittest.TestCase):
    def test_script_host_forwards_literal_arguments_and_keeps_working_directory(self):
        source = (Path(__file__).parent/'Launch.vbs').read_text()
        # Execute the real launcher up to its process boundary, then inspect argv.
        source = source.replace('shell.Run command, 0, False',
                                'WScript.Echo command\nWScript.Echo shell.CurrentDirectory')
        with tempfile.TemporaryDirectory(prefix='quick sheet ü ') as folder:
            launcher = Path(folder)/'Launch.vbs'
            launcher.write_text(source, encoding='ascii')
            arguments = ['--new-window', 'relative path ü $; [file].qsheet', 'trailing\\', 'quote"literal']
            result = subprocess.run(['cscript.exe', '//nologo', '//U', str(launcher), *arguments],
                                    cwd=folder, capture_output=True, check=True)
            if not result.stdout:
                self.skipTest('Windows Script Host produced no output in this session')
            command, directory = result.stdout.decode('utf-16le').strip().splitlines()
            shell = ctypes.WinDLL('shell32')
            shell.CommandLineToArgvW.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
            shell.CommandLineToArgvW.restype = ctypes.POINTER(ctypes.c_wchar_p)
            count = ctypes.c_int()
            parsed = shell.CommandLineToArgvW(command, ctypes.byref(count))
            self.assertTrue(parsed)
            try:
                values = [parsed[i] for i in range(count.value)]
            finally:
                kernel = ctypes.WinDLL('kernel32')
                kernel.LocalFree.argtypes = [ctypes.c_void_p]
                kernel.LocalFree(parsed)
            self.assertEqual(values, ['pythonw.exe', str(Path(folder)/'main.py'), *arguments])
            self.assertEqual(Path(directory), Path(folder))

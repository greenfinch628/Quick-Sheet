"""Startup, native drop callbacks, and multi-window preference regressions."""
import json
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch
from main import App
from fileio import write_workbook
from sheet import Sheet


class FileOpeningTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.state = self.root/'session.json'
        self.apps = []

    def tearDown(self):
        for app in self.apps:
            try: app.destroy()
            except Exception: pass
        self.tmp.cleanup()

    def app(self, filename=None, new_window=False):
        import tkinter as tk
        tk._default_root = None  # Each production window runs in its own process.
        app = App(state_path=self.state, filename=filename, new_window=new_window)
        self.apps.append(app)
        app.update()
        return app

    def workbook(self, name, value):
        path = self.root/name
        sheet = Sheet()
        sheet.set(0, 0, value)
        write_workbook(dict(format='quick-sheet-workbook', version=1,
                            active=0, worksheets=[dict(name='First', sheet=sheet.dump()),
                            dict(name='Second', sheet=Sheet().dump())]), path)
        return path

    def test_startup_precedence_relative_spaces_and_missing(self):
        old = self.workbook('old.qsheet', 'old')
        new = self.workbook('spaced ü {braces} $; file.qsheet', 'new')
        app = self.app(str(old))
        app.set_default_decimal_places(4)
        app.persist_session()
        restored = self.app()
        self.assertEqual(restored.path, str(old))
        self.assertEqual(restored.sheet.raw(0, 0), 'old')
        import os
        relative = os.path.relpath(new)
        explicit = self.app(relative)
        self.assertEqual(explicit.path, str(new))
        self.assertEqual(explicit.sheet.raw(0, 0), 'new')
        self.assertEqual(len(explicit.worksheets), 2)
        self.assertEqual(explicit.default_decimal_places, 4)
        with patch('dialogs.messagebox.showerror') as error:
            bad = self.app(str(self.root/'missing.qsheet'))
            error.assert_called_once()
        self.assertIsNone(bad.path)
        self.assertEqual(bad.sheet.cells, {})
        old.unlink()
        new.unlink()  # The explicit open is now the last successful file.
        blank = self.app()
        self.assertIsNone(blank.path)
        self.assertEqual(blank.sheet.cells, {})

    def test_drop_multiple_uses_tcl_list_and_preserves_original(self):
        app = self.app()
        app.sheet.set(0, 0, 'unsaved')
        app.dirty = True
        first = self.workbook('a {brace} ü.qsheet', 'first')
        second = self.workbook('b $; [text].qsheet', 'second')
        # Tcl's native list serialization matches tkdnd's DND_Files payload.
        payload = app.tk.call('list', str(first), str(second))
        before = app.workbook_data()
        with patch.object(app, 'spawn_file') as spawn:
            self.assertEqual(app.drop_files(payload), 'copy')
            self.assertEqual([c.args[0] for c in spawn.call_args_list], [str(first), str(second)])
        self.assertEqual(before, app.workbook_data())
        self.assertTrue(app.dirty)
        with patch.object(app.dialogs, 'showerror') as error, patch.object(app, 'spawn_file') as spawn:
            self.assertEqual(app.drop_files(app.tk.call('list', str(self.root/'bad.csv'))), 'refuse_drop')
            spawn.assert_not_called()
            error.assert_called_once()
        import sys
        if sys.platform == 'win32':
            self.assertTrue(app.tk.call('info', 'commands', 'tkdnd::drop_target'))
        if app.tk.call('info', 'commands', 'tkdnd::drop_target'):
            binding = app.tk.call('bind', '.', '<<Drop:DND_Files>>')
            with patch.object(app, 'spawn_file') as spawn:
                # Invoke the registered Tcl command with a real Tcl list argument.
                app.tk.call(binding.split()[0], app.tk.call('list', str(first)))
                spawn.assert_called_once_with(str(first))

    def test_stale_window_cannot_overwrite_new_decimal_preference(self):
        first = self.app()
        second = self.app()
        first.set_default_decimal_places(7)
        second.close()
        self.assertEqual(json.loads(self.state.read_text())['default_decimal_places'], 7)
        first.close()
        self.assertEqual(json.loads(self.state.read_text())['default_decimal_places'], 7)

    def test_new_window_does_not_restore_or_erase_last_file(self):
        path = self.workbook('last used.qsheet', 'last')
        first = self.app(str(path))
        self.assertEqual(json.loads(self.state.read_text())['last_file'], str(path))
        empty = self.app(new_window=True)
        self.assertIsNone(empty.path)
        self.assertEqual(empty.sheet.cells, {})
        empty.set_default_decimal_places(6)
        empty.close()
        restored = self.app()
        self.assertEqual(restored.path, str(path))
        self.assertEqual(restored.sheet.raw(0, 0), 'last')
        self.assertEqual(restored.default_decimal_places, 6)
        both = self.app(str(path), new_window=True)
        self.assertEqual(both.path, str(path))

    def test_independent_close_prompts_and_saving(self):
        original = self.app(new_window=True)
        original.sheet.set(0, 0, 'original unsaved')
        original.dirty = True
        other = self.app(new_window=True)
        other.sheet.set(0, 0, 'other unsaved')
        other.dirty = True
        with patch.object(other.dialogs, 'askyesnocancel', return_value=None):
            other.close()
        self.assertTrue(other.winfo_exists())
        with patch.object(other.dialogs, 'askyesnocancel', return_value=True), patch.object(other, 'save', return_value=False):
            other.close()
        self.assertTrue(other.winfo_exists())
        destination = self.root/'saved independently.qsheet'
        with patch.object(other.dialogs, 'askyesnocancel', return_value=True), patch.object(other.dialogs, 'asksaveasfilename', return_value=str(destination)):
            other.close()
        from fileio import read_workbook
        self.assertEqual(read_workbook(destination)['worksheets'][0]['sheet']['cells']['A1'], 'other unsaved')
        self.assertEqual(original.sheet.raw(0, 0), 'original unsaved')
        self.assertTrue(original.dirty)
        self.assertTrue(original.winfo_exists())

    def test_discard_clears_own_recovery_but_preserves_last_file(self):
        path = self.workbook('keep.qsheet', 'saved')
        app = self.app(str(path))
        app.sheet.set(0, 0, 'discard this')
        app.dirty = True
        app.persist_session()
        with patch.object(app.dialogs, 'askyesnocancel', return_value=False):
            app.close()
        restored = self.app()
        self.assertEqual(restored.path, str(path))
        self.assertEqual(restored.sheet.raw(0, 0), 'saved')

    def test_spawn_preserves_literal_arguments(self):
        app = self.app(new_window=True)
        path = self.root/'literal $; [braces] ü.qsheet'
        with patch('main.subprocess.Popen') as popen:
            app.spawn_file(path)
        command = popen.call_args.args[0]
        self.assertEqual(command[-1], str(path))
        self.assertNotIn('shell', popen.call_args.kwargs)

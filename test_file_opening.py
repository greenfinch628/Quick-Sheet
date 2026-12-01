"""Startup, native drop callbacks, and multi-window preference regressions."""
import json
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch
from main import App
from fileio import read_workbook, write_workbook
from sheet import Sheet


class FileOpeningTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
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
        from session_storage import Store
        store = Store(self.state)
        prefs = store.change_preferences({'recent': [str(old)], 'recent_limit': 7,
                                          'default_worksheets': 4, 'default_decimal_places': 4})
        app.sheet.set(0, 0, 'saved again')
        self.assertTrue(app.save())
        app.close()
        blank = self.app()
        self.assertIsNone(blank.path)
        self.assertFalse(blank.dirty)
        self.assertEqual(blank.title(), 'Untitled — Quick-Sheet')
        self.assertEqual(blank.sheet.cells, {})
        self.assertEqual(len(blank.worksheets), 1)
        self.assertEqual(blank.sheet.default_decimal_places, 4)
        self.assertEqual(blank.store.prefs(), prefs)
        labels = [blank.file_menu.entrycget(i, 'label')
                  for i in range(blank.file_menu.index('end')+1)
                  if blank.file_menu.type(i) == 'command']
        self.assertEqual(labels, ['New', 'Open…', 'Save', 'Save As…', 'Exit'])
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

    def test_recent_submenu_orders_limits_clears_and_reopens(self):
        old = self.workbook('older.qsheet', 'old')
        new = self.workbook('newer.qsheet', 'new')
        self.app(str(old)).close()
        self.app(str(new)).close()
        blank = self.app()
        self.assertIsNone(blank.path)
        self.assertEqual(blank.recent_limit, 10)
        self.assertEqual(blank.file_menu.type('Recent Files'), 'cascade')
        menu = blank.recent_menu
        self.assertEqual([menu.entrycget(i, 'label') for i in (0, 1)], [new.name, old.name])
        menu.invoke(1)
        self.assertEqual(blank.path, str(old))
        self.assertEqual(menu.entrycget(0, 'label'), old.name)

        blank.store.change_preferences({'recent_limit': 1, 'custom': 'keep'})
        limited = self.app()
        menu = limited.recent_menu
        self.assertEqual(menu.index('end'), 2)
        self.assertEqual(menu.entrycget(0, 'label'), old.name)
        self.assertEqual(menu.type(1), 'separator')
        menu.invoke('Clear Recents')
        self.assertEqual(menu.entrycget(0, 'label'), 'No recent files')
        restarted = self.app()
        self.assertEqual(restarted.store.recent(), [])
        self.assertEqual(restarted.store.prefs()['custom'], 'keep')
        self.assertEqual(restarted.recent_limit, 1)
        self.assertTrue(old.is_file())
        self.assertTrue(new.is_file())
        restarted.open_path(new)
        self.assertEqual(restarted.recent_menu.entrycget(0, 'label'), new.name)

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
        self.assertEqual(first.store.prefs()['default_decimal_places'], 7)
        first.close()
        self.assertEqual(first.store.prefs()['default_decimal_places'], 7)

    def test_new_window_starts_blank(self):
        path = self.workbook('last used.qsheet', 'last')
        self.app(str(path)).close()
        empty = self.app(new_window=True)
        self.assertIsNone(empty.path)
        self.assertEqual(empty.sheet.cells, {})
        self.assertEqual(len(empty.worksheets), 1)
        self.assertEqual(self.app(str(path), new_window=True).path, str(path))

    def test_close_checks_only_its_window_and_discard_keeps_disk(self):
        original = self.app(new_window=True)
        original.sheet.set(0, 0, 'original unsaved')
        original.changed()
        path = self.workbook('keep.qsheet', 'saved')
        other = self.app(str(path))
        other.sheet.set(0, 0, 'discard this')
        other.changed()
        with patch.object(original.dialogs, 'unsaved_changes') as unrelated, patch.object(
                other.dialogs, 'unsaved_changes', return_value='discard'):
            other.file_menu.invoke('Exit')
        unrelated.assert_not_called()
        self.assertTrue(original.winfo_exists())
        self.assertTrue(original.dirty)
        self.assertEqual(read_workbook(path)['worksheets'][0]['sheet']['cells']['A1'], 'saved')
        self.assertEqual(original.store.available(), [])

    def test_untitled_close_keeps_edits_on_cancel_or_write_failure(self):
        app = self.app(new_window=True)
        app.edit('keep this')
        target = str(self.root / 'save.qsheet')
        with patch.object(app.dialogs, 'unsaved_changes', return_value='cancel'):
            app.close()
        self.assertTrue(app.winfo_exists())
        with patch.object(app.dialogs, 'unsaved_changes', return_value='save'), patch.object(
                app.dialogs, 'asksaveasfilename', side_effect=['', target]), patch(
                'main.write_workbook', side_effect=OSError('disk full')), patch.object(
                app.dialogs, 'showerror') as error:
            app.close()
            error.assert_not_called()
            self.assertTrue(app.winfo_exists())
            app.close()
            error.assert_called_once()
        self.assertTrue(app.winfo_exists())
        self.assertTrue(app.dirty)
        self.assertIsNone(app.path)
        self.assertEqual(app.sheet.raw(0, 0), 'keep this')

    def test_replace_cancel_then_save_writes_current_file(self):
        first = self.workbook('test1.qsheet', 'first')
        second = self.workbook('test2.qsheet', 'second')
        app = self.app(str(second))
        app.edit('updated')
        with patch.object(app.dialogs, 'unsaved_changes', side_effect=['cancel', 'save']), patch.object(
                app.dialogs, 'asksaveasfilename') as filename:
            app.open_path(first)
            self.assertEqual(app.path, str(second))
            app.open_path(first)
        filename.assert_not_called()
        self.assertEqual(app.path, str(first))
        self.assertEqual(app.sheet.raw(0, 0), 'first')
        self.assertEqual(read_workbook(second)['worksheets'][0]['sheet']['cells']['A1'], 'updated')

    def test_spawn_preserves_literal_arguments(self):
        app = self.app(new_window=True)
        path = self.root/'literal $; [braces] ü.qsheet'
        with patch('main.subprocess.Popen') as popen:
            app.spawn_file(path)
        command = popen.call_args.args[0]
        self.assertEqual(command[-1], str(path))
        self.assertNotIn('shell', popen.call_args.kwargs)

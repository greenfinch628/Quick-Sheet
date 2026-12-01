"""Focused 1.5 acceptance checks using isolated settings and recovery."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import tkinter as tk
from tkinter import ttk
from main import App
from fileio import write_workbook, read_workbook
from session_storage import Store, atomic_json


class SettingsSessions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.path = self.root/'session.json'
        self.apps = []

    def tearDown(self):
        for a in self.apps:
            try: a.destroy()
            except tk.TclError: pass
        self.tmp.cleanup()

    def app(self, new_window=True, **kw):
        tk._default_root = None
        a = App(state_path=self.path, new_window=new_window, **kw)
        self.apps.append(a)
        a.update()
        return a

    def test_defaults_belong_to_worksheets_and_roundtrip(self):
        a = self.app()
        self.assertEqual(len(a.worksheets),2)
        a.sheet.set(0,0,'12.345')
        a.sheet.styles['A2'] = {'decimals':0,'bold':True}
        a.store.change_preferences(dict(default_decimal_places=4,cell_font='Courier',cell_size=15,default_worksheets=3))
        a.read_preferences()
        self.assertEqual(a.sheet.display(0,0),'12.35')
        a.add_worksheet()
        self.assertEqual(a.sheet.default_decimal_places,4)
        self.assertEqual(a.sheet.cell_font,'Courier')
        path = self.root/'book.qsheet'
        write_workbook(a.workbook_data(),path)
        a.load_workbook(read_workbook(path),str(path))
        a.select_worksheet(0)
        self.assertEqual(a.sheet.display(0,0),'12.35')
        self.assertTrue(a.sheet.styles['A2']['bold'])
        a.dirty = False
        a.new()
        self.assertEqual(len(a.worksheets),3)
        self.assertEqual(a.sheet.cell_size,15)

    def test_recent_limit_clear_and_missing(self):
        a=self.app()
        for i in range(12):
            path=self.root/f'{i}.qsheet'; path.touch(); a.remember_file(path)
        a.remember_file(path)
        self.assertEqual(len(a.recent_files),12)
        labels=lambda:[a.file_menu.entrycget(i,'label') for i in range(a.file_menu.index('end')+1)
                       if a.file_menu.type(i)=='command']
        self.assertEqual(sum('.qsheet' in x for x in labels()),10)
        a.store.change_preferences({'recent_limit':0}); a.read_preferences(); a.update_recent_menu()
        self.assertFalse(any('.qsheet' in x for x in labels()))
        self.assertEqual(len(a.recent_files),12)
        a.store.snapshot('existing', {'dirty': True}, closed=True)
        before = (a.store.recovery / 'existing.json').read_bytes()
        a.clear_recent_files()
        self.assertEqual(a.store.prefs()['recent'],[])
        self.assertEqual(a.recent_limit,0)
        self.assertEqual(list((self.root/'recovery').glob('*.json'))[0].read_bytes(),before)
        a.remember_file(path); path.unlink(); a.update_recent_menu()
        self.assertEqual(a.recent_files,[str(path)])

    def test_legacy_migration_missing_defaults_explicit_launch(self):
        atomic_json(self.path, {'default_decimal_places':5,'recent':[], 'custom':'keep',
                              'dirty':True,'sheet':{'cells':{'A1':'legacy'},'cell_font':'Courier','cell_size':13}})
        a=self.app(new_window=False)
        self.assertIsNotNone(a.startup)
        self.assertEqual(a.sheet.raw(0,0),'')
        self.assertEqual(a.sheet.default_decimal_places,5)
        self.assertEqual(a.default_cell_size,13)
        self.assertEqual(a.store.prefs()['custom'],'keep')
        path=self.root/'explicit.qsheet'
        workbook=a.workbook_data(); workbook['worksheets'][0]['sheet']['cells']={'A1':'disk'}
        write_workbook(workbook,path)
        a.close()
        b=self.app(filename=str(path))
        self.assertEqual(b.sheet.raw(0,0),'disk')
        self.assertEqual(b.store.available(),['legacy'])
        self.assertTrue(self.path.exists())

    def test_old_native_file_adopts_missing_defaults_without_rewriting(self):
        a=self.app()
        data=a.workbook_data()
        for item in data['worksheets']:
            for key in ('default_decimal_places','cell_font','cell_size'):
                item['sheet'].pop(key,None)
        path=self.root/'old-format.qsheet'
        path.write_text(json.dumps(data))
        before=path.read_bytes()
        a.store.change_preferences(dict(default_decimal_places=6,cell_font='Courier',cell_size=16))
        a.read_preferences(); a.open_path(path)
        self.assertEqual(a.sheet.default_decimal_places,6)
        self.assertEqual(a.sheet.cell_size,16)
        self.assertEqual(path.read_bytes(),before)
        self.assertTrue(a.save())
        self.assertEqual(read_workbook(path)['worksheets'][0]['sheet']['default_decimal_places'],6)

    def test_menu_font_updates_other_window_without_changing_worksheet(self):
        a=self.app(); b=self.app(new_window=True)
        old=b.sheet.dump()
        a.store.change_preferences(dict(ui_font='Courier',ui_size=15,default_decimal_places=7))
        b.after_cancel(b._preferences_timer)
        b.poll_preferences()
        self.assertEqual(b.ui_font,'Courier')
        self.assertEqual(b.ui_size,15)
        self.assertEqual(b.sheet.dump(),old)
        with patch('main.sys.frozen',True,create=True):
            self.assertEqual(b.launch_command(),[__import__('sys').executable])

    def test_settings_cancel_filter_validation_and_ok(self):
        a=self.app()
        def descendants(widget):
            result=[]
            for w in widget.winfo_children(): result += [w]+descendants(w)
            return result
        def exercise(win):
            controls=descendants(win)
            boxes=[w for w in controls if isinstance(w,ttk.Combobox)]
            spins=[w for w in controls if isinstance(w,ttk.Spinbox)]
            self.assertEqual(len(boxes),2)
            all_fonts=boxes[0].cget('values')
            boxes[0].set('MONO'); boxes[0].event_generate('<KeyRelease>',keysym='O'); win.update()
            self.assertTrue(all('mono' in f.casefold() for f in boxes[0].cget('values')))
            self.assertEqual(boxes[1].cget('values'),all_fonts)
            boxes[0].set(''); boxes[0].event_generate('<KeyRelease>',keysym='BackSpace'); win.update()
            self.assertEqual(boxes[0].cget('values'),all_fonts)
            boxes[0].set('invalid-family-xyz')
            ok=next(w for w in controls if isinstance(w,ttk.Button) and w.cget('text')=='OK')
            with patch.object(a.dialogs,'showerror') as error: ok.invoke(); error.assert_called_once()
            boxes[0].set(all_fonts[0]); boxes[1].set(all_fonts[-1])
            for spin,value in zip(spins,[12,14,3,7,4]): spin.set(value)
            ok.invoke()
        with patch('dialogs.CenteredWindow.show',lambda self:None):
            a.settings()
            win=next(w for w in a.winfo_children() if isinstance(w,tk.Toplevel))
            win.update_idletasks()
            exercise(win)
            before=a.store.prefs()
            a.settings()
            win=next(w for w in a.winfo_children() if isinstance(w,tk.Toplevel))
            win.update_idletasks()
            controls=descendants(win)
            next(w for w in controls if isinstance(w,ttk.Combobox)).set('changed')
            next(w for w in controls if isinstance(w,ttk.Button) and w.cget('text')=='Cancel').invoke()
            self.assertEqual(a.store.prefs(),before)
        self.assertEqual(a.default_worksheets,4)
        self.assertEqual(a.default_decimal_places,3)
        self.assertEqual(a.sheet.default_decimal_places,2)

if __name__=='__main__': unittest.main()

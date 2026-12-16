"""Native menubar focus/grab regression checks; actual browser stacking is manual."""
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import Mock
from main import App
from native_menu_focus import NativeMenuFocus


class NativeMenuFocusTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.a=App(state_path=Path(self.temp.name)/'state.json',new_window=True)
        self.a.geometry('1100x720+20+20'); self.a.update()
        if self.a.tk.call('tk','windowingsystem')!='x11':
            self.a.destroy(); self.temp.cleanup()
            self.skipTest('X11 workaround; Windows native menu loop is unchanged')
        self.other=tk.Tk()
        self.other.geometry('500x400+10+10'); self.other.update()
        self.a.canvas.focus_force(); self.a.update()
        self.errors=[]
        self.a.report_callback_exception=lambda *args:self.errors.append(args)
        self.bar=next(str(path) for path in self.a.tk.splitlist(self.a.tk.call('winfo','children','.'))
                      if str(path).startswith('.#') and self.a.tk.call('winfo','class',path)=='Menu')

    def tearDown(self):
        self.other.destroy(); self.a.destroy(); self.temp.cleanup()

    def open_menu(self,label):
        a=self.a
        index=a.menubar.index(label)
        a.tk.call(self.bar,'activate',index)
        a.tk.call('::tk::MenuButtonDown',self.bar)
        menu=a.tk.call(self.bar,'entrycget',index,'-menu')
        a.tk.call('::tk::MenuFirstEntry',menu); a.update()
        self.assertTrue(a.tk.getboolean(a.tk.call('winfo','ismapped',menu)))
        return menu

    def test_external_focus_closes_data_and_releases_grab_in_both_arrangements(self):
        a=self.a
        for geometry in ('800x450+10+10','500x400+600+350'):
            with self.subTest(geometry=geometry):
                a.canvas.focus_force(); a.update()
                menu=self.open_menu('Data')
                self.assertTrue(a.tk.call('grab','current'))
                self.other.geometry(geometry); self.other.update(); self.other.lift(); self.other.focus_force()
                self.other.update(); a.update()
                # Let the independent X connection deliver its server event.
                a.after(50,a.quit); a.mainloop()
                self.assertFalse(a.tk.getboolean(a.tk.call('winfo','ismapped',menu)))
                self.assertFalse(a.tk.call('grab','current'))
                self.assertIs(self.other.focus_get(),self.other)
                self.assertEqual(str(a.tk.getvar('::tk::Priv(menuBar)')),'')
                self.assertIn(str(a.tk.call(self.bar,'index','active')),('','none'))
        self.assertEqual(self.errors,[])

    def test_internal_submenu_keyboard_escape_reopen_and_command_once(self):
        a=self.a
        menu=self.open_menu('File')
        recent=a.tk.call(menu,'entrycget',a.file_menu.index('Recent Files'),'-menu')
        a.tk.call(menu,'postcascade',a.file_menu.index('Recent Files'))
        a.tk.call('focus',recent); a.update()
        self.assertTrue(a.tk.getboolean(a.tk.call('winfo','ismapped',menu)))
        a.tk.call('focus',menu)
        a.tk.call('event','generate',menu,'<Escape>'); a.update()
        self.assertFalse(a.tk.getboolean(a.tk.call('winfo','ismapped',menu)))
        menu=self.open_menu('Data')
        a.tk.call('event','generate',menu,'<Down>'); a.update()
        self.assertTrue(a.tk.getboolean(a.tk.call('winfo','ismapped',menu)))
        calls=[]
        a.nametowidget(a.menubar.entrycget('Data','menu')).entryconfigure('Clear filters',command=lambda:calls.append(1))
        a.tk.call(menu,'activate',a.nametowidget(a.menubar.entrycget('Data','menu')).index('Clear filters'))
        a.tk.call('event','generate',menu,'<Return>'); a.update()
        self.assertEqual(calls,[1])
        self.assertFalse(a.tk.getboolean(a.tk.call('winfo','ismapped',menu)))
        self.assertEqual(self.errors,[])

    def test_non_x11_keeps_native_handling(self):
        owner=Mock(); owner.tk.call.return_value='win32'
        NativeMenuFocus(owner)
        owner.bind_all.assert_not_called()
        owner.bind_class.assert_not_called()


if __name__=='__main__': unittest.main()

"""Exercise actual pointer/key events with the font list posted."""
import tkinter as tk
from tkinter import ttk
import unittest
from dialogs import SearchableFontSelector


class FontSelectorTests(unittest.TestCase):
    def setUp(self):
        self.root=tk.Tk()
        self.name=tk.StringVar(value='Arial')
        self.box=SearchableFontSelector(self.root,textvariable=self.name,
                                       values=['Arial','DejaVu Sans Mono','Liberation Mono','Serif'])
        self.box.pack()
        self.other=ttk.Entry(self.root); self.other.pack()
        self.root.update()
        self.box.focus_force(); self.root.update()
        self.name.trace_add('write',self.filter)

    def filter(self,*args):
        self.box.configure(values=[name for name in ['Arial','DejaVu Sans Mono','Liberation Mono','Serif']
                                   if self.name.get().casefold() in name.casefold()])

    def tearDown(self):
        self.root.destroy()

    def click(self, widget, x=10, y=10):
        widget.event_generate('<ButtonPress-1>',x=x,y=y)
        widget.event_generate('<ButtonRelease-1>',x=x,y=y)
        self.root.update()

    def test_open_click_name_type_and_choose_with_keyboard(self):
        self.click(self.box,x=self.box.winfo_width()-5)
        popup=self.box.popup
        self.assertIsNotNone(popup)
        self.click(self.box,x=20)
        self.assertIs(self.box.popup,popup)
        self.assertIs(self.root.focus_get(),self.box)
        self.box.selection_range(0,'end')
        for letter in 'MONO': self.box.event_generate('<KeyPress>',keysym=letter)
        self.root.update()
        self.assertEqual(self.name.get(),'MONO')
        self.assertIs(self.box.popup,popup)
        self.assertEqual(self.box.matches.get(0,'end'),('DejaVu Sans Mono','Liberation Mono'))
        self.box.event_generate('<Down>'); self.box.event_generate('<Return>')
        self.assertEqual(self.name.get(),'DejaVu Sans Mono')
        self.assertIsNone(self.box.popup)

    def test_clear_mouse_selection_escape_and_outside_click(self):
        self.box.event_generate('<Down>'); self.root.update()
        self.name.set('mono'); self.root.update()
        self.name.set(''); self.root.update()
        self.assertEqual(self.box.matches.size(),4)
        self.click(self.box.matches,y=4)
        self.assertEqual(self.name.get(),'Arial')
        self.assertIsNone(self.box.popup)
        self.box.event_generate('<Down>'); self.root.update()
        self.box.event_generate('<Escape>'); self.root.update()
        self.assertIsNone(self.box.popup)
        self.assertTrue(self.root.winfo_exists())
        self.box.event_generate('<Down>'); self.root.update()
        self.click(self.other)
        self.assertIsNone(self.box.popup)

if __name__=='__main__': unittest.main()

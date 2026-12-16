import copy
import tkinter as tk
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from main import App
from text_sheets import TextSheet
from fileio import read_workbook, validate_workbook


class TextSheetTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.a=App(state_path=self.root/'session.json',new_window=True)
        self.a.update()
    def tearDown(self):
        try: self.a.destroy()
        except tk.TclError: pass
        self.temp.cleanup()
    def put(self,text):
        self.a.text_editor().insert('end-1c',text)
        self.a.update()
    def test_exact_mixed_roundtrip_and_legacy(self):
        a=self.a; a.sheet.set(0,0,'=1+2'); a.sheet.styles['A1']={'bold':True}; a.sheet.col_widths['0']=201
        legacy=a.workbook_data(); self.assertEqual(legacy['version'],1)
        a.new_text_sheet(); self.put('Unicode é 漢字\t=1+1\n\nend\n\n')
        self.assertTrue(a.dirty)
        path=self.root/'mixed.qsheet'
        with patch.object(a.dialogs,'asksaveasfilename',return_value=str(path)): self.assertTrue(a.save())
        data=read_workbook(path); self.assertEqual(data['version'],2)
        self.assertEqual(data['worksheets'][1]['type'],'text')
        self.assertFalse(a.dirty)
        a.load_workbook(data,str(path)); a.update()
        self.assertEqual(a.sheet_index,1)
        self.assertEqual(a.text_editor().get('1.0','end-1c'),'Unicode é 漢字\t=1+1\n\nend\n\n')
        a.select_worksheet(0); self.assertEqual(a.sheet.display(0,0),'3.00')
        self.assertEqual(a.sheet.col_widths['0'],201)
        a.select_worksheet(1); a.update(); self.assertFalse(a.dirty)
        a.load_workbook(legacy); self.assertFalse(a.is_text())
        self.assertEqual(a.workbook_data()['version'],1)
        unknown=copy.deepcopy(data); unknown['worksheets'][1]['type']='future'
        with self.assertRaises(ValueError): validate_workbook(unknown)
        old=copy.deepcopy(data); old['version']=1
        with self.assertRaises(ValueError): validate_workbook(old)
    def test_duplicate_find_replace_undo_and_view(self):
        a=self.a; a.new_text_sheet(); self.put('first\nsecond\t=1+1\n')
        editor=a.text_editor(); editor.mark_set('insert','2.3'); editor.tag_add('sel','1.0','1.5')
        a.dirty=False; a.select_worksheet(0); a.select_worksheet(1); a.update()
        self.assertEqual(editor.index('insert'),'2.3'); self.assertEqual(editor.get('sel.first','sel.last'),'first')
        self.assertFalse(a.dirty)
        a.add_worksheet(True); self.assertIsNot(a.text_editor(),editor)
        self.assertEqual(a.replace_matches('first','copy',True),1)
        self.assertTrue(a.sheet.text.startswith('copy'))
        a.undo(); self.assertTrue(a.sheet.text.startswith('first'))
        a.redo(); self.assertTrue(a.sheet.text.startswith('copy'))
        a.select_worksheet(1); self.assertTrue(a.sheet.text.startswith('first'))
        a.sheet.search_text='second'; self.assertTrue(a.find_next())
        self.assertEqual(a.text_editor().get('sel.first','sel.last'),'second')
        a.select_worksheet(2)
        with patch('main.simpledialog.askstring',return_value='Conclusions'): a.rename_worksheet()
        self.assertEqual(a.worksheets[2]['name'],'Conclusions')
        with patch.object(a.dialogs,'askyesno',return_value=True): a.delete_worksheet()
        self.assertEqual(len(a.worksheets),2)
    def test_shortcuts_surfaces_clipboard_and_reorder(self):
        a=self.a
        a.select(4,2); a.new_text_sheet(); a.update()
        editor=a.text_editor(); editor.focus_force(); a.update()
        self.assertFalse(a.canvas.winfo_ismapped()); self.assertFalse(a.formula.winfo_ismapped())
        self.assertEqual(a.menubar.entrycget('Format','state'),'disabled')
        a.clipboard_clear(); a.clipboard_append('é 漢字 😀\t=1+1\n\n')
        editor.event_generate('<<Paste>>'); a.update()
        expected=editor.get('1.0','end-1c')
        self.assertEqual(expected,'é 漢字 😀\t=1+1\n\n')
        path=self.root/'shortcut.qsheet'
        with patch.object(a.dialogs,'asksaveasfilename',return_value=str(path)):
            editor.event_generate('<Control-s>'); a.update()
        self.assertTrue(path.exists()); self.assertFalse(a.dirty)
        self.assertEqual(a.sheet.text,expected)
        a._tab_drag=1
        with patch.object(a.tabs,'index',return_value=0):
            from types import SimpleNamespace
            a.tab_release(SimpleNamespace(x=1,y=1))
        a.update(); self.assertEqual(a.sheet_index,0); self.assertIs(a.text_editor(),editor)
        a.select_worksheet(1); a.update()
        self.assertTrue(a.canvas.winfo_ismapped()); self.assertTrue(a.formula.winfo_ismapped())
        self.assertEqual(a.active,(4,2)); self.assertEqual(a.menubar.entrycget('Format','state'),'normal')

    def test_tab_drop_marker(self):
        a=self.a
        a.new_text_sheet()
        a.update()
        tabs=a.tabs
        marker=a._tab_marker
        y=tabs.nametowidget(tabs.select()).winfo_y()//2
        def send(event,x):
            tabs.event_generate(event,x=x,y=y)
            a.update()
        def edges():
            return [next(x for x in range(tabs.winfo_width()) if a.tab_at(x,y)==i)
                    for i in range(3)]
        first,second,plus=edges()
        send('<ButtonPress-1>',second+8)
        send('<B1-Motion>',first+8)
        self.assertTrue(marker.winfo_ismapped())
        self.assertAlmostEqual(marker.winfo_rootx()-tabs.winfo_rootx(),first,delta=2)
        send('<ButtonRelease-1>',first+8)
        self.assertFalse(marker.winfo_ismapped())
        self.assertEqual(a.sheet_index,0)
        first,second,plus=edges()
        send('<ButtonPress-1>',first+8)
        for x in (second+8,plus+5):
            send('<B1-Motion>',x)
            self.assertTrue(marker.winfo_ismapped())
            self.assertEqual(marker.winfo_rootx()-tabs.winfo_rootx()+2,plus)
        send('<B1-Motion>',tabs.winfo_width()-5)
        self.assertFalse(marker.winfo_ismapped())
        send('<ButtonRelease-1>',second+8)
        self.assertEqual(a.sheet_index,1)
        self.assertTrue(a.is_text())

    def test_conversion_guards(self):
        a=self.a; name=a.worksheets[0]['name']
        self.assertEqual(a.conversion_reason(),''); a.convert_sheet(); self.assertTrue(a.is_text())
        self.assertEqual(a.worksheets[0]['name'],name); self.assertEqual(a.sheet_index,0)
        self.put(' \n'); self.assertTrue(a.conversion_reason())
        with patch.object(a.dialogs,'showinfo'): a.convert_sheet()
        self.assertTrue(a.is_text())
        a.text_editor().delete('1.0','end'); a.update(); a.convert_sheet(); self.assertFalse(a.is_text())
        for field,value in [('cells',{'A1':'=""'}),('styles',{'A1':{'bold':True}}),('col_widths',{'0':100}),('row_heights',{'0':30}),('column_decimals',{'0':4})]:
            setattr(a.sheet,field,value); self.assertTrue(a.conversion_reason()); setattr(a.sheet,field,{})
        a.add_worksheet(); a.sheet.set(0,0,"='"+name+"'!A1")
        a.select_worksheet(0); self.assertIn('reference',a.conversion_reason())
    def test_context_target_and_pending_edits(self):
        a=self.a; a.new_text_sheet(); self.put('keep these notes')
        menus=[]
        from types import SimpleNamespace
        with patch.object(a.tabs,'index',return_value=0), patch.object(tk.Menu,'tk_popup',lambda menu,*args:menus.append(menu)):
            a.worksheet_menu(SimpleNamespace(x=1,y=1,x_root=1,y_root=1))
        self.assertEqual(a.sheet_index,0)
        menu=menus[0]; menu.invoke('Convert to Text Sheet')
        self.assertTrue(a.is_text()); self.assertEqual(a.worksheets[1]['sheet'].text,'keep these notes')
        with patch.object(a.dialogs,'askyesno',return_value=True): a.delete_worksheet()
        self.assertEqual(len(a.worksheets),1); a.delete_worksheet(); self.assertEqual(len(a.worksheets),1)
        a.text_editor().delete('1.0','end'); a.update(); a.convert_sheet()
        a.edit('=""'); self.assertTrue(a.conversion_reason())
        self.assertEqual(a.sheet.raw(0,0),'=""')

    def test_cancel_failed_save_and_close(self):
        a=self.a; a.new_text_sheet(); self.put('only notes')
        with patch.object(a.dialogs,'asksaveasfilename',return_value=''): self.assertFalse(a.save())
        self.assertTrue(a.dirty); self.assertEqual(a.sheet.text,'only notes')
        with patch.object(a.dialogs,'asksaveasfilename',return_value=str(self.root/'missing'/'book.qsheet')), patch.object(a.dialogs,'showerror'):
            self.assertFalse(a.save())
        self.assertTrue(a.dirty)
        with patch.object(a.dialogs,'unsaved_changes',return_value='cancel'): a.close()
        self.assertTrue(a.winfo_exists()); self.assertEqual(a.text_editor().get('1.0','end-1c'),'only notes')
        with patch.object(a.dialogs,'asksaveasfilename',return_value=str(self.root/'bad.csv')), patch.object(a.dialogs,'showerror'):
            self.assertFalse(a.save(True))
        self.assertFalse((self.root/'bad.csv').exists())
        with patch.object(a.dialogs,'unsaved_changes',return_value='save'), patch.object(a.dialogs,'asksaveasfilename',return_value=str(self.root/'closed.qsheet')):
            a.close()
        self.assertEqual(read_workbook(self.root/'closed.qsheet')['worksheets'][1]['sheet']['text'],'only notes')

if __name__=='__main__': unittest.main()

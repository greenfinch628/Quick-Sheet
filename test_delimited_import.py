import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from main import App
from fileio import read_sheet, read_workbook

class ImportTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.app=App(state_path=self.root/'session.json',new_window=True)
        self.app.update()
    def tearDown(self):
        self.app.destroy(); self.temp.cleanup()
    def run_import(self,paths):
        with patch.object(self.app.dialogs,'askopenfilenames',return_value=paths), patch.object(self.app.dialogs,'showerror') as errors:
            self.app.import_csv()
        return errors
    def test_append_and_save(self):
        a=self.app; a.worksheets[0]['name']='files'; original=a.sheet
        original.set(0,0,'=1+2'); original.styles['A1']={'bold':True}; a.changed()
        a.path=str(self.root/'book.qsheet')
        csv=self.root/'files.CSV'; tsv=self.root/'files.tsv'; bad=self.root/'bad.csv'
        csv.write_text('\ufeffhead,,"quoted,comma"\n"multi\nline",é,"escaped ""quote"""',encoding='utf-8',newline='')
        tsv.write_text('first\t"quoted\ttab"\n1\t2'); bad.write_text('"unterminated')
        errors=self.run_import([csv,bad,self.root/'missing.csv',tsv])
        self.assertEqual([x['name'] for x in a.worksheets],['files','files (2)','files (3)'])
        self.assertIs(a.worksheets[0]['sheet'],original); self.assertEqual(original.raw(0,0),'=1+2')
        self.assertEqual(a.sheet_index,2); self.assertEqual(a.sheet.raw(0,1),'quoted\ttab')
        parsed=a.worksheets[1]['sheet']
        self.assertEqual(parsed.raw(0,0),'head'); self.assertEqual(parsed.raw(0,1),'')
        self.assertEqual(parsed.raw(1,0),'multi\nline'); self.assertEqual(parsed.raw(1,2),'escaped "quote"')
        errors.assert_called_once(); self.assertIn('bad.csv',errors.call_args.args[1])
        self.assertTrue(a.save()); saved=read_workbook(a.path); a.load_workbook(saved,a.path)
        self.assertEqual(len(a.worksheets),3)
        self.assertEqual(a.sheet.col_widths,saved['worksheets'][2]['sheet']['col_widths'])
        self.assertEqual(tsv.read_text(),'first\t"quoted\ttab"\n1\t2')
    def test_failure_cancel_and_preference(self):
        a=self.app; before=a.workbook_data(); dirty=a.dirty
        self.run_import([]); self.run_import([self.root/'missing.tsv'])
        self.assertEqual(a.workbook_data(),before); self.assertEqual(a.dirty,dirty)
        path=self.root/'costs.dec.tsv'; path.write_text('a long value\t2')
        a.store.change_preferences({'autofit_import':False}); self.run_import([path])
        self.assertEqual(a.sheet.col_widths,{}); self.assertEqual(a.worksheets[-1]['name'],'costs.dec')
        a.destroy(); self.app=App(state_path=self.root/'session.json',new_window=True)
        self.assertFalse(self.app.autofit_import)
        with path.open('wb') as stream: stream.truncate(32*1024*1024+1)
        with self.assertRaisesRegex(ValueError,'32 MiB'): read_sheet(path)
    def test_autofit_and_undo(self):
        a=self.app
        a.sheet.set(0,0,'=12345+1'); a.sheet.set(0,1,'x'); a.sheet.set(0,2,'longest line\nx')
        a.sheet.styles['A1']={'font_size':24,'bold':True,'italic':True,'format':'Currency'}
        widths=a.fitted_widths(a.sheet,[0,1,2]); self.assertGreater(widths['0'],widths['1'])
        a.select_header(1,0,preserve=False); a.select_header(1,2,extend=True)
        self.assertEqual(list(a.autofit_targets(1)),[0,1,2]); self.assertEqual(list(a.autofit_targets(3)),[3])
        a.double_click(SimpleNamespace(x=a.GUTTER+a.column_width(0),y=5))
        self.assertEqual(a.sheet.col_widths,widths)
        a.undo(); self.assertEqual(a.sheet.col_widths,{})
        a.redo(); self.assertEqual(a.sheet.col_widths,widths)
        menu=unittest.mock.Mock()
        with patch.object(a,'new_context_menu',return_value=menu):
            a.context_menu(SimpleNamespace(num=3,x=a.GUTTER+widths['0']+5,y=5,x_root=100,y_root=100))
        self.assertEqual(a.bounds()[1::2],(0,2))
        commands={call.kwargs.get('label'):call.kwargs.get('command') for call in menu.add_command.call_args_list}
        self.assertIn('AutoFit Column Width',commands)
        commands['AutoFit Column Width']()
        event=SimpleNamespace(x=a.GUTTER+widths['0'],y=5,state=0)
        a.click(event)
        event.x+=30; a.drag(event); a.finish_resize(event)
        self.assertEqual(a.column_width(0),widths['0']+30)
        a.undo(); self.assertEqual(a.sheet.col_widths,widths)

if __name__=='__main__': unittest.main()

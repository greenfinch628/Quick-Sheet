"""Selected-cell font toolbar, rendering and persistence regressions."""
import json
from pathlib import Path
from unittest.mock import patch
import unittest
from tkinter import font
import test_app
from fileio import read_workbook, read_sheet, write_sheet
from sheet import address
from main import App


class CellTypographyTests(unittest.TestCase):
    setUp=test_app.AppTests.setUp
    tearDown=test_app.AppTests.tearDown

    def test_font_size_and_buttons_apply_only_selected_block_with_undo(self):
        a=self.app
        defaults=(a.sheet.cell_font,a.sheet.cell_size,a.default_cell_font,a.default_cell_size)
        a.sheet.set(0,0,'12.345'); a.sheet.styles['A1']={'decimals':3}
        a.select(0,0); a.select(1,1,extend=True)
        family=a.font_families[0]
        a.font_control.set(family)
        a.font_control.event_generate('<<ComboboxSelected>>')
        a.font_size_control.set('28')
        a.font_size_control.event_generate('<<ComboboxSelected>>')
        for key in ('bold','italic','underline'): a.emphasis_buttons[key].invoke()
        for row in range(2):
            for col in range(2):
                style=a.sheet.style(row,col)
                self.assertEqual(style['font_family'],family)
                self.assertEqual(style['font_size'],28)
                self.assertTrue(all(style[k] for k in ('bold','italic','underline')))
        self.assertEqual(a.sheet.style(0,2),{})
        self.assertEqual(a.sheet.style(0,0)['decimals'],3)
        self.assertEqual(a.sheet.raw(0,0),'12.345')
        self.assertEqual((a.sheet.cell_font,a.sheet.cell_size,a.default_cell_font,a.default_cell_size),defaults)
        self.assertGreater(a.row_height(0),a.H)
        self.assertIn((family,28,True,True,True),a.render_fonts)
        a.undo(); self.assertFalse(a.sheet.style(0,0).get('underline',False))
        a.redo(); self.assertTrue(a.sheet.style(0,0)['underline'])
        a.select(2,2)
        self.assertEqual(a.selection_font.get(),defaults[0])
        self.assertEqual(tuple(a.font_control.cget('values')),tuple(a.font_families))
        self.assertEqual(a.selection_size.get(),str(defaults[1]))
        self.assertFalse(any(v.get() for v in a.emphasis_vars.values()))

    def test_row_column_and_mixed_size_selection(self):
        a=self.app
        for axis in (0,1):
            a.select_header(axis,2,preserve=False)
            a.selection_size.set('18'); a.apply_cell_size()
            r1,c1,r2,c2=a.bounds()
            self.assertTrue(all(a.sheet.style(r,c)['font_size']==18
                                for r in range(r1,r2+1) for c in range(c1,c2+1)))
            self.assertNotIn('font_size',a.sheet.style(r2+1,c2+1))
            a.undo()
        a.sheet.styles['B1']={'font_size':25}
        a.select(0,0); a.select(0,1,extend=True)
        a.selection_size.set(str(a.sheet.cell_size)); a.apply_cell_size()
        self.assertEqual(a.sheet.style(0,1)['font_size'],a.sheet.cell_size)

    def test_colors_cancel_and_invalid_fonts(self):
        a=self.app; a.select(1,1)
        for key,button in [('foreground',a.text_color_button),('background',a.fill_color_button)]:
            with patch.object(a.dialogs,'askcolor',return_value=((12,34,56),'#0c2238')):
                button.invoke()
                a.color_palette.custom()
                self.assertTrue(a.color_palette.winfo_exists())
                a.color_palette.apply_button.invoke()
            self.assertEqual(a.sheet.style(1,1)[key],'#0c2238')
        before=json.dumps(a.sheet.dump(),sort_keys=True); count=len(a.undo_stack)
        with patch.object(a.dialogs,'askcolor',return_value=(None,None)):
            a.fill_color_button.invoke()
            a.color_palette.custom()
            self.assertTrue(a.color_palette.winfo_exists())
            a.color_palette.destroy()
        self.assertEqual(a.store.prefs()['custom_colors'],['#0c2238'])
        for size in ('0','201','abc','12.5'):
            a.selection_size.set(size)
            with patch.object(a.dialogs,'showerror') as error: a.apply_cell_size(); error.assert_called_once()
        a.selection_font.set('missing-family-xyz')
        with patch.object(a.dialogs,'showerror') as error: a.apply_cell_font(); error.assert_called_once()
        self.assertEqual(json.dumps(a.sheet.dump(),sort_keys=True),before)
        self.assertEqual(len(a.undo_stack),count)

    def test_shade_palette_click_keyboard_and_cancel(self):
        from types import SimpleNamespace
        a=self.app
        a.select(0,0); a.select(1,1,extend=True)
        a.text_color_button.invoke(); a.update()
        palette=a.color_palette
        color=palette.COLORS[4][2]
        palette.canvas.event_generate('<Button-1>',x=palette.PAD+4*(palette.CELL_W+palette.GAP)+10,
                                      y=2*palette.CELL_H+10)
        a.update()
        self.assertTrue(all(a.sheet.style(r,c)['foreground']==color for r in range(2) for c in range(2)))
        self.assertNotIn('foreground',a.sheet.style(0,2))
        self.assertTrue(palette.winfo_exists())
        self.assertFalse(a.dirty)
        self.assertEqual(len(a.undo_stack),0)
        palette.apply_button.invoke()
        self.assertFalse(palette.winfo_exists())
        self.assertFalse(a._selection_visible)
        self.assertEqual(a.anchor,a.active)
        self.assertIn('No cells selected',a.status.cget('text'))
        a.undo(); self.assertNotIn('foreground',a.sheet.style(0,0))
        a.select(0,0); a.select(1,1,extend=True)
        self.assertTrue(a._selection_visible)
        a.fill_color_button.invoke(); a.update()
        palette=a.color_palette
        palette.canvas.event_generate('<Right>'); a.update()
        expected=palette.colors[palette.index]
        palette.canvas.event_generate('<Return>'); a.update()
        self.assertEqual(a.sheet.style(0,0)['background'],expected)
        self.assertTrue(palette.winfo_exists())
        palette.apply_button.invoke()
        self.assertFalse(a._selection_visible)
        before=json.dumps(a.sheet.dump(),sort_keys=True)
        a.text_color_button.invoke(); a.update()
        a.color_palette.canvas.event_generate('<Escape>'); a.update()
        self.assertFalse(a.color_palette.winfo_exists())
        a.fill_color_button.invoke(); a.update()
        a.color_palette.outside(SimpleNamespace(x_root=-1,y_root=-1))
        self.assertEqual(json.dumps(a.sheet.dump(),sort_keys=True),before)

    def test_preview_cancel_restores_mixed_colors_and_save_ignores_preview(self):
        a=self.app
        a.sheet.styles['A1']={'foreground':'#123456','bold':True}
        a.sheet.styles['B2']={'background':'#abcdef'}
        a.select(0,0); a.select(1,1,extend=True)
        before=json.dumps(a.sheet.dump(),sort_keys=True)
        for button in (a.text_color_button,a.fill_color_button):
            button.invoke(); a.update()
            a.color_palette.choose('#ff0000')
            a.color_palette.choose('#00ff00')
            self.assertFalse(a._selection_visible)
            self.assertFalse(a.dirty)
            self.assertEqual(len(a.undo_stack),0)
            a.color_palette.destroy()
            self.assertTrue(a._selection_visible)
            self.assertEqual(json.dumps(a.sheet.dump(),sort_keys=True),before)
        a.fill_color_button.invoke(); a.update()
        a.color_palette.choose('#ff0000')
        path = Path(self.temp.name) / 'preview.qsheet'
        with patch.object(a.dialogs, 'asksaveasfilename', return_value=str(path)):
            self.assertTrue(a.save())
        self.assertFalse(a.color_palette.winfo_exists())
        state=read_workbook(path)
        self.assertEqual(state['worksheets'][0]['sheet']['styles'],a.sheet.styles)
        self.assertEqual(json.dumps(a.sheet.dump(),sort_keys=True),before)

    def test_editor_native_and_excel_roundtrip(self):
        a=self.app; family=a.font_families[0]
        a.sheet.set(0,0,'styled')
        a.apply_style(font_family=family,font_size=24,bold=True,italic=True,underline=True,
                      foreground='#123456',background='#abcdef')
        a.edit()
        actual=font.Font(root=a,name=str(a.editor.cget('font')),exists=True)
        self.assertEqual(actual.cget('size'),24)
        self.assertEqual(actual.cget('underline'),1)
        a.finish_edit()
        expected=a.sheet.style(0,0)
        path=Path(self.temp.name)/'styled.qsheet'
        with patch.object(a.dialogs,'asksaveasfilename',return_value=str(path)): self.assertTrue(a.save())
        self.assertEqual(read_workbook(path)['worksheets'][0]['sheet']['styles']['A1'],expected)
        excel=Path(self.temp.name)/'styled.xlsx'
        write_sheet(a.sheet,excel)
        imported=read_sheet(excel)
        for key,value in expected.items(): self.assertEqual(imported.style(0,0)[key],value)
        a.close()
        self.app=App(state_path=self.state, filename=str(path)); self.app.update()
        self.assertEqual(self.app.sheet.style(0,0),expected)
        self.app.add_worksheet()
        self.assertEqual(self.app.sheet.style(0,0),{})

if __name__=='__main__': unittest.main()

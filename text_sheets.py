"""Plain-text worksheet model and Tk editing surface; no external editor dependency."""
import re
import tkinter as tk
from tkinter import ttk
from sheet import Sheet


class TextSheet(Sheet):
    def __init__(self, text=''):
        super().__init__()
        self.text=text
        self.search_text=''

    def dump(self):
        return {'type':'text','text':self.text}


class TextSheets:
    def is_text(self):
        return isinstance(self.sheet,TextSheet)

    def sync_text(self):
        for item in self.worksheets:
            editor=item.get('text_editor')
            if editor is not None:
                text=editor.get('1.0','end-1c')
                if text != item['sheet'].text:
                    item['sheet'].text=text
                    self.dirty=True
                    self.refresh_title()

    def text_modified(self, item):
        editor=item['text_editor']
        if editor.edit_modified(): editor.edit_modified(False)
        text=editor.get('1.0','end-1c')
        if text!=item['sheet'].text:
            item['sheet'].text=text
            self.changed()

    def show_sheet_surface(self):
        if not hasattr(self,'grid_frame'): return
        for frame in self._text_frames:
            frame.pack_forget()
        for widget,options in self._spreadsheet_packs:
            widget.pack_forget()
        if self.is_text():
            item=self.worksheets[self.sheet_index]
            if 'text_editor' not in item:
                frame=ttk.Frame(self)
                editor=tk.Text(frame,wrap='word',undo=True,autoseparators=True,maxundo=-1,
                               font=(self.default_cell_font,self.default_cell_size),padx=8,pady=8)
                scroll=ttk.Scrollbar(frame,command=editor.yview)
                editor.configure(yscrollcommand=scroll.set)
                scroll.pack(side='right',fill='y'); editor.pack(fill='both',expand=True)
                item['text_editor']=editor; item['text_frame']=frame
                self._text_frames.append(frame)
                editor.insert('1.0',self.sheet.text)
                editor.mark_set('insert','1.0'); editor.edit_reset(); editor.edit_modified(False)
                editor.bind('<<Modified>>',lambda e,i=item:self.text_modified(i))
                for sequence,command in [('<Control-s>',self.save),('<Control-o>',self.open),('<Control-n>',self.new),
                                         ('<Control-Shift-S>',lambda:self.save(True)),
                                         ('<Control-f>',self.search_dialog),('<Control-h>',lambda:self.search_dialog(True)),
                                         ('<F3>',self.find_next),('<Control-z>',self.undo),('<Control-y>',self.redo),
                                         ('<Control-Shift-Z>',self.redo),('<Control-a>',self.select_all)]:
                    editor.bind(sequence,lambda e,c=command:self.workbook_shortcut(c))
                # Tk's Text class inserts literal tabs; wrapping does not alter the text.
                editor.bindtags((self._context_key_tag,)+editor.bindtags())
                editor.bind('<Button-3>',self.text_context_menu)
                editor.bind('<Shift-F10>',self.text_context_menu)
            item['text_frame'].pack(fill='both',expand=True,before=self.tabs)
            item['text_editor'].focus_set()
            self.status.configure(text='Plain text — saved with this workbook')
        else:
            for widget,options in self._spreadsheet_packs:
                widget.pack(**options,before=self.tabs)
            self.canvas.focus_set()
        self.update_sheet_menus()

    def update_sheet_menus(self):
        if not hasattr(self,'menubar'): return
        text=self.is_text()
        for label in ('Format','Tools'):
            self.menubar.entryconfigure(label,state='disabled' if text else 'normal')
        for title in ('Edit','Data'):
            menu=self.nametowidget(self.menubar.entrycget(title,'menu'))
            for index in range((menu.index('end') or 0)+1):
                if menu.type(index)!='command': continue
                label=menu.entrycget(index,'label')
                only_grid=(title=='Edit' and label.startswith(('Fill ','Insert ','Delete '))) or (title=='Data' and not label.startswith('Import'))
                if only_grid: menu.entryconfigure(index,state='disabled' if text else 'normal')

    def text_editor(self):
        return self.worksheets[self.sheet_index]['text_editor']

    def select_all(self):
        if self.is_text():
            self.text_editor().tag_add('sel','1.0','end-1c')
            self.text_editor().focus_set()
        else:
            self.select(0,0); rows,cols=self.sheet.extent()
            self.select(max(0,rows-1),max(0,cols-1),True)
        return 'break'

    def text_undo(self, redo=False):
        editor=self.text_editor()
        try:
            editor.edit_redo() if redo else editor.edit_undo()
        except tk.TclError: return 'break'
        self.text_modified(self.worksheets[self.sheet_index])
        return 'break'

    def text_context_menu(self,event):
        menu=self.new_context_menu()
        for label,command in [('Undo',self.undo),('Redo',self.redo),('Cut',lambda:self.clipboard_action('cut')),
                              ('Copy',lambda:self.clipboard_action('copy')),('Paste',lambda:self.clipboard_action('paste')),
                              ('Select All',self.select_all),('Find…',self.search_dialog),
                              ('Replace…',lambda:self.search_dialog(True))]:
            menu.add_command(label=label,command=command)
        self.show_context_menu(menu,event.x_root,event.y_root,event)
        return 'break'

    def new_text_sheet(self):
        self.settle_worksheet()
        names={item['name'].casefold() for item in self.worksheets}
        name='Notes'; number=2
        while name.casefold() in names:
            name=f'Notes ({number})'; number+=1
        index=self.sheet_index+1
        self.worksheets.insert(index,dict(name=name,sheet=TextSheet(),view={}))
        self.rebuild_tabs(); self.select_worksheet(index); self.changed()

    def conversion_reason(self):
        self.settle_worksheet()
        if self.is_text():
            if self.sheet.text: return 'The text sheet contains text (including whitespace).'
        else:
            if self.sheet.cells: return 'The spreadsheet contains values or formulas, including formulas with blank results.'
            if any((self.sheet.styles,self.sheet.col_widths,self.sheet.row_heights,
                    self.sheet.column_decimals,self.sheet.filters,self.sheet.table)):
                return 'The spreadsheet contains formatting, custom dimensions, filters, or a frozen header.'
        # Formulas are local today. Conservatively guard explicit named references too.
        name=self.worksheets[self.sheet_index]['name']
        for item in self.worksheets:
            if item['sheet'] is self.sheet or isinstance(item['sheet'],TextSheet): continue
            for value in item['sheet'].cells.values():
                if value.startswith('=') and re.search(r"(?:'"+re.escape(name)+r"'|\b"+re.escape(name)+r")!",value,re.I):
                    return 'Another worksheet contains a reference to this tab.'
        return ''

    def convert_sheet(self):
        reason=self.conversion_reason()
        if reason:
            self.dialogs.showinfo('Conversion unavailable',reason); return
        item=self.worksheets[self.sheet_index]
        frame=item.pop('text_frame',None)
        item.pop('text_editor',None)
        if frame is not None:
            self._text_frames.remove(frame); frame.destroy()
        self.sheet=self.new_sheet() if self.is_text() else TextSheet()
        item['sheet']=self.sheet; item['view']={}
        self.select_worksheet_after_delete(item)
        self.show_sheet_surface(); self.changed()

    def text_find_next(self):
        editor=self.text_editor(); query=self.sheet.search_text
        if not query: return False
        start=editor.index('sel.last') if editor.tag_ranges('sel') else editor.index('insert')
        found=editor.search(query,start,stopindex='end',nocase=True,exact=True)
        if not found: found=editor.search(query,'1.0',stopindex=start,nocase=True,exact=True)
        if not found: return False
        end=editor.index(f'{found}+{len(query)}c')
        editor.tag_remove('sel','1.0','end'); editor.tag_add('sel',found,end)
        editor.mark_set('insert',end); editor.see(found)
        return True

    def text_replace(self, query, replacement, all_text=False):
        if not query: return 0
        editor=self.text_editor()
        if all_text:
            matches=[]; start='1.0'
            while True:
                pos=editor.search(query,start,stopindex='end',nocase=True,exact=True)
                if not pos: break
                end=editor.index(f'{pos}+{len(query)}c'); matches.append((pos,end)); start=end
        else:
            ranges=editor.tag_ranges('sel')
            matches=[tuple(map(str,ranges))] if ranges and editor.get(*ranges).casefold()==query.casefold() else []
            if not matches:
                self.sheet.search_text=query; self.text_find_next(); return 0
        if matches:
            editor.edit_separator()
            editor.configure(autoseparators=False)
            try:
                for start,end in reversed(matches):
                    editor.delete(start,end); editor.insert(start,replacement)
            finally:
                editor.configure(autoseparators=True)
                editor.edit_separator()
            self.text_modified(self.worksheets[self.sheet_index])
        return len(matches)

    def text_search_dialog(self, replace=False):
        if hasattr(self,'search_window') and self.search_window.winfo_exists(): self.search_window.destroy()
        win=self.search_window=self.dialogs.window('Find and Replace' if replace else 'Find')
        sheet=self.sheet
        query=tk.StringVar(value=sheet.search_text); replacement=tk.StringVar()
        ttk.Label(win,text='Find').grid(row=0,column=0,padx=10,pady=10)
        entry=ttk.Entry(win,textvariable=query,width=32); entry.grid(row=0,column=1)
        note=ttk.Label(win,text='Searches this text sheet, ignoring case.'); note.grid(row=3,column=0,columnspan=3,padx=10,pady=10)
        def find():
            if self.sheet is not sheet: return
            sheet.search_text=query.get()
            note.configure(text='Found.' if self.text_find_next() else 'No matching text.')
        ttk.Button(win,text='Find next',command=find).grid(row=0,column=2,padx=10)
        if replace:
            ttk.Label(win,text='Replace with').grid(row=1,column=0,padx=10,pady=10)
            ttk.Entry(win,textvariable=replacement).grid(row=1,column=1)
            def replace_matches(all_text):
                if self.sheet is sheet:
                    count=self.text_replace(query.get(),replacement.get(),all_text)
                    note.configure(text=f'Replaced {count} occurrences.')
            ttk.Button(win,text='Replace',command=lambda:replace_matches(False)).grid(row=1,column=2)
            ttk.Button(win,text='Replace all',command=lambda:replace_matches(True)).grid(row=2,column=2,pady=10)
        entry.bind('<Return>',lambda e:find()); win.bind('<Escape>',lambda e:win.destroy())
        entry.focus_set(); entry.select_range(0,'end')

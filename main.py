"""Quick-Sheet — launch with python main.py."""
import csv
import json
import io
import sys
import subprocess
from session_storage import Store
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font, simpledialog, colorchooser
from app_info import APP_NAME, VERSION, WINDOW_CLASS, default_state_path
from sheet import Sheet, address, coordinates
from text_sheets import TextSheet, TextSheets
from formulas import translate
from fileio import read_sheet, write_sheet, read_workbook, write_workbook, validate_workbook
from dialogs import Dialogs, SizeDialog, SearchableFontSelector, Tooltip
from context_menu import ContextMenu
from native_menu_focus import NativeMenuFocus
from selection_drag import SelectionDrag
import re


class App(TextSheets, tk.Tk):
    W, H, GUTTER = 125, 28, 52
    HEADER_BG = '#dce4ed'
    DROPDOWN_WIDTH = 24

    @property
    def sheet(self):
        return self._sheet

    @sheet.setter
    def sheet(self, sheet):
        self._sheet = sheet

    def __init__(self, state_path=None, filename=None, new_window=False):
        if sys.platform=='win32':
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('QuickSheet.Desktop')
        self.state_path = Path(state_path) if state_path else default_state_path()
        self.store = Store(self.state_path)
        self.read_preferences()
        super().__init__(baseName='quick-sheet', className=WINDOW_CLASS)
        self.withdraw()
        self.dialogs=Dialogs(self)
        icon_path=Path(__file__).resolve().parent/'assets'/'Quick-Sheet.png'
        if icon_path.exists():
            self.app_icon=tk.PhotoImage(master=self,file=str(icon_path))
            self.iconphoto(True,self.app_icon)
        if sys.platform=='win32':
            ico_path=str(Path(__file__).resolve().parent/'assets'/'Quick-Sheet.ico')
            self.iconbitmap(default=ico_path)
            self.iconbitmap(ico_path)
        self.geometry('1100x720')
        self.minsize(650, 400)
        self.sheet = Sheet()
        self.worksheets = [dict(name="Sheet1", sheet=self.sheet, view={})]
        self.sheet_index = 0
        self.path = None
        self.dirty = False
        self._selection_visible = True
        self.active = (0, 0)
        self.anchor = (0, 0)
        self._keyboard_end = None
        self.top = self.left = 0
        self.editor = None
        self.resize_state = None
        self._header_axis=None
        self.undo_stack = []
        self.redo_stack = []
        self.sheet = self.new_sheet()
        self.worksheets[0]['sheet'] = self.sheet
        self.internal_clipboard = None
        self.search_text = ''
        self.table_var = tk.BooleanVar()
        typography = ttk.Frame(self, padding=(10, 2, 10, 4))
        typography.pack(fill='x')
        self.font_families = sorted(set(font.families(self)),key=str.casefold)
        self.selection_font = tk.StringVar(value=self.sheet.cell_font)
        self.selection_size = tk.StringVar(value=str(self.sheet.cell_size))
        self.font_control = SearchableFontSelector(typography,textvariable=self.selection_font,
                                                   values=self.font_families,width=20)
        self.font_control.pack(side='left',padx=(0,6))
        self.selection_font.trace_add('write',lambda *args:self.font_control.configure(
            values=[f for f in self.font_families if self.selection_font.get().casefold() in f.casefold()]))
        self.font_control.bind('<<ComboboxSelected>>',self.apply_cell_font)
        self.font_control.bind('<Return>',self.apply_cell_font,add='+')
        self.font_size_control = ttk.Combobox(typography,textvariable=self.selection_size,width=5,
            values=(8,9,10,11,12,14,16,18,20,24,28,32,36,48,72))
        self.font_size_control.pack(side='left',padx=(0,8))
        self.font_size_control.bind('<<ComboboxSelected>>',self.apply_cell_size)
        self.font_size_control.bind('<Return>',self.apply_cell_size)
        self.font_size_control.bind('<FocusOut>',lambda event:self.apply_cell_size(event,quiet=True))
        self.emphasis_vars = {}
        self.emphasis_buttons = {}
        for key,label in [('bold','B'),('italic','I'),('underline','U')]:
            variable = self.emphasis_vars[key] = tk.BooleanVar()
            button = ttk.Checkbutton(typography,text=label,variable=variable,
                style=key.title()+'.Toolbutton',width=2,
                command=lambda k=key:self.apply_style(**{k:self.emphasis_vars[k].get()}))
            button.pack(side='left',padx=1)
            self.emphasis_buttons[key] = button
        self.color_icons = {}
        patterns = {
            'foreground': [
                '      ##      ', '     ####     ', '    ##  ##    ',
                '   ##    ##   ', '   ########   ', '  ##      ##  ',
                ' ##        ## '],
            'background': [
                '     ##       ', '    #  #      ', '   #   ##     ',
                '  #   #..#    ', ' #   #....#   ', '  # #......#  ',
                '   #......#   ', '    #....#  # ', '     #..#  ###',
                '      ##    # ']}
        for key,pattern in patterns.items():
            icon = tk.PhotoImage(master=self,width=26,height=22)
            for y,row in enumerate(pattern):
                for x,pixel in enumerate(row):
                    if pixel != ' ':
                        icon.put('#344054' if pixel=='#' else '#dce4ed',
                                 to=(x+2,2+y*(2 if key=='foreground' else 1),
                                     x+3,2+(y+1)*(2 if key=='foreground' else 1)))
            for y in range(3):
                for x in range(5-2*y): icon.put('#344054',to=(21+y+x,9+y))
            icon.put('#667085',to=(1,17,19,22))
            self.color_icons[key] = icon
        self.text_color_button = ttk.Button(typography,image=self.color_icons['foreground'],
                                            command=lambda:self.cell_color('foreground'))
        self.text_color_button.pack(side='left',padx=(5,2))
        self.fill_color_button = ttk.Button(typography,image=self.color_icons['background'],
                                            command=lambda:self.cell_color('background'))
        self.fill_color_button.pack(side='left',padx=2)
        Tooltip(self.text_color_button,'Text color')
        Tooltip(self.fill_color_button,'Fill color')
        formatting = typography
        ttk.Label(formatting, text='Align').pack(side='left')
        self.alignment_buttons={}
        self.alignment_icons={}
        for alignment in ('left','center','right'):
            icon=tk.PhotoImage(master=self,width=20,height=18)
            for y,length in zip((2,6,10,14),(18,12,18,12)):
                x={'left':1,'center':(20-length)//2,'right':19-length}[alignment]
                icon.put('#344054',to=(x,y,x+length,y+2))
            self.alignment_icons[alignment]=icon
            button=ttk.Button(formatting,image=icon,width=3,
                              command=lambda value=alignment:self.align_cells(value))
            button.pack(side='left',padx=2)
            self.alignment_buttons[alignment]=button
        ttk.Label(formatting, text='Format').pack(side='left',padx=(6,0))
        self.fmt = ttk.Combobox(formatting, values=['General', 'Text', 'Decimal', 'Currency', 'Percentage', 'Date', 'Date/time'], state='readonly', width=12)
        self.fmt.set('General')
        self.fmt.pack(side='left', padx=6)
        self.fmt.bind('<<ComboboxSelected>>', lambda e: self.format_cells())
        ttk.Label(formatting, text='Decimals').pack(side='left')
        self._updating_decimals=False
        self._decimal_dirty=False
        self._decimal_after=None
        self.dec = tk.IntVar(value=0)
        self.dec.trace_add('write',self.schedule_decimals)
        self.decimal_control=ttk.Spinbox(formatting,from_=0,to=10,textvariable=self.dec,width=3,command=self.format_decimals)
        self.decimal_control.pack(side='left',padx=6)
        self.decimal_control.bind('<Return>',self.format_decimals)
        self.decimal_control.bind('<FocusOut>',self.format_decimals)
        ttk.Button(formatting, text='Σ', width=3, command=lambda:self.sum_above(*self.active)).pack(side='left', padx=10)
        ttk.Button(formatting, text='Clear Sheet', command=self.clear_sheet).pack(side='right')
        formula = ttk.Frame(self, padding=(10, 0, 10, 8))
        formula.pack(fill='x')
        self.cell_label = ttk.Label(formula, width=8)
        self.cell_label.pack(side='left')
        functions=ttk.Menubutton(formula,text='Functions')
        self.function_menu=tk.Menu(functions,tearoff=False)
        for label in ('Auto Sum','Sum','Average','Min','Max','Count','CountA','ABS','Today','Now'):
            self.function_menu.add_command(label=label,command=lambda n=label.upper().replace(' ',''):self.insert_function(n))
        functions.configure(menu=self.function_menu)
        functions.pack(side='left',padx=(0,8))
        self.formula = ttk.Entry(formula)
        self.formula.pack(side='left', fill='x', expand=True)
        self.formula.bind('<Return>', self.formula_commit)
        self.formula.bind('<KP_Enter>', self.formula_commit)
        self.formula.bind('<Button-3>',self.formula_context_menu)
        self.formula.bind('<Shift-F10>',self.formula_context_menu)
        frame = ttk.Frame(self)
        frame.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(frame, background='white', highlightthickness=0, takefocus=True)
        self.canvas.grid(row=0, column=0, sticky='nsew')
        self.vscroll = ttk.Scrollbar(frame, orient='vertical', command=self.scroll_y)
        self.vscroll.grid(row=0, column=1, sticky='ns')
        self.hscroll = ttk.Scrollbar(frame, orient='horizontal', command=self.scroll_x)
        self.hscroll.grid(row=1, column=0, sticky='ew')
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.grid_frame=frame
        self._spreadsheet_packs=[(widget,widget.pack_info()) for widget in (typography,formatting,formula,frame)]
        self._text_frames=[]
        self.tabs = ttk.Notebook(self, height=28)
        self.tabs.pack(fill='x')
        self.tabs.bind('<<NotebookTabChanged>>', self.tab_selected)
        self.tabs.bind('<Double-Button-1>', lambda e: self.rename_worksheet())
        self.tabs.bind('<Button-3>', self.worksheet_menu)
        self.tabs.bind('<ButtonPress-1>', self.tab_press)
        self.tabs.bind('<B1-Motion>', self.tab_motion)
        self.tabs.bind('<Leave>', lambda e: self._tab_marker.place_forget())
        self.tabs.bind('<ButtonRelease-1>', self.tab_release)
        self._tab_drag = None
        self._tab_marker = tk.Frame(self, background='#0067d9', borderwidth=0)
        self.rebuild_tabs()
        self.status = ttk.Label(self, padding=8)
        self.status.pack(fill='x')
        self.selection_drag=SelectionDrag(self)
        self.canvas.bind('<Configure>', lambda e: self.draw())
        self.canvas.bind('<Button-1>', self.click)
        self.canvas.bind('<B1-Motion>', self.drag)
        self.canvas.bind('<ButtonRelease-1>',self.release_pointer)
        self.canvas.bind('<Escape>',self.selection_drag.cancel)
        self.canvas.bind('<Motion>',self.resize_cursor)
        self.canvas.bind('<Double-1>', self.double_click)
        self.canvas.bind('<Key>', self.key)
        self.canvas.bind('<MouseWheel>', lambda e: self.scroll_y('scroll', -int(e.delta/120), 'units'))
        self.canvas.bind('<Button-4>', lambda e: self.scroll_y('scroll', -1, 'units'))
        self.canvas.bind('<Button-5>', lambda e: self.scroll_y('scroll', 1, 'units'))
        for shortcut, command in [('s', self.save), ('o', self.open), ('n', self.new), ('z', self.undo), ('y', self.redo)]:
            self.bind('<Control-'+shortcut+'>', lambda e, c=command: self.workbook_shortcut(c))
        self.canvas.bind('<Control-c>', self.copy)
        self.canvas.bind('<Control-x>', self.cut)
        self.canvas.bind('<Control-v>', self.paste)
        self.canvas.bind('<Control-d>', lambda e: self.fill(False))
        self.canvas.bind('<Control-r>', lambda e: self.fill(True))
        self.canvas.bind('<Button-3>', self.context_menu)
        self.canvas.bind('<Shift-F10>', self.context_menu)
        self.bind('<Control-f>', lambda e: self.workbook_shortcut(self.search_dialog))
        self.bind('<Control-h>', lambda e: self.workbook_shortcut(lambda: self.search_dialog(True)))
        self.bind('<F3>', lambda e: self.workbook_shortcut(self.find_next))
        self.bind('<Control-Shift-S>', lambda e: self.workbook_shortcut(lambda: self.save(True)))
        self._context_menu = None
        self._context_event = None
        self.bind('<ButtonPress>', self.dismiss_context_click, add='+')
        self.bind('<Unmap>', self.context_unmapped, add='+')
        self.bind('<FocusOut>', self.context_focus_out, add='+')
        self.bind('<Configure>', self.context_configured, add='+')
        self._context_key_tag = 'ContextMenuKeys' + str(id(self))
        self.bind_class(self._context_key_tag, '<KeyPress>', self.context_key)
        for widget in (self.canvas, self.formula):
            widget.bindtags((self._context_key_tag,) + widget.bindtags())
        self.build_menus()
        self.native_menu_focus=NativeMenuFocus(self)
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.apply_fonts()
        self.select(0,0)
        self._preferences_timer = self.after(1000, self.poll_preferences)
        self.enable_file_drops()
        self.refresh_title()
        self.canvas.focus_set()
        if filename is not None:
            self.after_idle(lambda: self.open_path(str(Path(filename).resolve())))
        self._clock_timer = self.after(30000,self.recalculate_clock)
        self.deiconify()

    def workbook_shortcut(self, command):
        command()
        return 'break'

    VIEW_FIELDS = ('active', 'anchor', 'top', 'left', '_keyboard_end',
                   'undo_stack', 'redo_stack')

    def store_worksheet(self):
        self.sync_text()
        item = self.worksheets[self.sheet_index]
        item['sheet'] = self.sheet
        item['view'] = {key: getattr(self, key) for key in self.VIEW_FIELDS}

    def settle_worksheet(self):
        if self.is_text():
            self.hide_context_menu()
            self.store_worksheet()
            return
        self.hide_context_menu()
        self.selection_drag.cancel()
        self.finish_resize()
        self.format_decimals()
        self.finish_edit()
        if self.focus_get() == self.formula and self.formula.get() != self.sheet.raw(*self.active):
            self.formula_commit()
        self.store_worksheet()

    def rebuild_tabs(self):
        self._tab_marker.place_forget()
        self._tab_drag = None
        for tab in self.tabs.tabs():
            widget = self.nametowidget(tab)
            self.tabs.forget(tab)
            widget.destroy()
        for item in self.worksheets:
            self.tabs.add(ttk.Frame(self.tabs), text=item['name'])
        self.tabs.add(ttk.Frame(self.tabs), text='+')
        self.tabs.select(self.sheet_index)

    def tab_selected(self, event=None):
        index = self.tabs.index('current')
        if index == len(self.worksheets):
            self.add_worksheet()
        elif index != self.sheet_index:
            self.select_worksheet(index)

    def select_worksheet(self, index):
        self.settle_worksheet()
        self.sheet_index = index
        item = self.worksheets[index]
        self.sheet = item['sheet']
        view = item['view']
        defaults = dict(active=(0,0), anchor=(0,0), top=0, left=0,
                        _keyboard_end=None, undo_stack=[], redo_stack=[])
        for key in self.VIEW_FIELDS:
            value=view.get(key, defaults[key])
            setattr(self, key, tuple(value) if key in ('active','anchor') else value)
        self.table_var.set(self.sheet.table)
        self._header_axis = None
        self.apply_fonts()
        self.refresh_selection()
        self.draw()
        self.tabs.select(index)
        if hasattr(self,'search_window') and self.search_window.winfo_exists(): self.search_window.destroy()
        self.show_sheet_surface()

    def unique_sheet_name(self, base='Sheet'):
        names = {item['name'].casefold() for item in self.worksheets}
        number = 1
        while (name := f'{base}{number}').casefold() in names:
            number += 1
        return name

    def add_worksheet(self, duplicate=False):
        self.settle_worksheet()
        sheet = self.sheet_from_data(json.loads(json.dumps(self.sheet.dump()))) if duplicate else self.new_sheet()
        base=self.worksheets[self.sheet_index]['name']
        name = self.unique_sheet_name(base[:22] + ' Copy ' if duplicate else 'Sheet')
        index = self.sheet_index + 1
        self.worksheets.insert(index, dict(name=name, sheet=sheet, view={}))
        self.rebuild_tabs()
        self.select_worksheet(index)
        self.changed()

    def rename_worksheet(self):
        current = self.worksheets[self.sheet_index]
        name = simpledialog.askstring('Rename worksheet', 'Worksheet name:',
                                      initialvalue=current['name'], parent=self)
        if name is None: return
        name = name.strip()
        if not name or len(name)>31 or any(c in name for c in '[]:*?/\\') or any(
                i != self.sheet_index and item['name'].casefold()==name.casefold()
                for i,item in enumerate(self.worksheets)):
            self.dialogs.showerror('Invalid name', 'Use a unique name of 1–31 characters without []:*?/\\.')
            return
        if name == current['name']: return
        current['name'] = name
        self.rebuild_tabs()
        self.changed()

    def delete_worksheet(self):
        if len(self.worksheets)==1: return
        name=self.worksheets[self.sheet_index]['name']
        if not self.dialogs.askyesno('Delete worksheet', f'Delete "{name}"? This cannot be undone.'): return
        self.settle_worksheet()
        removed=self.worksheets.pop(self.sheet_index)
        if 'text_frame' in removed:
            self._text_frames.remove(removed['text_frame'])
            removed['text_frame'].destroy()
        self.sheet_index = min(self.sheet_index, len(self.worksheets)-1)
        # Switch without storing the deleted sheet into its neighbor.
        item=self.worksheets[self.sheet_index]
        self.sheet=item['sheet']
        self.select_worksheet_after_delete(item)
        self.rebuild_tabs()
        self.changed()

    def select_worksheet_after_delete(self, item):
        self._header_axis=None
        view=item['view']
        for key,default in dict(active=(0,0),anchor=(0,0),top=0,left=0,
                                _keyboard_end=None,undo_stack=[],redo_stack=[]).items():
            value=view.get(key,default)
            setattr(self,key,tuple(value) if key in ('active','anchor') else value)
        self.table_var.set(self.sheet.table)
        self.apply_fonts()
        self.refresh_selection()
        self.draw()
        self.show_sheet_surface()

    def worksheet_menu(self, event):
        try: index=self.tabs.index('@%s,%s' % (event.x,event.y))
        except tk.TclError: return
        if index==len(self.worksheets): return
        self.select_worksheet(index)
        menu=tk.Menu(self,tearoff=False)
        menu.add_command(label='New worksheet',command=self.add_worksheet)
        menu.add_command(label='New Text Sheet',command=self.new_text_sheet)
        reason=self.conversion_reason()
        menu.add_command(label='Convert to Spreadsheet' if self.is_text() else 'Convert to Text Sheet',
                         command=self.convert_sheet,state='disabled' if reason else 'normal')
        if reason: menu.add_command(label='Conversion unavailable: '+reason,state='disabled')
        menu.add_command(label='Rename…',command=self.rename_worksheet)
        menu.add_command(label='Duplicate',command=lambda:self.add_worksheet(True))
        menu.add_command(label='Delete',command=self.delete_worksheet,
                         state='normal' if len(self.worksheets)>1 else 'disabled')
        try: menu.tk_popup(event.x_root,event.y_root)
        finally: menu.grab_release()

    def tab_at(self, x, y):
        try: return self.tabs.index('@%s,%s' % (x,y))
        except tk.TclError: return None

    def tab_press(self, event):
        self._tab_marker.place_forget()
        self._tab_drag = self.tab_at(event.x, event.y)

    def tab_target(self, event):
        source = self._tab_drag
        if source is None or source >= len(self.worksheets): return None
        target = self.tab_at(event.x, event.y)
        if target is None: return None
        target = min(target, len(self.worksheets)-1)
        return target if target != source else None

    def tab_motion(self, event):
        target = self.tab_target(event)
        if target is None:
            self._tab_marker.place_forget()
            return
        # Removing the source shifts later tabs left. Mark the boundary
        # after the target when moving right, before it when moving left.
        boundary = target + int(target > self._tab_drag)
        # ttk.Notebook has no tab bounding boxes. Find the boundary using
        # the theme's hit testing, including the + tab at the far end.
        left, right = 0, self.tabs.winfo_width()
        height = self.tabs.nametowidget(self.tabs.select()).winfo_y()
        y = height // 2
        while left < right:
            mid = (left + right) // 2
            index = self.tab_at(mid, y)
            if index is not None and index < boundary:
                left = mid + 1
            else:
                right = mid
        self._tab_marker.place(in_=self.tabs, x=max(0,left-2), y=0,
                               width=4, height=height)
        self._tab_marker.lift()

    def tab_release(self, event):
        source=self._tab_drag
        target=self.tab_target(event)
        self._tab_marker.place_forget()
        self._tab_drag=None
        if target is None: return
        self.settle_worksheet()
        selected=self.worksheets[self.sheet_index]
        self.worksheets.insert(target,self.worksheets.pop(source))
        self.sheet_index=self.worksheets.index(selected)
        self.rebuild_tabs()
        self.changed()

    def workbook_data(self):
        self.store_worksheet()
        mixed=any(isinstance(item['sheet'],TextSheet) for item in self.worksheets)
        return {'format':'quick-sheet-workbook', 'version':2 if mixed else 1, 'active':self.sheet_index,
                'worksheets':[dict(name=item['name'],sheet=item['sheet'].dump(),
                                   **({'type':'text' if isinstance(item['sheet'],TextSheet) else 'spreadsheet'} if mixed else {}))
                              for item in self.worksheets]}

    def load_workbook(self, data, path=None):
        data=validate_workbook(data)
        items=[dict(name=item['name'],sheet=self.sheet_from_data(item['sheet']),view={})
               for item in data['worksheets']]
        index=data['active']
        self.load(items[index]['sheet'],path)
        for frame in self._text_frames: frame.destroy()
        self._text_frames=[]
        self.worksheets=items
        self.sheet_index=index
        self.rebuild_tabs()
        self.show_sheet_surface()

    def recalculate_clock(self):
        self.draw()
        self._clock_timer = self.after(30000,self.recalculate_clock)

    def build_menus(self):
        self.menubar = tk.Menu(self)
        self.config(menu=self.menubar)
        groups = [
            ('File', [('New', self.new, 'Ctrl+N'), ('Open…', self.open, 'Ctrl+O'),
                      ('Save', self.save, 'Ctrl+S'), ('Save As…', lambda: self.save(True), 'Ctrl+Shift+S'),
                      None, ('Exit', self.close, '')]),
            ('Edit', [('Undo', self.undo, 'Ctrl+Z'), ('Redo', self.redo, 'Ctrl+Y'), None,
                      ('Cut', lambda: self.clipboard_action('cut'), 'Ctrl+X'),
                      ('Copy', lambda: self.clipboard_action('copy'), 'Ctrl+C'),
                      ('Paste', lambda: self.clipboard_action('paste'), 'Ctrl+V'),
                      ('Select All', self.select_all, 'Ctrl+A'), None,
                      ('Fill down', self.fill, 'Ctrl+D'), ('Fill right', lambda: self.fill(True), 'Ctrl+R'),
                      ('Insert rows', lambda: self.structure(0), ''), ('Delete rows', lambda: self.structure(0,True), ''),
                      ('Insert columns', lambda: self.structure(1), ''), ('Delete columns', lambda: self.structure(1,True), '')]),
            ('Search', [('Find…', self.search_dialog, 'Ctrl+F'), ('Find next', self.find_next, 'F3'),
                        ('Find and Replace…', lambda: self.search_dialog(True), 'Ctrl+H')]),
            ('Format', [('Cell Style', self.style_dialog, ''), ('Cell Size', self.size_dialog, '')]),
            ('Data', [('Import CSV/TSV…', self.import_csv, ''), ('Export CSV…', self.export, ''), ('Import TSV…', lambda:self.import_delimited('.tsv'), ''), None,
                      ('Sort A–Z', lambda: self.sort_column(self.active[1]), ''),
                      ('Sort Z–A', lambda: self.sort_column(self.active[1], True), ''),
                      ('Sort numbers ascending', lambda: self.sort_column(self.active[1], numeric=True), ''),
                      ('Sort numbers descending', lambda: self.sort_column(self.active[1], True, True), ''),
                      ('Clear filters', self.clear_filters, '')])]
        for title, items in groups:
            menu = tk.Menu(self.menubar, tearoff=False)
            self.menubar.add_cascade(label=title, menu=menu)
            for item in items:
                if item is None: menu.add_separator()
                else: menu.add_command(label=item[0], command=item[1], accelerator=item[2])
            if title == 'File':
                self.file_menu = menu
                self.recent_menu = tk.Menu(menu, tearoff=False)
                menu.insert_cascade('Exit', label='Recent Files', menu=self.recent_menu)
                menu.insert_separator('Exit')
                menu.configure(postcommand=self.update_recent_menu)
                self.update_recent_menu()
            if title == 'Edit':
                menu.add_separator()
                menu.add_command(label='Settings…', command=self.settings)
        tools = tk.Menu(self.menubar, tearoff=False)
        tools.add_checkbutton(label='Freeze First Row', variable=self.table_var,
                              command=self.table_toggle)
        self.menubar.add_cascade(label='Tools', menu=tools)
        worksheets_menu=tk.Menu(self.menubar,tearoff=False)
        self.menubar.add_cascade(label='Worksheets',menu=worksheets_menu)
        def populate_worksheets():
            worksheets_menu.delete(0,'end')
            worksheets_menu.add_command(label='New worksheet',command=self.add_worksheet)
            worksheets_menu.add_command(label='New Text Sheet',command=self.new_text_sheet)
            worksheets_menu.add_command(label='Rename…',command=self.rename_worksheet)
            worksheets_menu.add_command(label='Duplicate',command=lambda:self.add_worksheet(True))
            worksheets_menu.add_command(label='Delete',command=self.delete_worksheet,
                                        state='normal' if len(self.worksheets)>1 else 'disabled')
            worksheets_menu.add_separator()
            for index,item in enumerate(self.worksheets):
                worksheets_menu.add_command(label=item['name'],command=lambda i=index:self.select_worksheet(i))
        worksheets_menu.configure(postcommand=populate_worksheets)
        help_menu = tk.Menu(self.menubar, tearoff=False)
        help_menu.add_command(label='About Quick-Sheet', command=self.about)
        self.menubar.add_cascade(label='Help', menu=help_menu)

    def about(self):
        win = self.dialogs.window('About Quick-Sheet')
        ttk.Label(win, image=self.app_icon).pack(padx=24, pady=(20, 8))
        ttk.Label(win, text=APP_NAME, font=('TkDefaultFont', 16, 'bold')).pack(padx=24)
        ttk.Label(win, text=f'Version {VERSION}').pack(padx=24, pady=8)
        ttk.Button(win, text='Close', command=win.destroy).pack(pady=(8, 20))

    def clipboard_action(self, action):
        widget = self.focus_get()
        if isinstance(widget, (tk.Entry, ttk.Entry, tk.Text, ttk.Combobox, ttk.Spinbox)):
            widget.event_generate({'cut':'<<Cut>>', 'copy':'<<Copy>>', 'paste':'<<Paste>>'}[action])
        elif self.is_text():
            self.text_editor().event_generate({'cut':'<<Cut>>','copy':'<<Copy>>','paste':'<<Paste>>'}[action])
        else:
            getattr(self, action)()

    def hide_context_menu(self):
        if self._context_menu is not None:
            self._context_menu.hide()

    def new_context_menu(self):
        if self._context_menu is not None:
            self._context_menu.destroy()
        self._context_menu = ContextMenu(self)
        return self._context_menu

    def show_context_menu(self, menu, x, y, event):
        # Widget bindings run before the window binding for the opening click.
        self._context_event = (getattr(event, 'serial', None), getattr(event, 'time', None))
        menu.show(x, y)

    def dismiss_context_click(self, event):
        if (event.serial, event.time) == self._context_event:
            return
        widget = event.widget
        while widget is not None:
            if widget is self._context_menu:
                return
            widget = getattr(widget, 'master', None)
        self.hide_context_menu()

    def context_focus_out(self, event):
        # GNOME may minimize without unmapping Tk's XWayland window.
        # Defer until focus has settled so moves within the main window are safe.
        self.after_idle(self.dismiss_context_if_unfocused)

    def dismiss_context_if_unfocused(self):
        focused = str(self.tk.call('focus','-displayof',self._w))
        if not focused or self.tk.call('winfo','toplevel',focused) != self._w:
            self.hide_context_menu()
            self.selection_drag.cancel()

    def context_unmapped(self, event):
        if event.widget is self:
            self.hide_context_menu()
            self.selection_drag.cancel()

    def context_configured(self, event):
        if event.widget is self:
            self.hide_context_menu()
            self.selection_drag.cancel()

    def context_key(self, event):
        if self.selection_drag.state is not None:
            self.selection_drag.cancel()
            if event.keysym=='Escape': return 'break'
        if self._context_menu is not None:
            return self._context_menu.handle_key(event)

    def context_menu(self, e):
        self.selection_drag.cancel()
        self.finish_edit()
        header=None
        target=self.active
        if getattr(e,'num',None)==3:
            if e.y<self.H and e.x>=self.GUTTER:
                header=1; self.select_header(1,self.column_at(e.x))
            elif e.x<self.GUTTER and e.y>=self.H:
                row=self.row_at(e.y)
                if row is not None: header=0; self.select_header(0,row)
            else:
                pos=self.hit(e)
                if pos:
                    target=pos
                    a,b,d,f=self.bounds()
                    if not (a<=pos[0]<=d and b<=pos[1]<=f): self.select(*pos)
            x,y=e.x_root,e.y_root
        else: x,y=self.canvas.winfo_rootx()+self.GUTTER,self.canvas.winfo_rooty()+self.H
        self.canvas.focus_set()
        menu=self.new_context_menu()
        if header is not None:
            labels=('Insert rows above','Insert rows below','Delete rows') if header==0 else ('Insert columns left','Insert columns right','Delete columns')
            if header==1:
                menu.add_command(label='AutoFit Column Width',command=self.autofit_columns)
            menu.add_command(label=labels[0],command=lambda:self.structure(header))
            menu.add_command(label=labels[1],command=lambda:self.structure(header,after=True))
            menu.add_command(label=labels[2],command=lambda:self.structure(header,delete=True))
        else:
            for label,command,shortcut in [('Cut',self.cut,'Ctrl+X'),('Copy',self.copy,'Ctrl+C'),('Paste',self.paste,'Ctrl+V')]:
                menu.add_command(label=label,command=command,accelerator=shortcut)
            menu.add_separator()
            menu.add_command(label='Sum',command=lambda:self.sum_above(*target))
        if self._header_axis==0 and self.bounds()[0]==self.bounds()[2]==0:
            menu.add_separator()
            menu.add_command(label='Unfreeze First Row' if self.sheet.table else 'Freeze First Row',
                             command=self.toggle_first_row)
        self.show_context_menu(menu,x,y,e)
        return 'break'

    def select_header(self,axis,index,extend=False,preserve=True):
        a,b,d,f=self.bounds()
        preserve=preserve and self._header_axis in (None,axis)
        if axis==0:
            start,end=(min(self.anchor[0],index),max(self.anchor[0],index)) if extend else ((a,d) if preserve and a<=index<=d else (index,index))
            self.select(start,0); self.select(end,max(25,self.sheet.extent()[1]-1),True)
        else:
            start,end=(min(self.anchor[1],index),max(self.anchor[1],index)) if extend else ((b,f) if preserve and b<=index<=f else (index,index))
            self.select(0,start); self.select(self.last_working_row(),end,True)
        self._header_axis=axis

    def checkpoint(self):
        self.undo_stack.append(json.dumps(self.sheet.dump()))
        self.undo_stack = self.undo_stack[-100:]
        self.redo_stack.clear()

    def refresh_title(self):
        self.title(('• ' if self.dirty else '')+(self.path or 'Untitled')+' — Quick-Sheet')

    def changed(self):
        self.dirty=True
        self.refresh_title()
        self.draw()

    def undo(self):
        if self.is_text(): return self.text_undo()
        self.selection_drag.cancel()
        if self.undo_stack:
            self.redo_stack.append(json.dumps(self.sheet.dump()))
            self.sheet = Sheet.from_data(json.loads(self.undo_stack.pop()))
            self.table_var.set(self.sheet.table)
            self.apply_fonts()
            self.update_format_controls()
            self.changed()

    def redo(self):
        if self.is_text(): return self.text_undo(True)
        self.selection_drag.cancel()
        if self.redo_stack:
            self.undo_stack.append(json.dumps(self.sheet.dump()))
            self.sheet = Sheet.from_data(json.loads(self.redo_stack.pop()))
            self.table_var.set(self.sheet.table)
            self.apply_fonts()
            self.update_format_controls()
            self.changed()

    def bounds(self):
        r,c = self._keyboard_end or self.active
        a,b = self.anchor
        return min(r,a), min(c,b), max(r,a), max(c,b)

    def last_working_row(self):
        return max(199, self.sheet.extent()[0]-1)

    def rows(self, top=None):
        count = max(200, self.sheet.extent()[0]+50, self.active[0]+30)
        result = []
        for r in range(1 if self.sheet.table else 0, count):
            if all(self.sheet.display(r,int(c)) == v for c,v in self.sheet.filters.items()): result.append(r)
        return ([0] if self.sheet.table else []) + result[self.top if top is None else top:]

    def column_width(self,c):
        return max(35,int(self.sheet.col_widths.get(str(c),self.W)))

    def row_height(self,r):
        return max(20,int(self.sheet.row_heights.get(str(r),getattr(self,'_automatic_row_heights',{}).get(r,self.H))))

    def cell_rect(self,r,c):
        x=self.GUTTER+sum(self.column_width(j) for j in range(self.left,c))
        y=self.H+sum(self.row_height(j) for j in self.visible_rows[:self.visible_rows.index(r)])
        return x,y,self.column_width(c),self.row_height(r)

    def column_at(self,x):
        edge=self.GUTTER
        for c in range(self.left,self.left+1000):
            edge+=self.column_width(c)
            if x<edge: return c
        return self.left

    def draw(self):
        if self.is_text(): return
        if not hasattr(self,'canvas'): return
        cv=self.canvas; cv.delete('all')
        width,height=cv.winfo_width(),cv.winfo_height()
        fonts = {}
        self._automatic_row_heights = {}
        for cell,style in self.sheet.styles.items():
            if any(k in style for k in ('font_family','font_size','bold','italic','underline')):
                key = self.cell_font_key(style)
                if key not in fonts: fonts[key] = self.make_cell_font(style)
                row = coordinates(cell)[0]
                self._automatic_row_heights[row] = max(self._automatic_row_heights.get(row,self.H),
                                                        fonts[key].metrics('linespace')+10)
        self.visible_rows=[]
        y=self.H
        for r in self.rows():
            if y>=height and self.visible_rows: break
            self.visible_rows.append(r); y+=self.row_height(r)
        r1,c1,r2,c2=self.bounds()
        x=self.GUTTER; c=self.left
        while x<max(width,self.GUTTER+1):
            w=self.column_width(c)
            cv.create_rectangle(x,0,x+w,self.H,fill=self.HEADER_BG,outline='#ccd5df')
            cv.create_text(x+8,self.H/2,text=address(0,c)[:-1],anchor='w',font=self.menu_font)
            y=self.H
            for r in self.visible_rows:
                h=self.row_height(r)
                st=self.sheet.styles.get(address(r,c),{})
                selected=self._selection_visible and r1<=r<=r2 and c1<=c<=c2
                frozen=self.sheet.table and r==0
                bg='#deebff' if selected else st.get('background','#eef3f8' if frozen else 'white')
                cv.create_rectangle(x,y,x+w,y+h,fill=bg,outline='#e1e6ec')
                key=self.cell_font_key(st)
                if key not in fonts: fonts[key]=self.make_cell_font(st)
                text=self.sheet.display(r,c)
                if frozen: text=text or address(0,c)[:-1]
                available=w-14-(self.DROPDOWN_WIDTH if frozen else 0)
                while fonts[key].measure(text)>available and len(text)>1: text=text[:-2]+'…'
                alignment=st.get('alignment','left')
                tx,anchor={'left':(x+7,'w'),'center':(x+available/2+7,'center'),'right':(x+available+7,'e')}.get(alignment,(x+7,'w'))
                cv.create_text(tx,y+h/2,text=text,anchor=anchor,font=fonts[key],fill=st.get('foreground','#192c3b'))
                if frozen:
                    ax=x+w-self.DROPDOWN_WIDTH/2; ay=y+h/2
                    cv.create_line(x+w-self.DROPDOWN_WIDTH,y+5,x+w-self.DROPDOWN_WIDTH,y+h-5,fill='#ccd5df')
                    cv.create_polygon(ax-4,ay-2,ax+4,ay-2,ax,ay+3,fill='#192c3b',tags=('header_dropdown',f'dropdown_{c}'))
                if self._selection_visible and (r,c)==self.active: cv.create_rectangle(x+1,y+1,x+w-1,y+h-1,outline='#2563eb',width=2)
                y+=h
            x+=w; c+=1
        self.render_fonts=fonts
        cv.create_rectangle(0,0,self.GUTTER,self.H,fill=self.HEADER_BG,outline='#ccd5df')
        y=self.H
        for r in self.visible_rows:
            h=self.row_height(r)
            cv.create_rectangle(0,y,self.GUTTER,y+h,fill=self.HEADER_BG,outline='#ccd5df')
            cv.create_text(self.GUTTER-8,y+h/2,text=str(r+1),anchor='e',font=self.menu_font)
            y+=h
        nums=[]
        if (r2-r1+1)*(c2-c1+1)<=100000:
            for r in range(r1,r2+1):
                for col in range(c1,c2+1):
                    try:
                        val=self.sheet.value(r,col)
                        if isinstance(val,(int,float)): nums.append(val)
                    except Exception: pass
        self.status.config(text=f'{address(r1,c1)}:{address(r2,c2)}    |    Numbers: {len(nums)}    Sum: {sum(nums):g}    |    Enter to edit · Ctrl+D fill down · Ctrl+R fill right')
        if not self._selection_visible: self.status.config(text='No cells selected · Click a cell to select')
        count=max(200,self.sheet.extent()[0]+50)
        self.vscroll.set(self.top/count,min(1,(self.top+len(self.visible_rows))/count))
        self.hscroll.set(self.left/100,min(1,c/100))
        self.selection_drag.draw()

    def select(self,r,c,extend=False):
        if self.is_text(): return
        self._selection_visible = True
        if self._decimal_dirty: self.format_decimals()
        self._header_axis=None
        self.active=(max(0,r),max(0,c))
        if not extend: self.anchor=self.active
        self._keyboard_end=None
        self.refresh_selection()

    def refresh_selection(self):
        if self.is_text(): return
        self.cell_label.config(text=address(*self.active))
        self.formula.delete(0,'end')
        self.formula.insert(0,self.sheet.raw(*self.active))
        self.update_format_controls()
        self.draw()

    def align_cells(self, alignment):
        if self.is_text(): return
        self.apply_style(alignment=alignment)

    def update_format_controls(self):
        if self.is_text(): return
        style=self.sheet.style(*self.active)
        self.fmt.set(style.get('format','General'))
        self.selection_font.set(style.get('font_family',self.sheet.cell_font))
        self.font_control.configure(values=self.font_families)
        self.selection_size.set(str(style.get('font_size',self.sheet.cell_size)))
        for key,variable in self.emphasis_vars.items(): variable.set(bool(style.get(key,False)))
        for key,default in [('foreground','#192c3b'),('background','#ffffff')]:
            self.color_icons[key].put(style.get(key,default),to=(2,18,18,21))
        self._updating_decimals=True
        try: self.dec.set(style.get('decimals',self.sheet.default_decimal_places))
        finally: self._updating_decimals=False
        self._decimal_dirty=False

    def row_at(self,y):
        edge=self.H
        for row in self.visible_rows:
            edge+=self.row_height(row)
            if self.H<=y<edge: return row
        return None

    def autofit_targets(self, column):
        _,first,_,last=self.bounds()
        return range(first,last+1) if self._header_axis==1 and first<=column<=last else [column]

    def fitted_widths(self, sheet, columns=None):
        targets=None if columns is None else set(columns)
        widths={} if targets is None else {str(c):35 for c in targets}
        fonts={}
        for ref in sheet.cells:
            row,col=coordinates(ref)
            if targets is not None and col not in targets: continue
            style=sheet.style(row,col)
            key=(style.get('font_family',sheet.cell_font),style.get('font_size',sheet.cell_size),
                 bool(style.get('bold')),bool(style.get('italic')),bool(style.get('underline')))
            if key not in fonts:
                family,size,bold,italic,underline=key
                fonts[key]=font.Font(root=self,family=family,size=size,weight='bold' if bold else 'normal',
                                     slant='italic' if italic else 'roman',underline=underline)
            text=sheet.display(row,col)
            width=max((fonts[key].measure(line) for line in text.splitlines()),default=0)+14
            if sheet.table and row==0: width+=self.DROPDOWN_WIDTH
            widths[str(col)]=max(35,widths.get(str(col),35),width)
        return widths

    def autofit_columns(self, columns=None):
        if self.is_text(): return
        self.finish_edit()
        self.finish_resize()
        if columns is None:
            _,first,_,last=self.bounds()
            columns=range(first,last+1)
        widths=self.fitted_widths(self.sheet,columns)
        if all(self.column_width(int(c))==w for c,w in widths.items()): return
        self.checkpoint()
        self.sheet.col_widths.update(widths)
        self.changed()

    def resize_handle(self,e):
        if e.y<self.H and e.x>=self.GUTTER:
            edge=self.GUTTER
            for col in range(self.left,self.left+1000):
                edge+=self.column_width(col)
                if abs(e.x-edge)<=4: return 1,col
                if edge>e.x+4: break
        elif e.x<self.GUTTER and e.y>=self.H:
            edge=self.H
            for row in self.visible_rows:
                edge+=self.row_height(row)
                if abs(e.y-edge)<=4: return 0,row
                if edge>e.y+4: break
        return None

    def resize_cursor(self,e):
        handle=self.resize_handle(e)
        self.canvas.configure(cursor=('sb_h_double_arrow' if handle[0]==1 else 'sb_v_double_arrow') if handle else
                              'fleur' if self.selection_drag.border_hit(e) else '')

    def release_pointer(self,e):
        if self.selection_drag.release(e): return 'break'
        return self.finish_resize(e)

    def finish_resize(self,e=None):
        if self.resize_state is None: return
        axis,index,start,original,before,dirty,initial_sheet=self.resize_state
        dimensions=self.sheet.col_widths if axis==1 else self.sheet.row_heights
        if dimensions==before:
            self.dirty=dirty; self.refresh_title()
        else:
            self.undo_stack.append(initial_sheet)
            self.undo_stack=self.undo_stack[-100:]
            self.redo_stack.clear()
        self.resize_state=None
        self.canvas.configure(cursor='')
        return 'break'

    def hit(self,e):
        if e.x<self.GUTTER or e.y<self.H: return None
        y=self.H
        for r in self.visible_rows:
            y+=self.row_height(r)
            if e.y<y: return r,self.column_at(e.x)
        return None

    def over_dropdown(self,pos,e):
        x,y,w,h=self.cell_rect(*pos)
        return e.x>=x+w-self.DROPDOWN_WIDTH

    def click(self,e):
        if self.is_text(): return
        self.hide_context_menu()
        self.finish_edit()
        self.canvas.focus_set()
        handle=self.resize_handle(e)
        if handle:
            axis,index=handle
            original=self.column_width(index) if axis==1 else self.row_height(index)
            before=(self.sheet.col_widths if axis==1 else self.sheet.row_heights).copy()
            self.resize_state=(axis,index,e.x if axis==1 else e.y,original,before,self.dirty,json.dumps(self.sheet.dump()))
            return 'break'
        if self.selection_drag.press(e): return 'break'
        if e.y < self.H and e.x >= self.GUTTER:
            col = self.column_at(e.x)
            self.select_header(1,col,extend=bool(e.state&1),preserve=False)
            return
        if e.x<self.GUTTER and e.y>=self.H:
            row=self.row_at(e.y)
            if row is not None:
                self.select_header(0,row,extend=bool(e.state&1),preserve=False)
            return
        pos=self.hit(e)
        if pos:
            self.select(*pos,extend=bool(e.state&1))
            if self.sheet.table and pos[0]==0 and self.over_dropdown(pos,e):
                self.filter_menu(pos[1],e)

    def drag(self,e):
        if self.is_text(): return
        if self.selection_drag.motion(e): return 'break'
        if self.resize_state is not None:
            axis,index,start,original,before,dirty,initial_sheet=self.resize_state
            size=max(35 if axis==1 else 20,min(1000 if axis==1 else 500,original+(e.x if axis==1 else e.y)-start))
            dimensions=self.sheet.col_widths if axis==1 else self.sheet.row_heights
            if size==original:
                dimensions.clear(); dimensions.update(before)
            else: dimensions[str(index)]=size
            self.changed()
            return 'break'
        if self._header_axis==0 and e.x<self.GUTTER:
            row=self.row_at(e.y)
            if row is not None: self.select_header(0,row,extend=True)
            return
        if self._header_axis==1 and e.y<self.H:
            self.select_header(1,self.column_at(e.x),extend=True)
            return
        pos=self.hit(e)
        if pos: self.select(*pos,extend=True)

    def double_click(self,e):
        if self.is_text(): return
        handle=self.resize_handle(e)
        if handle and handle[0]==1:
            self.finish_resize()
            self.autofit_columns(self.autofit_targets(handle[1]))
            return 'break'
        self.selection_drag.cancel()
        pos=self.hit(e)
        if pos and self.sheet.table and pos[0]==0 and self.over_dropdown(pos,e):
            self.click(e)
        else:
            self.edit()

    def reveal_cell(self,r,c,rows=None):
        if c<self.left: self.left=c
        width=self.canvas.winfo_width()-self.GUTTER
        while c>self.left and sum(self.column_width(j) for j in range(self.left,c+1))>width:
            self.left+=1
        if r in self.visible_rows: return
        if rows is None: rows=self.rows(0)
        if r not in rows: return
        frozen=int(self.sheet.table)
        index=rows.index(r)
        if index<self.top+frozen:
            self.top=max(0,index-frozen)
            return
        # Fit the destination below as many preceding rows as the viewport allows.
        height=self.canvas.winfo_height()-self.H
        if frozen: height-=self.row_height(0)
        used=self.row_height(r)
        while index>self.top+frozen and used+self.row_height(rows[index-1])<=height:
            index-=1
            used+=self.row_height(rows[index])
        self.top=index-frozen

    def move_selection(self,dr,dc,extend=False,to_edge=False,keep_header=False):
        axis=self._header_axis
        r,c=self.active
        if axis==0: c=self.left
        elif axis==1: r=next(iter(self.visible_rows),0)
        origin=(r,c)
        if extend and self._keyboard_end is not None:
            r,c=self._keyboard_end
        rows=None
        if to_edge:
            if dr: r=self.last_working_row() if dr>0 else 0
            if dc: c=25 if dc>0 else 0
        else:
            if dr:
                rows=self.rows(0)
                index=rows.index(r)+dr if r in rows else -1
                r=rows[index] if 0<=index<len(rows) else max(0,r+dr)
            c=max(0,c+dc)

        if keep_header and axis==0 and dr:
            if dr>0: r=min(r,max(self.active[0],self.last_working_row()))
            self.reveal_cell(r,c,rows)
            self.select_header(axis,r,preserve=False)
        elif keep_header and axis==1 and dc:
            c=min(c,max(25,self.sheet.extent()[1]-1,self.active[1]))
            self.reveal_cell(r,c,rows)
            self.select_header(axis,c,preserve=False)
        elif extend:
            if self._decimal_dirty: self.format_decimals()
            if self._keyboard_end is None:
                if axis is not None:
                    self.select(*origin)
                self.anchor=self.active
            self._keyboard_end=(r,c)
            if not to_edge: self.reveal_cell(r,c,rows)
            self.draw()
        else:
            self.reveal_cell(r,c,rows)
            self.select(r,c)

    def key(self,e):
        if self.is_text(): return
        arrows={'Up':(-1,0),'Down':(1,0),'Left':(0,-1),'Right':(0,1)}
        shift=bool(e.state&1)
        control=bool(e.state&4)
        if e.keysym in arrows and (not control or shift):
            self.move_selection(*arrows[e.keysym],extend=shift,to_edge=control,keep_header=not shift)
            return 'break'
        if control: return
        if e.keysym in ('Tab','ISO_Left_Tab'):
            self.move_selection(0,-1 if shift or e.keysym=='ISO_Left_Tab' else 1)
            return 'break'
        if e.keysym in ('Delete','BackSpace'):
            self.checkpoint()
            a,b,d,f=self.bounds()
            for row in range(a,d+1):
                for col in range(b,f+1): self.sheet.set(row,col,'')
            self.changed()
            self.select(*self.active)
        elif e.keysym in ('Return','KP_Enter','F2'): self.edit()
        elif e.char and e.char.isprintable(): self.edit(e.char)

    def edit(self,initial=None):
        if self.editor: return
        self._selection_visible = True
        self.draw()
        r,c=self.active
        if self._keyboard_end is not None:
            self.reveal_cell(r,c)
            self.draw()
        if r not in self.visible_rows: return
        x,y,w,h=self.cell_rect(r,c)
        self.editor_font=self.make_cell_font(self.sheet.style(r,c))
        self.editor=ttk.Entry(self.canvas,font=self.editor_font)
        self.editor.place(x=x+1,y=y+1,width=w-2,height=h-2)
        self.editor.insert(0,self.sheet.raw(r,c) if initial is None else initial)
        if initial is None: self.editor.select_range(0,'end')
        self.editor.focus_set()
        for key in ('Return','KP_Enter','Tab','ISO_Left_Tab'):
            horizontal=key in ('Tab','ISO_Left_Tab')
            self.editor.bind(f'<{key}>',lambda e, h=horizontal: self.finish_edit(
                move=True,horizontal=h,reverse=bool(e.state&1) or e.keysym=='ISO_Left_Tab'))
        self.editor.bind('<Escape>',lambda e:self.finish_edit(cancel=True))
        self.editor.bind('<FocusOut>',lambda e:self.finish_edit())

    def finish_edit(self,move=False,cancel=False,horizontal=False,reverse=False):
        if self.is_text(): return
        if not self.editor: return
        entry=self.editor
        value=entry.get()
        self.editor=None
        entry.destroy()
        if not cancel and value!=self.sheet.raw(*self.active):
            self.checkpoint()
            self.sheet.set(*self.active,value)
            self.changed()
        if move:
            step=-1 if reverse else 1
            self.move_selection(0,step) if horizontal else self.move_selection(step,0)
        else:
            self.select(*self.active)
        if move or cancel: self.canvas.focus_set()
        return 'break'

    def formula_commit(self,e=None):
        if self.is_text(): return
        self.checkpoint()
        self.sheet.set(*self.active,self.formula.get())
        self.changed()
        if e is not None: self.move_selection(-1 if e.state&1 else 1,0)
        self.canvas.focus_set()
        return 'break'

    def scroll_y(self,kind,value,unit=None):
        if self.is_text(): return
        self.hide_context_menu()
        self.finish_edit()
        count=max(200,self.sheet.extent()[0]+50)
        self.top=max(0,min(count-1,int(float(value)*count) if kind=='moveto' else self.top+int(value)*(15 if unit=='pages' else 3)))
        self.draw()

    def scroll_x(self,kind,value,unit=None):
        if self.is_text(): return
        self.hide_context_menu()
        self.finish_edit()
        self.left=max(0,min(99,int(float(value)*100) if kind=='moveto' else self.left+int(value)))
        self.draw()

    def format_cells(self):
        if self.is_text(): return
        self.finish_edit()
        if self._decimal_dirty: self.format_decimals()
        self.checkpoint()
        a,b,d,f=self.bounds()
        for r in range(a,d+1):
            for c in range(b,f+1): self.sheet.styles.setdefault(address(r,c),{}).update(format=self.fmt.get())
        self.changed()

    def schedule_decimals(self,*args):
        if self._updating_decimals: return
        self._decimal_dirty=True
        if self._decimal_after is not None: self.after_cancel(self._decimal_after)
        self._decimal_after=self.after(300,self.format_decimals)

    def format_decimals(self,event=None):
        if self.is_text(): return
        if self._decimal_after is not None:
            self.after_cancel(self._decimal_after); self._decimal_after=None
        if not self._decimal_dirty: return
        # Clear the flag before finishing an editor, which may update selection.
        self._decimal_dirty=False
        self.finish_edit()
        try: decimals=int(self.dec.get())
        except (ValueError,tk.TclError): return
        if not 0<=decimals<=10: return
        a,b,d,f=self.bounds()
        cols=range(b,f+1)
        if all(self.sheet.column_decimals.get(str(c))==decimals for c in cols): return
        self.checkpoint()
        for c in cols: self.sheet.column_decimals[str(c)]=decimals
        self.changed()
        return 'break' if event and event.type==tk.EventType.KeyPress else None

    def insert_function(self,name):
        if self.is_text(): return
        self.finish_edit()
        name=name.upper()
        if name=='AUTOSUM': return self.activate_autosum()
        if name in ('SUM','AVERAGE','MIN','MAX','COUNT','COUNTA'):
            row,col=self.active
            boundary=1 if self.sheet.table else 0
            end=row-1
            start=end
            while start>=boundary and self.sheet.raw(start,col)!='': start-=1
            start+=1
            if end<boundary or start>end:
                self.status.config(text=f'No contiguous cells above {address(row,col)} to use for {name}.')
                return False
            value=f'={name}({address(start,col)}:{address(end,col)})'
            self.formula.delete(0,'end'); self.formula.insert(0,value)
            self.formula_commit()
            return True
        self.formula.delete(0,'end')
        self.formula.insert(0,f'={name}()')
        self.formula.icursor(len(name)+2)
        self.formula.focus_set()
        return True

    def activate_autosum(self):
        if self._decimal_dirty: self.format_decimals()
        self.finish_edit()
        self.checkpoint()
        row=self.sheet.start_autosum()
        style=self.sheet.styles.get(address(row,1),{})
        if style.get('format') in ('Text','Date','Date/time'): style['format']='General'
        self.sheet.filters.clear()
        self.top=self.left=0
        self.select(row,0)
        self.changed()
        self.canvas.focus_set()
        return True

    def formula_context_menu(self,event):
        self.formula.focus_set()
        menu=self.new_context_menu()
        for label,action in [('Cut','<<Cut>>'),('Copy','<<Copy>>'),('Paste','<<Paste>>')]:
            menu.add_command(label=label,command=lambda a=action:self.formula.event_generate(a))
        menu.add_command(label='Enter',command=self.formula_commit)
        x=getattr(event,'x_root',self.formula.winfo_rootx()+10)
        y=getattr(event,'y_root',self.formula.winfo_rooty()+10)
        self.show_context_menu(menu,x,y,event)
        return 'break'

    def clear_sheet(self):
        if self.is_text(): return
        if self._decimal_dirty: self.format_decimals()
        self.finish_edit()
        self.checkpoint()
        self.sheet=Sheet()
        self.top=self.left=0
        self.table_var.set(False)
        self.apply_fonts()
        self.select(0,0)
        self.changed()

    def cell_font_key(self, style):
        return (style.get('font_family',self.sheet.cell_font),style.get('font_size',self.sheet.cell_size),
                bool(style.get('bold')),bool(style.get('italic')),bool(style.get('underline')))

    def make_cell_font(self, style):
        family,size,bold,italic,underline = self.cell_font_key(style)
        return font.Font(root=self,family=family,size=size,weight='bold' if bold else 'normal',
                         slant='italic' if italic else 'roman',underline=underline)

    def apply_cell_font(self, event=None):
        if self.is_text(): return
        canonical = {name.casefold():name for name in self.font_families}
        value = canonical.get(self.selection_font.get().casefold())
        if value is None:
            self.dialogs.showerror('Invalid font','Select an available font family.')
            self.update_format_controls()
        else: self.apply_style(font_family=value)
        return 'break'

    def apply_cell_size(self, event=None, quiet=False):
        if self.is_text(): return
        try:
            value = int(self.selection_size.get())
            if not 1 <= value <= 200: raise ValueError()
        except ValueError:
            if not quiet: self.dialogs.showerror('Invalid font size','Enter a whole number from 1 through 200 points.')
            self.update_format_controls()
            return 'break'
        a,b,d,f=self.bounds()
        if any(self.sheet.style(r,c).get('font_size',self.sheet.cell_size)!=value
               for r in range(a,d+1) for c in range(b,f+1)):
            self.apply_style(font_size=value)
        return 'break'

    def dismiss_color_palette(self):
        previous = getattr(self,'color_palette',None)
        if previous is not None and previous.winfo_exists(): previous.destroy()

    def cell_color(self, key):
        self.dismiss_color_palette()
        self.finish_edit()
        current = self.sheet.style(*self.active).get(key,'#192c3b' if key=='foreground' else '#ffffff')
        a,b,d,f = self.bounds()
        originals = {address(r,c):dict(self.sheet.styles[address(r,c)]) if address(r,c) in self.sheet.styles else None
                     for r in range(a,d+1) for c in range(b,f+1)}
        visible = self._selection_visible
        def restore():
            for cell,style in originals.items():
                if style is None: self.sheet.styles.pop(cell,None)
                else: self.sheet.styles[cell] = dict(style)
        def redraw():
            if self.canvas.winfo_exists():
                self.update_format_controls()
                self.draw()
        def preview(color):
            for cell in originals: self.sheet.styles.setdefault(cell,{})[key] = color
            self._selection_visible = False
            redraw()
        def cancel():
            restore()
            self._selection_visible = visible
            redraw()
        def choose(color, custom):
            restore()  # Take the undo checkpoint before any preview colors.
            self.apply_style(**{key:color})
            self.anchor = self.active
            self._keyboard_end = None
            self._selection_visible = False
            self.draw()
            if custom:
                history = self.store.prefs().get('custom_colors',[])
                try: self.store.change_preferences({'custom_colors':list(dict.fromkeys([color]+history))[:6]})
                except OSError as error: self.dialogs.showerror('Could not remember custom color',str(error))
        anchor = self.text_color_button if key=='foreground' else self.fill_color_button
        self.color_palette = self.dialogs.color_palette(anchor,'Text color' if key=='foreground' else 'Fill color',
                                                       current,self.store.prefs().get('custom_colors',[]),choose,preview,cancel)

    def apply_style(self, **changes):
        if self.is_text(): return
        self.finish_edit()
        if self.focus_get()==self.formula: self.formula_commit()
        a,b,d,f=self.bounds()
        if all(all(self.sheet.styles.get(address(r,c),{}).get(k)==v for k,v in changes.items())
               for r in range(a,d+1) for c in range(b,f+1)): return
        self.checkpoint()
        for r in range(a,d+1):
            for c in range(b,f+1): self.sheet.styles.setdefault(address(r,c),{}).update(changes)
        self.changed()
        self.update_format_controls()

    def style_dialog(self):
        self.finish_edit()
        st=self.sheet.styles.get(address(*self.active),{})
        win=self.dialogs.window('Cell style')
        bold=tk.BooleanVar(value=st.get('bold',False)); italic=tk.BooleanVar(value=st.get('italic',False))
        ttk.Checkbutton(win,text='Bold',variable=bold).grid(row=0,column=0,padx=12,pady=10)
        ttk.Checkbutton(win,text='Italic',variable=italic).grid(row=0,column=1,padx=12)
        align=ttk.Combobox(win,values=['left','center','right'],state='readonly',width=10)
        align.set(st.get('alignment','left')); align.grid(row=1,column=0,padx=12,pady=10)
        colors={k:st.get(k,v) for k,v in [('foreground','#192c3b'),('background','#ffffff')]}
        def choose(k):
            picked=self.dialogs.askcolor(colors[k])[1]
            if picked: colors[k]=picked
        ttk.Button(win,text='Text color…',command=lambda:choose('foreground')).grid(row=2,column=0,padx=12,pady=10)
        ttk.Button(win,text='Fill color…',command=lambda:choose('background')).grid(row=2,column=1,padx=12,pady=10)
        def apply():
            self.apply_style(bold=bold.get(),italic=italic.get(),alignment=align.get(),**colors); win.destroy()
        ttk.Button(win,text='Apply',command=apply).grid(row=3,column=1,padx=12,pady=10)

    def size_dialog(self):
        self.finish_edit()
        if hasattr(self,'size_window') and self.size_window.winfo_exists():
            self.size_window.lift(); return self.size_window
        self.size_window=SizeDialog(self)
        return self.size_window

    def sum_above(self,row,col):
        if self.is_text(): return
        self.finish_edit()
        self.checkpoint()
        start=1 if self.sheet.table else 0
        value=f'=SUM({address(start,col)}:{address(row-1,col)})' if row>start else '=0'
        self.sheet.set(row,col,value)
        self.select(row,col)
        self.changed()
        self.canvas.focus_set()

    def toggle_first_row(self):
        self.table_var.set(not self.sheet.table)
        self.table_toggle()

    def table_toggle(self):
        if self.is_text(): return
        self.finish_edit()
        self.checkpoint()
        self.sheet.table=self.table_var.get()
        self.sheet.filters.clear()
        self.top=0
        self.changed()

    def clear_filters(self):
        if not self.sheet.filters: return
        self.checkpoint()
        self.sheet.filters.clear()
        self.top=0
        self.changed()

    def filter_menu(self,col,e):
        menu=self.new_context_menu()
        menu.add_command(label='Sort A–Z',command=lambda:self.sort_column(col))
        menu.add_command(label='Sort Z–A',command=lambda:self.sort_column(col,True))
        menu.add_command(label='Sort numbers ascending',command=lambda:self.sort_column(col,numeric=True))
        menu.add_command(label='Sort numbers descending',command=lambda:self.sort_column(col,True,True))
        menu.add_separator()
        def choose(value):
            self.finish_edit()
            self.checkpoint()
            if value is None: self.sheet.filters.pop(str(col),None)
            else: self.sheet.filters[str(col)]=value
            self.top=0
            self.changed()
        menu.add_command(label='All values',command=lambda:choose(None))
        values=sorted({self.sheet.display(r,col) for r in range(1,self.sheet.extent()[0])})
        for value in values:
            menu.add_command(label=value or '(blank)',command=lambda v=value:choose(v))
        self.show_context_menu(menu,e.x_root,e.y_root,e)

    def sort_column(self,col,descending=False,numeric=False):
        if self.is_text(): return
        self.finish_edit()
        self.checkpoint()
        self.sheet.sort_rows(col,descending,numeric)
        self.top=0
        self.changed()
        self.select(0,col)

    def copy(self,e=None):
        if self.is_text(): return
        self.finish_edit()
        a,b,d,f=self.bounds()
        out=io.StringIO()
        writer=csv.writer(out,delimiter='\t',lineterminator='\n')
        values=[[self.sheet.raw(r,c) for c in range(b,f+1)] for r in range(a,d+1)]
        styles=[[self.sheet.styles.get(address(r,c),{}).copy() for c in range(b,f+1)] for r in range(a,d+1)]
        writer.writerows(values)
        self.clipboard_clear()
        self.clipboard_append(out.getvalue())
        self.internal_clipboard=(out.getvalue(),values,styles,(a,b),False)
        return 'break'

    def cut(self,e=None):
        if self.is_text(): return
        self.copy()
        self.internal_clipboard=(*self.internal_clipboard[:4],True)
        self.checkpoint()
        a,b,d,f=self.bounds()
        for r in range(a,d+1):
            for c in range(b,f+1):
                self.sheet.set(r,c,'')
                self.sheet.styles.pop(address(r,c),None)
        self.changed()
        self.refresh_selection()
        return 'break'

    def paste(self,e=None):
        if self.is_text(): return
        self.finish_edit()
        try: text=self.clipboard_get()
        except tk.TclError: return 'break'
        values=list(csv.reader(io.StringIO(text,newline=''),delimiter='\t'))
        if not values: return 'break'
        styles=None
        source=None
        cut=False
        if self.internal_clipboard and self.internal_clipboard[0]==text:
            _,values,styles,source,cut=self.internal_clipboard
        self.checkpoint()
        r,c,end_r,end_c=self.bounds()
        height,width=len(values),max(len(row) for row in values)
        if width==0: return 'break'
        selected_h,selected_w=end_r-r+1,end_c-c+1
        out_h,out_w=height,width
        if selected_h%height==0 and selected_w%width==0:
            out_h,out_w=selected_h,selected_w
        for i in range(out_h):
            row=values[i%height]
            for j in range(out_w):
                value=row[j%width] if j%width<len(row) else ''
                if source is not None and not cut:
                    value=translate(value,r+i-source[0]-i%height,c+j-source[1]-j%width)
                self.sheet.set(r+i,c+j,value)
                if styles is not None:
                    key=address(r+i,c+j)
                    self.sheet.styles.pop(key,None)
                    if styles[i%height][j%width]: self.sheet.styles[key]=styles[i%height][j%width].copy()
        self.changed()
        self.select(r,c)
        self.select(r+out_h-1,c+out_w-1,extend=True)
        return 'break'

    def fill(self, right=False):
        if self.is_text(): return
        self.finish_edit()
        a,b,d,f=self.bounds()
        if (right and b==f) or (not right and a==d): return 'break'
        self.checkpoint()
        for r in range(a,d+1):
            for c in range(b,f+1):
                sr,sc=(r,b) if right else (a,c)
                if (r,c)==(sr,sc): continue
                self.sheet.set(r,c,translate(self.sheet.raw(sr,sc),r-sr,c-sc))
                style=self.sheet.styles.get(address(sr,sc),{}).copy()
                self.sheet.styles.pop(address(r,c),None)
                if style: self.sheet.styles[address(r,c)]=style
        self.changed()
        return 'break'

    def structure(self, axis, delete=False, after=False):
        if self.is_text(): return
        self.finish_edit()
        a,b,d,f=self.bounds()
        index,count=(a,d-a+1) if axis==0 else (b,f-b+1)
        if after and not delete: index+=count
        self.checkpoint()
        self.sheet.structural_edit(axis,index,count,delete)
        self.changed()
        self.select(a,b)

    def apply_fonts(self):
        self.menu_font=font.Font(family=self.ui_font,size=self.ui_size,weight='normal',slant='roman')
        for name in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont',
                     'TkCaptionFont','TkSmallCaptionFont','TkIconFont','TkTooltipFont'):
            if name in font.names(self):
                font.nametofont(name,root=self).configure(family=self.ui_font,
                    size=self.ui_size,weight='normal',slant='roman')
        self.cell_font=font.Font(family=self.sheet.cell_font,size=self.sheet.cell_size)
        self.H=max(28,self.cell_font.metrics('linespace')+10)
        ttk.Style(self).configure('.',font=self.menu_font)
        self.option_add('*Menu.font',self.menu_font)
        for key in ('bold','italic','underline'):
            ttk.Style(self).configure(key.title()+'.Toolbutton',font=(self.ui_font,self.ui_size,key))
        if hasattr(self,'menubar'):
            def style_menu(menu):
                menu.configure(font=self.menu_font)
                for child in menu.winfo_children():
                    if isinstance(child,tk.Menu): style_menu(child)
            style_menu(self.menubar)
        self.draw()

    def search_dialog(self,replace=False):
        if self.is_text(): return self.text_search_dialog(replace)
        self.finish_edit()
        if hasattr(self,'search_window') and self.search_window.winfo_exists(): self.search_window.destroy()
        win=self.search_window=self.dialogs.window('Find and Replace' if replace else 'Find')
        query=tk.StringVar(value=self.search_text)
        replacement=tk.StringVar()
        ttk.Label(win,text='Find').grid(row=0,column=0,padx=10,pady=10)
        entry=ttk.Entry(win,textvariable=query,width=32)
        entry.grid(row=0,column=1,padx=10,pady=10)
        note=ttk.Label(win,text='Searches cell contents and formulas, ignoring case.')
        note.grid(row=3,column=0,columnspan=3,padx=10,pady=10)
        def find():
            self.search_text=query.get()
            if not self.find_next(): note.config(text='No matching cells.' if query.get() else 'Enter text to find.')
            else: note.config(text='Found '+address(*self.active))
        ttk.Button(win,text='Find next',command=find).grid(row=0,column=2,padx=10)
        if replace:
            ttk.Label(win,text='Replace with').grid(row=1,column=0,padx=10,pady=10)
            ttk.Entry(win,textvariable=replacement,width=32).grid(row=1,column=1,padx=10)
            def replace_one():
                self.search_text=query.get()
                if not query.get(): return
                if query.get().casefold() not in self.sheet.raw(*self.active).casefold():
                    find()
                    return
                count=self.replace_matches(query.get(),replacement.get(),False)
                note.config(text=f'Replaced {count} cell. Use Find next to continue.')
            def replace_all():
                self.search_text=query.get()
                count=self.replace_matches(query.get(),replacement.get(),True)
                note.config(text=f'Replaced text in {count} cells.')
            ttk.Button(win,text='Replace',command=replace_one).grid(row=1,column=2,padx=10)
            ttk.Button(win,text='Replace all',command=replace_all).grid(row=2,column=2,padx=10,pady=10)
        entry.bind('<Return>',lambda e:find())
        win.bind('<Escape>',lambda e:win.destroy())
        entry.focus_set()
        entry.select_range(0,'end')

    def find_next(self):
        if self.is_text(): return self.text_find_next()
        self.finish_edit()
        if not self.search_text: return False
        matches=sorted(coordinates(key) for key,value in self.sheet.cells.items() if self.search_text.casefold() in value.casefold())
        if not matches: return False
        pos=next((point for point in matches if point>self.active),matches[0])
        self.sheet.filters.clear()
        self.top=max(0,pos[0]-(1 if self.sheet.table else 0))
        self.left=pos[1]
        self.select(*pos)
        return True

    def replace_matches(self,query,replacement,all_cells=False):
        if self.is_text(): return self.text_replace(query,replacement,all_cells)
        self.finish_edit()
        if not query: return 0
        pattern=re.compile(re.escape(query),re.IGNORECASE)
        keys=list(self.sheet.cells) if all_cells else [address(*self.active)]
        changes={key:pattern.sub(lambda m:replacement,self.sheet.cells.get(key,''))
                 for key in keys if pattern.search(self.sheet.cells.get(key,''))}
        if changes:
            self.checkpoint()
            for key,value in changes.items(): self.sheet.set(*coordinates(key),value)
            self.changed()
            self.refresh_selection()
        return len(changes)

    def new_sheet(self):
        sheet = Sheet()
        sheet.cell_font, sheet.cell_size = self.default_cell_font, self.default_cell_size
        sheet.default_decimal_places = self.default_decimal_places
        return sheet

    def sheet_from_data(self, data):
        if data.get('type')=='text': return TextSheet(data['text'])
        defaults = self.new_sheet().dump()
        defaults.update(data)
        return Sheet.from_data(defaults)

    def update_recent_menu(self):
        history = self.store.recent()
        limit = self.recent_file_limit(self.store.prefs())
        visible = history[:limit]
        self.recent_menu.delete(0, 'end')
        names = [Path(path).name for path in visible]
        for path, name in zip(visible, names):
            label = f'{name} ({Path(path).parent})' if names.count(name) > 1 else name
            self.recent_menu.add_command(label=label, command=lambda path=path: self.open_path(path))
        if not visible:
            self.recent_menu.add_command(label='No recent files', state='disabled')
        self.recent_menu.add_separator()
        self.recent_menu.add_command(label='Clear Recents', command=self.clear_recents,
                                     state='normal' if history else 'disabled')

    @staticmethod
    def recent_file_limit(prefs):
        value = prefs.get('recent_limit', 10)
        return value if type(value) is int and 0 <= value <= 30 else 10

    def clear_recents(self):
        try:
            self.store.recent(clear=True)
            self.update_recent_menu()
        except (OSError, ValueError) as error:
            self.dialogs.showerror('Could not clear recent files', str(error))

    def read_preferences(self):
        prefs = self.store.prefs()
        base = Sheet()
        for key, default in [('ui_font',base.ui_font), ('ui_size',base.ui_size),
                             ('cell_font',base.cell_font), ('cell_size',base.cell_size)]:
            setattr(self, key if key.startswith('ui_') else 'default_'+key, prefs.get(key,default))
        for key, default, minimum, maximum in [('default_decimal_places',2,0,10),
                                              ('default_worksheets',2,1,20)]:
            value = prefs.get(key,default)
            setattr(self,key,value if type(value) is int and minimum <= value <= maximum else default)
        self.autofit_import = prefs.get('autofit_import',True) is not False
        self.recent_limit = self.recent_file_limit(prefs)
        self._preferences_seen = prefs

    def poll_preferences(self):
        try:
            if self.store.prefs() != self._preferences_seen:
                self.read_preferences()
                self.apply_fonts()
        except (OSError, ValueError): pass
        self._preferences_timer = self.after(1000, self.poll_preferences)

    def set_default_decimal_places(self, value):
        if type(value) is not int or not 0 <= value <= 10: raise ValueError('Enter 0–10')
        self.store.change_preferences({'default_decimal_places':value})
        self.read_preferences()

    def settings(self):
        self.finish_edit()
        self.read_preferences()
        win = self.dialogs.window('Settings')
        families = sorted(set(font.families(self)), key=str.casefold)
        canonical = {name.casefold():name for name in families}
        variables = {}
        for row,(label,key,family,size) in enumerate([
                ('Menu Font','ui',self.ui_font,self.ui_size),
                ('Cell Font','cell',self.default_cell_font,self.default_cell_size)]):
            ttk.Label(win,text=label).grid(row=row,column=0,padx=12,pady=10,sticky='w')
            name, number = tk.StringVar(value=family), tk.StringVar(value=str(size))
            selector = SearchableFontSelector(win,textvariable=name,values=families,width=32)
            selector.grid(row=row,column=1,padx=5)
            def filter_fonts(*args, control=selector, value=name):
                control.configure(values=[f for f in families if value.get().casefold() in f.casefold()])
            name.trace_add('write', filter_fonts)
            ttk.Spinbox(win,from_=8,to=36,textvariable=number,width=5).grid(row=row,column=2,padx=12)
            variables[key+'_font'], variables[key+'_size'] = name, number
        for row,(label,key,low,high) in enumerate([
                ('Default Decimal Places','default_decimal_places',0,10),
                ('Default Number of Worksheets','default_worksheets',1,20),
                ('Number of recent files','recent_limit',0,30)],2):
            ttk.Label(win,text=label).grid(row=row,column=0,padx=12,pady=10,sticky='w')
            value = variables[key] = tk.StringVar(value=str(getattr(self,key)))
            ttk.Spinbox(win,from_=low,to=high,textvariable=value,width=5).grid(row=row,column=1,sticky='w',padx=5)
        import_options=ttk.LabelFrame(win,text='CSV/TSV Import')
        import_options.grid(row=5,column=0,columnspan=3,sticky='ew',padx=12,pady=8)
        autofit=tk.BooleanVar(value=self.autofit_import)
        ttk.Checkbutton(import_options,text='Automatically fit column widths after import',variable=autofit).pack(padx=8,pady=8)
        def apply():
            try:
                changes = {'autofit_import':autofit.get()}
                for key,value in variables.items():
                    if key.endswith('_font'):
                        if value.get().casefold() not in canonical: raise ValueError('Select an available font family.')
                        changes[key] = canonical[value.get().casefold()]
                    else:
                        number = int(value.get())
                        low,high = (8,36) if key.endswith('_size') else {'default_decimal_places':(0,10),'default_worksheets':(1,20),'recent_limit':(0,30)}[key]
                        if not low <= number <= high: raise ValueError(f'Enter a whole number from {low} through {high}.')
                        changes[key] = number
                self.store.change_preferences(changes)
                self.read_preferences()
                self.apply_fonts()
                self.update_recent_menu()
            except (ValueError, OSError) as error:
                self.dialogs.showerror('Could not save settings',str(error))
                return
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=6,column=0,columnspan=3,sticky='e',padx=12,pady=12)
        ttk.Button(buttons,text='OK',command=apply).pack(side='left',padx=5)
        ttk.Button(buttons,text='Cancel',command=win.destroy).pack(side='left')
        win.protocol('WM_DELETE_WINDOW',win.destroy)
        win.bind('<Escape>',lambda e:win.destroy())
        win.show()

    preferences = settings
    fonts = settings

    def may_discard(self):
        self.dismiss_color_palette()
        self.settle_worksheet()
        if not self.dirty:
            return True
        answer = self.dialogs.unsaved_changes(Path(self.path).name if self.path else 'Untitled')
        if answer == 'save':
            return self.save()
        return answer == 'discard'

    def new(self):
        if self.may_discard():
            self.read_preferences()
            self.load(self.new_sheet(),None)
            self.worksheets = [dict(name=f'Sheet{i+1}',sheet=self.sheet if i == 0 else self.new_sheet(),view={})
                               for i in range(self.default_worksheets)]
            self.rebuild_tabs()

    def load(self,sheet,path):
        for frame in self._text_frames: frame.destroy()
        self._text_frames=[]
        self.sheet,self.path,self.dirty=sheet,path,False
        self.worksheets=[dict(name="Sheet1",sheet=sheet,view={})]
        self.sheet_index=0
        self.rebuild_tabs()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.top=self.left=0
        self.table_var.set(sheet.table)
        self.apply_fonts()
        self.select(0,0)
        self.title((path or 'Untitled')+' — Quick-Sheet')
        self.show_sheet_surface()

    def enable_file_drops(self):
        """Use the small native Tcl extension; no Python DnD wrapper required."""
        if sys.platform not in ('linux', 'win32'): return
        try:
            if sys.platform == 'win32':
                from tkinterdnd2 import TkinterDnD
                TkinterDnD.require(self)
            else:
                self.tk.call('package', 'require', 'tkdnd')
        except (tk.TclError, ImportError, RuntimeError):
            # Source checkouts can still run without the packaged dependency.
            print('Quick-Sheet: file drops require the tkdnd package.', file=sys.stderr)
            return
        self.tk.call('tkdnd::drop_target', 'register', self._w, 'DND_Files')
        callback = self.register(self.drop_files)
        self.tk.call('bind', self._w, '<<Drop:DND_Files>>', callback + ' %D')

    def launch_command(self):
        command = ([sys.executable] if getattr(sys, 'frozen', False) else
                   [sys.executable, str(Path(__file__).resolve())])
        if sys.platform == 'win32' and not getattr(sys, 'frozen', False):
            windowed = Path(sys.executable).with_name('pythonw.exe')
            if windowed.exists(): command[0] = str(windowed)
        return command

    def spawn_file(self, path):
        subprocess.Popen(self.launch_command() + [str(Path(path).resolve())], start_new_session=True)

    def drop_files(self, data):
        rejected = []
        try:
            paths = self.tk.splitlist(data)
        except tk.TclError:
            return 'refuse_drop'
        for path in paths:
            if Path(path).suffix.lower() != '.qsheet' or not Path(path).is_file():
                rejected.append(path)
                continue
            try:
                self.spawn_file(path)
            except OSError as error:
                rejected.append(f'{path}: {error}')
        if rejected:
            self.dialogs.showerror('Could not open dropped files',
                                   'Drop existing .qsheet files only.\n\n' + '\n'.join(rejected))
        return 'copy' if len(rejected) < len(paths) else 'refuse_drop'

    def open(self):
        path=self.dialogs.askopenfilename(filetypes=[('Sheets','*.qsheet *.mini *.csv *.tsv *.xlsx'),('All files','*.*')])
        if path: self.open_path(path)

    def open_path(self,path):
        if not self.may_discard(): return
        try:
            if Path(path).suffix.lower()=='.qsheet':
                self.load_workbook(read_workbook(path),str(path))
            else:
                sheet=read_sheet(path)
                native=Path(path).suffix.lower()=='.mini'
                self.load(sheet,str(path) if native else None)
                if not native: self.changed()
                if Path(path).suffix.lower()=='.xlsx':
                    self.dialogs.showinfo('Excel import','Imported the active worksheet. Quick-Sheet preserves supported cell data and styles. Save as a new file; other sheets, charts, and unsupported Excel features are not imported.')
        except Exception as error:
            self.dialogs.showerror('Could not open sheet', f'{path}\n\n{error}')
            return
        try:
            self.store.recent(path)
            self.update_recent_menu()
        except (OSError, ValueError) as error:
            self.dialogs.showerror('Could not update recent files', str(error))

    def import_csv(self):
        self.import_delimited('.csv')

    def import_delimited(self,ext='.csv'):
        paths=self.dialogs.askopenfilenames(filetypes=[
            ('CSV and TSV','*.csv *.CSV *.tsv *.TSV'),('CSV','*.csv *.CSV'),
            ('TSV','*.tsv *.TSV'),('All files','*.*')])
        if not paths: return
        self.read_preferences()
        failures=[]
        imported=[]
        names={item['name'].casefold() for item in self.worksheets}
        for path in paths:
            try:
                if Path(path).suffix.lower() not in ('.csv','.tsv'):
                    raise ValueError('Select a CSV or TSV file')
                sheet=self.sheet_from_data(read_sheet(path).dump())
                sheet.cell_font,sheet.cell_size=self.default_cell_font,self.default_cell_size
                sheet.default_decimal_places=self.default_decimal_places
                if self.autofit_import: sheet.col_widths.update(self.fitted_widths(sheet))
                base=re.sub(r'[\[\]:*?/\\]','_',Path(path).stem).strip()[:31] or 'Sheet'
                name=base
                number=2
                while name.casefold() in names:
                    suffix=f' ({number})'
                    name=base[:31-len(suffix)]+suffix
                    number+=1
                names.add(name.casefold())
                imported.append(dict(name=name,sheet=sheet,view={}))
            except Exception as error:
                failures.append(f'{Path(path).name}: {error}')
        if imported:
            self.settle_worksheet()
            self.worksheets.extend(imported)
            self.rebuild_tabs()
            self.select_worksheet(len(self.worksheets)-1)
            self.changed()
        if failures:
            self.dialogs.showerror('Could not import files','\n'.join(failures))

    def save(self,save_as=False):
        self.sync_text()
        self.dismiss_color_palette()
        self.settle_worksheet()
        path=self.path if not save_as else None
        if not path:
            path=self.dialogs.asksaveasfilename(defaultextension='.qsheet',filetypes=[('Quick-Sheet workbook','*.qsheet'),('Legacy single sheet','*.mini'),('Excel','*.xlsx'),('CSV (values only)','*.csv'),('TSV (values only)','*.tsv')])
        if not path: return False
        ext=Path(path).suffix.lower()
        if ext!='.qsheet' and any(isinstance(item['sheet'],TextSheet) for item in self.worksheets):
            self.dialogs.showerror('Workbook format required','Save as .qsheet to retain text sheets. Other formats cannot store this workbook.')
            return False
        if ext!='.qsheet' and len(self.worksheets)>1:
            if not self.dialogs.askyesno('Active worksheet only', 'This format exports only the active worksheet. Use .qsheet to save the complete workbook. Continue exporting?'): return False
            try:
                write_sheet(self.sheet,path)
                return False  # Export does not satisfy saving the complete workbook.
            except Exception as error:
                self.dialogs.showerror('Could not export worksheet',str(error))
                return False
        if ext in ('.csv','.tsv') and (self.sheet.styles or self.sheet.column_decimals or any(v.startswith('=') for v in self.sheet.cells.values())):
            if not self.dialogs.askyesno('Values only','CSV/TSV saves displayed values only. Formulas and formatting will not be retained in this file. Continue?'): return False
        try:
            if ext=='.qsheet': write_workbook(self.workbook_data(),path)
            else: write_sheet(self.sheet,path)
            self.path,self.dirty=str(path),False
            self.title(str(path)+' — Quick-Sheet')
            return True
        except Exception as error:
            self.dialogs.showerror('Could not save sheet',str(error)); return False

    def export(self):
        self.finish_edit()
        path=self.dialogs.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV (values only)','*.csv')])
        if path:
            try:
                with open(path,'w',encoding='utf-8-sig',newline='') as stream: stream.write(self.sheet.csv_text())
            except Exception as error: self.dialogs.showerror('Could not export CSV',str(error))

    def destroy(self):
        self.dismiss_color_palette()
        if hasattr(self, '_preferences_timer'):
            self.after_cancel(self._preferences_timer)
        if hasattr(self, '_clock_timer'):
            self.after_cancel(self._clock_timer)
        super().destroy()

    def close(self):
        if self.may_discard():
            self.destroy()


if __name__=='__main__':
    if sys.platform == 'win32' and len(sys.argv) == 8 and sys.argv[1] == '--center-native':
        from dialogs import _center_windows_dialogs
        _center_windows_dialogs(int(sys.argv[2]), sys.argv[3], list(map(int, sys.argv[4:])))
    else:
        import argparse
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--new-window', action='store_true', help='Open an empty independent window')
        parser.add_argument('--state-path', help=argparse.SUPPRESS)
        parser.add_argument('filename', nargs='?')
        args = parser.parse_args()
        App(state_path=args.state_path, filename=args.filename, new_window=args.new_window).mainloop()

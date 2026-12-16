"""Owned, centered dialogs. Use this service for new application dialogs too."""
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser, font
from contextlib import contextmanager


class CenteredWindow(tk.Toplevel):
    def __init__(self, owner, title):
        super().__init__(owner)
        self.withdraw()
        self.owner=owner
        self.title(title)
        self.transient(owner)
        self.preferred_size=None
        self._showing=False
        self.after_idle(self.show)

    def show(self):
        if not self.winfo_exists() or self._showing: return
        self._showing=True
        try:
            self.update_idletasks()
            self.owner.update_idletasks()
            width,height=self.preferred_size or (self.winfo_reqwidth(),self.winfo_reqheight())
            x=self.owner.winfo_rootx()+(self.owner.winfo_width()-width)//2
            y=self.owner.winfo_rooty()+(self.owner.winfo_height()-height)//2
            self.geometry(f'{width}x{height}{x:+d}{y:+d}')
            self.deiconify()
        finally: self._showing=False


class Dialogs:
    """One entry point for custom, file, message, and color dialogs."""
    def __init__(self, owner):
        self.owner=owner
        self._mapped=None
        owner.bind_all('<Map>',self._mapped_native,add='+')

    def window(self,title): return CenteredWindow(self.owner,title)

    def unsaved_changes(self, name):
        win = self.window('Unsaved changes')
        result = 'cancel'

        def choose(action):
            nonlocal result
            result = action
            win.destroy()

        ttk.Label(win, text=f'Save changes to {name}?', wraplength=400).pack(padx=24, pady=(28, 24))
        buttons = ttk.Frame(win)
        buttons.pack(padx=24, pady=(0, 28))
        for label in ('Save', 'Discard', 'Cancel'):
            button = ttk.Button(buttons, text=label, command=lambda action=label.lower(): choose(action))
            button.pack(side='left', padx=4)
        button.focus_set()
        win.bind('<Escape>', lambda event: choose('cancel'))
        win.bind('<Return>', lambda event: win.focus_get().invoke()
                 if isinstance(win.focus_get(), ttk.Button) else None)
        win.show()
        win.grab_set()
        self.owner.wait_window(win)
        return result

    def color_palette(self, anchor, title, current, custom_colors, command, preview, cancel):
        return ColorPalette(self.owner,anchor,title,current,custom_colors,self.askcolor,command,preview,cancel)

    def _mapped_native(self,event):
        if self._mapped is None: return
        path=str(event.widget)
        try:
            if self.owner.tk.call('winfo','toplevel',path)!=path or path in self._mapped: return
            self._mapped.add(path)
            self.owner.after_idle(lambda:self._center_native_tk(path))
        except tk.TclError: pass

    def _center_native_tk(self,path):
        try:
            tkapp=self.owner.tk
            width=int(tkapp.call('winfo','reqwidth',path)); height=int(tkapp.call('winfo','reqheight',path))
            if tkapp.call('winfo','class',path)=='TkFDialog':
                # Give file lists breathing room without changing message dialogs.
                height=max(height+72,440,int(tkapp.call('winfo','height',path)))
                height=min(height,max(1,self.owner.winfo_screenheight()-80))
            x=self.owner.winfo_rootx()+(self.owner.winfo_width()-width)//2
            y=self.owner.winfo_rooty()+(self.owner.winfo_height()-height)//2
            tkapp.call('wm','geometry',path,f'{width}x{height}{x:+d}{y:+d}')
        except tk.TclError: pass

    @contextmanager
    def _windows_centering(self):
        # Native Windows common dialogs do not produce Tk Map events.
        if sys.platform!='win32':
            yield; return
        # A Python CBT hook re-enters Tk's native modal loop unsafely on some
        # Python/Tk builds. A short-lived Win32 helper avoids that reentrancy.
        import os
        import subprocess
        import tempfile
        from pathlib import Path
        rect=[self.owner.winfo_rootx(),self.owner.winfo_rooty(),self.owner.winfo_width(),self.owner.winfo_height()]
        with tempfile.TemporaryDirectory(prefix='quick-sheet-dialog-') as folder:
            active=Path(folder)/'active'; active.touch()
            if getattr(sys, 'frozen', False):
                command = [sys.executable]
            else:
                command = [getattr(sys, '_base_executable', sys.executable), str(Path(__file__).resolve())]
            process=subprocess.Popen([*command,'--center-native',str(os.getpid()),str(active),*map(str,rect)],creationflags=subprocess.CREATE_NO_WINDOW)
            try: yield
            finally:
                active.unlink(missing_ok=True)
                try: process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.terminate(); process.wait(timeout=2)

    def __getattr__(self,name):
        module=next((m for m in (messagebox,filedialog,colorchooser) if hasattr(m,name)),None)
        if module is None: raise AttributeError(name)
        def show(*args,**kwargs):
            kwargs['parent']=self.owner
            self.owner.update_idletasks()
            previous=self._mapped
            self._mapped=set()
            try:
                with self._windows_centering(): return getattr(module,name)(*args,**kwargs)
            finally: self._mapped=previous
        return show


class SizeDialog(CenteredWindow):
    """Modal dimension previews with dialog-local undo and a single app undo."""
    def __init__(self,app):
        super().__init__(app,'Cell size')
        self.app=app
        self.bounds=app.bounds()
        self.initial=self.snapshot()
        self.initial_selection=self.selection()
        self.initial_dirty=app.dirty
        import json
        self.initial_sheet=json.dumps(app.sheet.dump())
        self.history=[]
        self.cell_address=tk.StringVar()
        self.cell_contents=tk.StringVar()
        ttk.Label(self,textvariable=self.cell_address).grid(row=0,column=0,padx=12,pady=10,sticky='w')
        ttk.Entry(self,textvariable=self.cell_contents,state='readonly',width=18).grid(row=0,column=1,padx=12,pady=10)
        self.width=tk.StringVar()
        self.height=tk.StringVar()
        for i,(label,var) in enumerate([('Column width (pixels)',self.width),('Row height (pixels)',self.height)],1):
            ttk.Label(self,text=label).grid(row=i,column=0,padx=12,pady=10,sticky='w')
            ttk.Entry(self,textvariable=var,width=10).grid(row=i,column=1,padx=12,pady=10)
        arrows=ttk.Frame(self); arrows.grid(row=0,column=2,rowspan=3,padx=(0,12),pady=10,sticky='ns')
        self.up_button=ttk.Button(arrows,text='↑',width=3,command=lambda:self.move_row(-1))
        self.up_button.pack(side='top',pady=(0,6))
        self.down_button=ttk.Button(arrows,text='↓',width=3,command=lambda:self.move_row(1))
        self.down_button.pack(side='top')
        self.buttons=ttk.Frame(self); self.buttons.grid(row=3,column=0,columnspan=3,padx=12,pady=12)
        for label,command in [('Ok',self.accept),('Apply',self.apply),('Undo',self.undo_preview),('Cancel',self.cancel)]:
            button=ttk.Button(self.buttons,text=label,command=command); button.pack(side='left',padx=3)
            if label=='Undo': self.undo_button=button; button.state(['disabled'])
        self.load_cell()
        self.protocol('WM_DELETE_WINDOW',self.cancel)
        self.bind('<Escape>',lambda e:self.cancel())
        self.bind('<Return>',lambda e:self.accept())
        self.show()
        self.grab_set()

    def selection(self):
        return (self.app.active,self.app.anchor,self.app.top,self.app.left)

    def restore_selection(self,selection):
        active,anchor,top,left=selection
        self.app.top,self.app.left=top,left
        self.app.select(*active)
        self.app.anchor=anchor
        self.app.draw()
        self.bounds=self.app.bounds()

    def load_cell(self):
        from sheet import address
        row,col=self.app.active
        self.cell_address.set('Cell '+address(row,col))
        self.cell_contents.set(self.app.sheet.raw(row,col))
        self.width.set(str(self.app.column_width(col)))
        self.height.set(str(self.app.row_height(row)))
        self.loaded_dimensions=(self.width.get(),self.height.get())
        self.up_button.state(['disabled'] if row==0 else ['!disabled'])

    def move_row(self,step):
        row,col=self.app.active
        target=max(0,row+step)
        if target==row: return
        if (self.width.get(),self.height.get())!=self.loaded_dimensions and not self.apply(): return
        if target not in self.app.visible_rows:
            self.app.top=max(0,target-(1 if self.app.sheet.table else 0))
        self.app.select(target,col)
        self.bounds=self.app.bounds()
        self.load_cell()

    def snapshot(self): return (self.app.sheet.col_widths.copy(),self.app.sheet.row_heights.copy())

    def restore(self,snapshot):
        self.app.sheet.col_widths=snapshot[0].copy()
        self.app.sheet.row_heights=snapshot[1].copy()
        self.app.dirty=self.initial_dirty or snapshot!=self.initial
        self.app.refresh_title()
        self.app.draw()

    def apply(self):
        try:
            width,height=int(self.width.get()),int(self.height.get())
            if not 35<=width<=1000 or not 20<=height<=500: raise ValueError
        except ValueError:
            self.app.dialogs.showerror('Cell size','Enter a column width from 35 to 1000 and a row height from 20 to 500.')
            return False
        a,b,d,f=self.bounds
        if all(self.app.column_width(c)==width for c in range(b,f+1)) and all(self.app.row_height(r)==height for r in range(a,d+1)): return True
        self.history.append((self.snapshot(),self.selection()))
        for c in range(b,f+1): self.app.sheet.col_widths[str(c)]=width
        for r in range(a,d+1): self.app.sheet.row_heights[str(r)]=height
        self.app.changed()
        self.undo_button.state(['!disabled'])
        self.loaded_dimensions=(self.width.get(),self.height.get())
        return True

    def undo_preview(self):
        if not self.history: return
        snapshot,selection=self.history.pop()
        self.restore(snapshot)
        self.restore_selection(selection)
        self.load_cell()
        if not self.history: self.undo_button.state(['disabled'])

    def accept(self):
        if not self.apply(): return
        if self.snapshot()!=self.initial:
            self.app.undo_stack.append(self.initial_sheet)
            self.app.undo_stack=self.app.undo_stack[-100:]
            self.app.redo_stack.clear()
        self.grab_release(); self.destroy()

    def cancel(self):
        self.restore(self.initial)
        self.restore_selection(self.initial_selection)
        self.grab_release(); self.destroy()


def _center_windows_dialogs(pid,active,owner):
    """Run only in a helper process; never call Tk from a Win32 callback."""
    import ctypes
    import time
    from pathlib import Path
    from ctypes import wintypes
    user=ctypes.WinDLL('user32',use_last_error=True)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    user.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user.IsWindowVisible.argtypes=[wintypes.HWND]
    user.GetClassNameW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    user.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
    user.SetWindowPos.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]; kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    parent=kernel.OpenProcess(0x00100000,False,pid)
    centered=set()
    callback_type=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    @callback_type
    def center(hwnd,param):
        process_id=wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd,ctypes.byref(process_id))
        if process_id.value!=pid or not user.IsWindowVisible(hwnd): return True
        name=ctypes.create_unicode_buffer(64); user.GetClassNameW(hwnd,name,64)
        if name.value!='#32770': return True
        rect=wintypes.RECT()
        if user.GetWindowRect(hwnd,ctypes.byref(rect)):
            size=(hwnd,rect.right-rect.left,rect.bottom-rect.top)
            if size not in centered:
                x=owner[0]+(owner[2]-size[1])//2; y=owner[1]+(owner[3]-size[2])//2
                user.SetWindowPos(hwnd,None,x,y,0,0,0x0015)
                centered.add(size)
        return True
    user.EnumWindows.argtypes=[callback_type,wintypes.LPARAM]
    try:
        while Path(active).exists() and (not parent or kernel.WaitForSingleObject(parent,0)==0x102):
            user.EnumWindows(center,0)
            time.sleep(0.01)
    finally:
        if parent: kernel.CloseHandle(parent)


if __name__=='__main__' and sys.platform=='win32' and len(sys.argv)==8 and sys.argv[1]=='--center-native':
    _center_windows_dialogs(int(sys.argv[2]),sys.argv[3],list(map(int,sys.argv[4:])))


class SearchableFontSelector(ttk.Combobox):
    """Editable font box with a nonmodal list, so typing keeps matches visible."""
    def __init__(self, master, **kwargs):
        self.popup = None
        self.matches = None
        self._outside_binding = None
        super().__init__(master, **kwargs)
        self.bind('<Button-1>', self._press)
        self.bind('<Down>', lambda e: self._move(1))
        self.bind('<Up>', lambda e: self._move(-1))
        self.bind('<Alt-Down>', lambda e: self._show())
        self.bind('<Return>', self._choose)
        self.bind('<Escape>', self._escape)
        self.bind('<Tab>', lambda e: self._hide())
        self.bind('<FocusOut>', lambda e: self.after_idle(self._check_focus))
        self.bind('<Unmap>', lambda e: self._hide())
        self.bind('<Destroy>', lambda e: self._hide())

    def configure(self, cnf=None, **kwargs):
        result = super().configure(cnf, **kwargs)
        if 'values' in kwargs and self.popup is not None:
            self._populate()
        return result

    def _press(self, event):
        if 'arrow' in self.identify(event.x,event.y):
            if self.popup is None: self._show()
            else: self._hide()
            return 'break'
        # The standard Entry bindings place the cursor/select text normally.

    def _show(self):
        if self.popup is not None: return 'break'
        self.focus_set()
        self.popup = tk.Toplevel(self)
        self.popup.withdraw()
        self.popup.overrideredirect(True)
        self.popup.transient(self.winfo_toplevel())
        frame = ttk.Frame(self.popup, borderwidth=1, relief='solid')
        frame.pack(fill='both',expand=True)
        self.matches = tk.Listbox(frame,exportselection=False,takefocus=False,
                                  font='TkTextFont',activestyle='dotbox',borderwidth=0)
        scrollbar = ttk.Scrollbar(frame,orient='vertical',command=self.matches.yview)
        self.matches.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right',fill='y')
        self.matches.pack(side='left',fill='both',expand=True)
        self.matches.bind('<ButtonPress-1>',self._point)
        self.matches.bind('<ButtonRelease-1>',self._choose)
        self._outside_binding = self.winfo_toplevel().bind('<ButtonPress-1>',self._outside,add='+')
        self._populate()
        self.popup.deiconify()
        self.popup.lift()
        return 'break'

    def _populate(self):
        values = self.cget('values')
        self.matches.delete(0,'end')
        for value in values: self.matches.insert('end',value)
        rows = max(1,min(10,len(values)))
        self.matches.configure(height=rows)
        self.popup.update_idletasks()
        height = self.popup.winfo_reqheight()
        list_font = font.nametofont('TkTextFont', root=self)
        widest = max((list_font.measure(value) for value in values), default=0)
        width = max(self.winfo_width(), widest + self.popup.winfo_reqwidth() - self.matches.winfo_reqwidth() + 8)
        width = min(width, self.winfo_screenwidth())
        x = min(self.winfo_rootx(),max(0,self.winfo_screenwidth()-width))
        y = self.winfo_rooty()+self.winfo_height()
        if y+height > self.winfo_screenheight(): y = max(0,self.winfo_rooty()-height)
        self.popup.geometry(f'{width}x{height}+{max(0,x)}+{y}')

    def _point(self, event):
        self.matches.selection_clear(0,'end')
        if self.matches.size():
            index = self.matches.nearest(event.y)
            self.matches.selection_set(index)
            self.matches.activate(index)
        return 'break'  # Leave keyboard focus in the editable font name.

    def _move(self, direction):
        if self.popup is None: return self._show()
        selected = self.matches.curselection()
        index = selected[0]+direction if selected else (0 if direction>0 else self.matches.size()-1)
        if self.matches.size():
            index = max(0,min(index,self.matches.size()-1))
            self.matches.selection_clear(0,'end')
            self.matches.selection_set(index)
            self.matches.activate(index)
            self.matches.see(index)
        return 'break'

    def _choose(self, event=None):
        if self.popup is None: return
        selected = self.matches.curselection()
        if selected:
            self.set(self.matches.get(selected[0]))
            self.event_generate('<<ComboboxSelected>>')
        self._hide()
        self.focus_set()
        return 'break'

    def _escape(self, event):
        if self.popup is not None:
            self._hide()
            return 'break'

    def _check_focus(self):
        if self.popup is not None and self.focus_get() is not self:
            self._hide()

    def _outside(self, event):
        if event.widget is not self:
            self._hide()

    def _hide(self):
        if self._outside_binding is not None:
            self.winfo_toplevel().unbind('<ButtonPress-1>',self._outside_binding)
            self._outside_binding = None
        popup, self.popup = self.popup, None
        self.matches = None
        if popup is not None: popup.destroy()


class Tooltip:
    """Short labels for icon-only toolbar controls, without taking focus."""
    def __init__(self, widget, text):
        self.widget, self.text = widget, text
        self.timer = self.window = None
        widget.bind('<Enter>',self.schedule,add='+')
        widget.bind('<FocusIn>',self.schedule,add='+')
        for event in ('<Leave>','<FocusOut>','<ButtonPress>','<Destroy>'):
            widget.bind(event,self.hide,add='+')

    def schedule(self, event=None):
        self.hide()
        self.timer = self.widget.after(500,self.show)

    def show(self):
        self.timer = None
        self.window = tk.Toplevel(self.widget)
        self.window.withdraw()
        self.window.overrideredirect(True)
        ttk.Label(self.window,text=self.text,padding=5,relief='solid').pack()
        self.window.geometry(f'+{self.widget.winfo_rootx()}+{self.widget.winfo_rooty()+self.widget.winfo_height()+3}')
        self.window.deiconify()

    def hide(self, event=None):
        if self.timer is not None:
            self.widget.after_cancel(self.timer)
            self.timer = None
        if self.window is not None:
            self.window.destroy()
            self.window = None


class ColorPalette(tk.Toplevel):
    """Shared text/fill palette with shade columns and a native custom picker."""
    COLORS = (
        ('#cbe1f7','#98c2ee','#65a4e5','#3286dc','#1268c6','#1058a5'),
        ('#c6f7d5','#91edaf','#58df89','#29cc69','#21b25f','#209a62'),
        ('#fffab0','#fcf16d','#f9e339','#f4cf13','#eebc05','#e3a500'),
        ('#ffdfb2','#ffc779','#ffad45','#ff9020','#f87604','#df6400'),
        ('#ffb2ac','#ff8177','#fc514c','#ee282c','#d91c27','#b51b2b'),
        ('#edc2ed','#df9bdf','#ce72d3','#b74abd','#9433a4','#6d368a'),
        ('#ead7c6','#d2b497','#bd9069','#a6764e','#86603e','#67472e'),
        ('#ffffff','#fafafa','#f2f2f2','#e2e2e2','#c9c9c9','#a4a4a4'),
        ('#b9b9bd','#858589','#57575c','#39393e','#202024','#000000'))
    CELL_W, CELL_H, GAP, PAD = 38, 28, 4, 12

    def __init__(self, owner, anchor, title, current, custom_colors, choose_custom, command, preview, cancel):
        super().__init__(owner)
        self.withdraw()
        self.overrideredirect(True)
        self.transient(owner)
        self.current, self.command, self.choose_custom = current.lower(), command, choose_custom
        self.preview, self.cancel = preview, cancel
        self._finished = False
        self._custom = False
        self._new_custom_colors = set()
        self.custom_colors = list(dict.fromkeys([current]+custom_colors))[:6]
        self.colors = [self.COLORS[c][r] for r in range(6) for c in range(9)]
        self.index = self.colors.index(self.current) if self.current in self.colors else 0
        frame = ttk.Frame(self,relief='solid',borderwidth=1,padding=0)
        frame.pack(fill='both',expand=True)
        ttk.Label(frame,text=title,padding=(12,8)).pack(anchor='w')
        width = self.PAD*2+9*(self.CELL_W+self.GAP)-self.GAP
        self.canvas = tk.Canvas(frame,width=width,height=6*self.CELL_H+2,
                                background='#ededed',highlightthickness=0,takefocus=True)
        self.canvas.pack()
        self._draw()
        custom = ttk.Frame(frame,padding=(12,8,12,12))
        custom.pack(fill='x')
        ttk.Label(custom,text='Custom').pack(anchor='w',pady=(0,5))
        row = ttk.Frame(custom); row.pack(anchor='w')
        self.custom_tiles = []
        ttk.Button(row,text='+',width=3,command=self.custom).pack(side='left',padx=(0,8))
        for color in self.custom_colors:
            tile = tk.Canvas(row,width=28,height=24,highlightthickness=1,
                             highlightbackground='#737373',background=color,takefocus=True)
            tile.pack(side='left',padx=3)
            self.custom_tiles.append(tile)
            if color.lower()==self.current:
                red,green,blue = (int(color[i:i+2],16) for i in (1,3,5))
                ink = '#111111' if red*.299+green*.587+blue*.114>145 else '#ffffff'
                tile.create_line(7,12,11,16,21,6,fill=ink,width=2,tags='selected')
            tile.color_tooltip = Tooltip(tile,color)
            tile.bind('<Button-1>',lambda e,t=tile:self.choose(t.cget('background')))
            tile.bind('<Return>',lambda e,t=tile:self.choose(t.cget('background')))
            tile.bind('<space>',lambda e,t=tile:self.choose(t.cget('background')))
        buttons = ttk.Frame(frame,padding=(12,0,12,10))
        buttons.pack(fill='x')
        self.apply_button = ttk.Button(buttons,text='Apply',command=self.apply)
        self.apply_button.pack(side='right')
        ttk.Button(buttons,text='Cancel',command=self.destroy).pack(side='right',padx=6)
        self.canvas.bind('<Motion>',self.hover)
        self.canvas.bind('<Button-1>',self.click)
        for key,step in [('Left',-1),('Right',1),('Up',-9),('Down',9)]:
            self.canvas.bind('<'+key+'>',lambda e,s=step:self.move(s))
        self.canvas.bind('<Return>',lambda e:self.choose(self.colors[self.index]))
        self.canvas.bind('<space>',lambda e:self.choose(self.colors[self.index]))
        self.bind('<Escape>',lambda e:self.destroy())
        self.bind('<ButtonPress-1>',self.outside,add='+')
        self.update_idletasks()
        x = max(0,min(anchor.winfo_rootx(),self.winfo_screenwidth()-self.winfo_reqwidth()))
        y = anchor.winfo_rooty()+anchor.winfo_height()
        if y+self.winfo_reqheight()>self.winfo_screenheight():
            y = max(0,anchor.winfo_rooty()-self.winfo_reqheight())
        self.geometry(f'+{x}+{y}')
        self.deiconify()
        self.lift()
        self.grab_set()
        self.canvas.focus_force()

    def _draw(self):
        self.canvas.delete('all')
        for index,color in enumerate(self.colors):
            row,col = divmod(index,9)
            x = self.PAD+col*(self.CELL_W+self.GAP); y = row*self.CELL_H
            right,bottom = x+self.CELL_W,y+self.CELL_H
            top_radius,bottom_radius = (10 if row==0 else 0),(10 if row==5 else 0)
            points = [x+top_radius,y,right-top_radius,y,right,y,right,y+top_radius,
                      right,bottom-bottom_radius,right,bottom,right-bottom_radius,bottom,
                      x+bottom_radius,bottom,x,bottom,x,bottom-bottom_radius,x,y+top_radius,x,y]
            self.canvas.create_polygon(points,smooth=True,splinesteps=12,fill=color,
                                       outline='#ededed',width=1)
            if color==self.current:
                red,green,blue = (int(color[i:i+2],16) for i in (1,3,5))
                ink = '#111111' if red*.299+green*.587+blue*.114>145 else '#ffffff'
                self.canvas.create_line(x+13,y+14,x+17,y+18,x+25,y+9,fill=ink,width=2)
            if index==self.index:
                self.canvas.create_rectangle(x+1,y+1,right-1,bottom-1,outline='#222222',width=2)

    def point(self, event):
        col = (event.x-self.PAD)//(self.CELL_W+self.GAP)
        row = event.y//self.CELL_H
        if 0<=col<9 and 0<=row<6 and (event.x-self.PAD)%(self.CELL_W+self.GAP)<self.CELL_W:
            return row*9+col

    def hover(self, event):
        index = self.point(event)
        if index is not None and index!=self.index:
            self.index = index
            self._draw()

    def click(self, event):
        index = self.point(event)
        if index is not None:
            self.choose(self.colors[index])
            return 'break'

    def move(self, step):
        self.index = max(0,min(len(self.colors)-1,self.index+step))
        self._draw()
        return 'break'

    def choose(self, color, custom=False):
        self.current = color.lower()
        if custom:
            self._new_custom_colors.add(self.current)
            self.custom_tiles[0].configure(background=color)
        self._custom = self.current in self._new_custom_colors
        for tile in self.custom_tiles:
            tile.delete('selected')
            color_value = tile.cget('background')
            tile.color_tooltip.text = color_value
            if color_value.lower()==self.current:
                red,green,blue = (int(color_value[i:i+2],16) for i in (1,3,5))
                ink = '#111111' if red*.299+green*.587+blue*.114>145 else '#ffffff'
                tile.create_line(7,12,11,16,21,6,fill=ink,width=2,tags='selected')
        self._draw()
        self.preview(color)
        return 'break'

    def apply(self):
        color, custom = self.current, self._custom
        self._finished = True
        self.destroy()
        self.command(color,custom)

    def destroy(self):
        if not self._finished:
            self._finished = True
            self.cancel()
        super().destroy()

    def custom(self):
        self.grab_release()
        self.withdraw()
        try:
            color = self.choose_custom(self.current)[1]
        finally:
            if self.winfo_exists():
                self.deiconify()
                self.lift()
                self.grab_set()
                self.canvas.focus_force()
        if color: self.choose(color,True)

    def outside(self, event):
        if not (self.winfo_rootx()<=event.x_root<self.winfo_rootx()+self.winfo_width()
                and self.winfo_rooty()<=event.y_root<self.winfo_rooty()+self.winfo_height()):
            self.destroy()
            return 'break'

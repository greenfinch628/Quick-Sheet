"""Event-driven dismissal for X11 native Tk menus on application focus loss."""
import tkinter as tk
import ctypes


class NativeMenuFocus:
    def __init__(self, owner):
        self.owner=owner
        self.pending=None
        # Windows owns its native menu activation loop; leave it untouched.
        if owner.tk.call('tk','windowingsystem')=='x11':
            # Menubar clones are separate Tk toplevels, so the main window's
            # binding alone misses FocusOut from the posted dropdown.
            owner.bind_all('<FocusOut>',self.focus_out,add='+')
            owner.bind_class('Menu','<FocusOut>',self.focus_out,add='+')
            self.events=X11MenuFocusEvents(owner,self.focus_out)
            owner.bind_class('Menu','<Map>',self.events.watch,add='+')

    def focus_out(self, event=None):
        if self.pending is None:
            self.pending=self.owner.after_idle(self.dismiss_if_external)

    def dismiss_if_external(self):
        self.pending=None
        app=self.owner
        try:
            # Use Tcl paths: native menubar clones have no Python widget object.
            # Any focus in this interpreter (including a submenu) is internal.
            if str(app.tk.call('focus','-displayof',app._w)):
                self.events.watch()
                return
            bar=str(app.tk.getvar('::tk::Priv(menuBar)'))
            popup=str(app.tk.getvar('::tk::Priv(popup)'))
            button=str(app.tk.getvar('::tk::Priv(postedMb)'))
            if button:
                menu=app.tk.call(button,'cget','-menu')
            elif popup:
                menu=popup
            elif bar:
                menu=app.tk.call(bar,'entrycget','active','-menu')
            else:
                return
            # Tk's normal cleanup unposts the cascade, clears its state and
            # releases/restores menu grabs. It uses no force-focus operation.
            app.tk.call('::tk::MenuUnpost',menu)
            if bar:
                app.tk.call(bar,'postcascade','')
                app.tk.call(bar,'activate','none')
        except tk.TclError:
            # Focus loss can coincide with destruction or ordinary menu cleanup.
            pass


class X11MenuFocusEvents:
    """Read menu FocusOut events that Tk filters while a global grab is active.

    A separate X connection selects FocusChangeMask on menu input-focus windows.
    Tk's file handler wakes on events; no timer or desktop polling is involved.
    """
    def __init__(self, owner, callback):
        self.owner=owner
        self.callback=callback
        self.display=None
        self.fd=None
        try:
            self.x=ctypes.CDLL('libX11.so.6')
            self.x.XOpenDisplay.argtypes=[ctypes.c_char_p]
            self.x.XOpenDisplay.restype=ctypes.c_void_p
            self.x.XConnectionNumber.argtypes=[ctypes.c_void_p]
            self.x.XConnectionNumber.restype=ctypes.c_int
            self.x.XSelectInput.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_long]
            self.x.XGetInputFocus.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong),ctypes.POINTER(ctypes.c_int)]
            self.x.XFlush.argtypes=[ctypes.c_void_p]
            self.x.XPending.argtypes=[ctypes.c_void_p]
            self.x.XNextEvent.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
            self.x.XCloseDisplay.argtypes=[ctypes.c_void_p]
            self.display=self.x.XOpenDisplay(None)
            if self.display:
                self.fd=self.x.XConnectionNumber(self.display)
                owner.createfilehandler(self.fd,tk.READABLE,self.readable)
                owner.bind('<Destroy>',self.destroy,add='+')
        except (OSError,AttributeError):
            self.destroy()

    def watch(self, event=None):
        if self.display and str(self.owner.tk.call('focus','-displayof',self.owner._w)):
            # X input focus can be on a native menu wrapper while Tk reports a
            # logical cloned-menu path. Subscribe to the actual focused window.
            focused=ctypes.c_ulong(); revert=ctypes.c_int()
            self.x.XGetInputFocus(self.display,ctypes.byref(focused),ctypes.byref(revert))
            if focused.value>1:
                self.x.XSelectInput(self.display,focused.value,1<<21)  # FocusChangeMask
                self.x.XFlush(self.display)

    def readable(self, fd, mask):
        event=(ctypes.c_long*24)()  # XEvent union (24 native longs)
        while self.display and self.x.XPending(self.display):
            self.x.XNextEvent(self.display,ctypes.byref(event))
            if ctypes.cast(event,ctypes.POINTER(ctypes.c_int))[0]==10:  # FocusOut
                self.callback()

    def destroy(self, event=None):
        if event is not None and event.widget is not self.owner: return
        if self.fd is not None:
            self.owner.deletefilehandler(self.fd)
            self.fd=None
        if self.display:
            self.x.XCloseDisplay(self.display)
            self.display=None

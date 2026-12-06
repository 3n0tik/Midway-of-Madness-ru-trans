"""Windows-only custom chrome; a native-frame fallback remains available."""
import ctypes
from ctypes import wintypes
import sys
import tkinter as tk

BG = '#22142e'
GOLD = '#c99b56'
LIGHT = '#f2d89d'

class MonitorInfo(ctypes.Structure):
    _fields_ = [('cbSize', wintypes.DWORD), ('rcMonitor', wintypes.RECT),
                ('rcWork', wintypes.RECT), ('dwFlags', wintypes.DWORD)]

class WindowChrome:
    def __init__(self, root, title, close):
        self.root, self.close = root, close
        self.active = False
        self.maximized = False
        self.restore_rect = None
        self.drag = None
        self.resize = None
        self.reapply = False
        self.bar = tk.Frame(root, bg=BG, highlightbackground=GOLD, highlightthickness=1)
        self.bar.pack(fill='x', side='top')
        art = getattr(root, '_carnival_art', {})
        if art:
            logo = tk.Label(self.bar, image=art['icon'], bg=BG)
            logo.pack(side='left', padx=(10, 4))
            self.bind_drag(logo)
        label = tk.Label(self.bar, text=title, bg=BG, fg=LIGHT,
                         font=('Georgia', 11, 'bold'), anchor='w', padx=8, pady=6)
        label.pack(side='left', fill='x', expand=True)
        self.bind_drag(label)
        self.bind_drag(self.bar)
        self.buttons = []
        for text, command, hint in (('—', self.minimize, 'Свернуть'),
                                     ('□', self.toggle_maximize, 'Развернуть'),
                                     ('×', self.close, 'Закрыть')):
            button = tk.Button(self.bar, text=text, command=command, bg=BG, fg=LIGHT,
                               activebackground='#4b2d49' if text != '×' else '#793c49',
                               activeforeground=LIGHT, font=('Segoe UI', 13),
                               width=4, relief='flat', borderwidth=0, takefocus=True)
            button.pack(side='left', fill='y')
            self.buttons.append(button)
        self.grip = tk.Label(root, text='◢', bg=BG, fg=GOLD,
                             cursor='size_nw_se', font=('Segoe UI', 12))
        self.grip.bind('<ButtonPress-1>', self.resize_start)
        self.grip.bind('<B1-Motion>', self.resize_move)
        root.bind('<Map>', self.on_map, add='+')
        root.bind('<Alt-F4>', self.on_close, add='+')
        root.bind('<Control-Shift-F11>', self.toggle_native, add='+')
        root.after_idle(self.enable)

    def bind_drag(self, widget):
        widget.bind('<ButtonPress-1>', self.drag_start)
        widget.bind('<B1-Motion>', self.drag_move)
        widget.bind('<Double-Button-1>', self.double_click)

    def user32(self):
        api = ctypes.windll.user32
        api.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        api.GetAncestor.restype = wintypes.HWND
        api.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        api.GetWindowLongW.restype = ctypes.c_long
        api.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        api.SetWindowLongW.restype = ctypes.c_long
        api.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        api.GetWindowRect.restype = wintypes.BOOL
        api.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                     ctypes.c_int, ctypes.c_int, wintypes.UINT]
        api.SetWindowPos.restype = wintypes.BOOL
        api.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
        api.MonitorFromWindow.restype = wintypes.HANDLE
        api.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MonitorInfo)]
        api.GetMonitorInfoW.restype = wintypes.BOOL
        return api

    def hwnd(self):
        return self.user32().GetAncestor(self.root.winfo_id(), 2)

    def enable(self):
        if self.active or self.root.state() != 'normal':
            return
        try:
            self.root.update_idletasks()
            self.root.overrideredirect(True)
            self.root.update_idletasks()
            api, hwnd = self.user32(), self.hwnd()
            if not hwnd:
                raise OSError('Missing window handle')
            # Keep the borderless top-level visible to the taskbar and Alt+Tab.
            exstyle = api.GetWindowLongW(hwnd, -20)
            api.SetWindowLongW(hwnd, -20, (exstyle | 0x40000) & ~0x80)
            api.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x37)
            self.active = True
            self.grip.place(relx=1, rely=1, anchor='se')
            self.root.event_generate('<<ChromeChanged>>', when='tail')
        except (OSError, AttributeError, tk.TclError):
            self.native()

    def native(self):
        self.active = False
        self.reapply = False
        self.maximized = False
        self.grip.place_forget()
        self.bar.pack_forget()
        self.root.overrideredirect(False)
        self.root.event_generate('<<ChromeChanged>>', when='tail')

    def toggle_native(self, event=None):
        if self.active:
            if self.maximized:
                self.toggle_maximize()
            self.native()
        else:
            children = self.root.pack_slaves()
            if children:
                self.bar.pack(side='top', fill='x', before=children[0])
            else:
                self.bar.pack(side='top', fill='x')
            self.enable()
        return 'break'

    def rect(self):
        r = wintypes.RECT()
        if not self.user32().GetWindowRect(self.hwnd(), ctypes.byref(r)):
            raise OSError('Cannot read window rectangle')
        return r.left, r.top, r.right-r.left, r.bottom-r.top

    def move(self, x, y, w, h):
        if not self.user32().SetWindowPos(self.hwnd(), None, int(x), int(y), int(w), int(h), 0x14):
            raise OSError('Cannot move window')

    def minimize(self):
        if not self.active:
            self.root.iconify()
            return
        try:
            if self.maximized:
                self.toggle_maximize()
            self.active = False
            self.reapply = True
            self.grip.place_forget()
            self.root.overrideredirect(False)
            self.root.iconify()
        except (OSError, tk.TclError):
            self.native()

    def on_map(self, event):
        if event.widget is self.root and self.reapply and self.root.state() == 'normal':
            self.reapply = False
            self.root.after_idle(self.enable)

    def toggle_maximize(self):
        if not self.active:
            return
        try:
            if self.maximized:
                self.move(*self.restore_rect)
                self.maximized = False
                self.buttons[1].configure(text='□')
                self.grip.place(relx=1, rely=1, anchor='se')
            else:
                self.restore_rect = self.rect()
                info = MonitorInfo()
                info.cbSize = ctypes.sizeof(info)
                api = self.user32()
                monitor = api.MonitorFromWindow(self.hwnd(), 2)
                if not api.GetMonitorInfoW(monitor, ctypes.byref(info)):
                    raise OSError('Cannot read monitor work area')
                r = info.rcWork
                self.move(r.left, r.top, r.right-r.left, r.bottom-r.top)
                self.maximized = True
                self.buttons[1].configure(text='❐')
                self.grip.place_forget()
        except (OSError, tk.TclError):
            self.native()

    def double_click(self, event):
        self.drag = None
        self.toggle_maximize()
        return 'break'

    def drag_start(self, event):
        if self.active and not self.maximized:
            try:
                self.drag = (event.x_root, event.y_root, self.rect())
            except OSError:
                self.native()

    def drag_move(self, event):
        if self.active and not self.maximized and self.drag:
            px, py, (x, y, w, h) = self.drag
            try:
                self.move(x + event.x_root-px, y + event.y_root-py, w, h)
            except OSError:
                self.native()

    def resize_start(self, event):
        if self.active and not self.maximized:
            try:
                self.resize = (event.x_root, event.y_root, self.rect())
            except OSError:
                self.native()

    def resize_move(self, event):
        if self.active and not self.maximized and self.resize:
            px, py, (x, y, w, h) = self.resize
            minimum_w, minimum_h = self.root.minsize()
            try:
                self.move(x, y, max(minimum_w, w + event.x_root-px),
                          max(minimum_h, h + event.y_root-py))
            except OSError:
                self.native()

    def on_close(self, event):
        self.close()
        return 'break'

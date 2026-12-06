"""Windows-only custom chrome; a native-frame fallback remains available."""
import ctypes
from ctypes import wintypes
import sys
import logging
import tkinter as tk

BG = '#22142e'
GOLD = '#c99b56'
LIGHT = '#f2d89d'
GWL_STYLE = -16
GWL_EXSTYLE = -20
WS_CAPTION = 0x00C00000
WS_SYSMENU = 0x00080000
WS_MINIMIZEBOX = 0x00020000
WS_MAXIMIZEBOX = 0x00010000
WS_THICKFRAME = 0x00040000
WS_EX_APPWINDOW = 0x00040000
WS_EX_TOOLWINDOW = 0x00000080
FRAME_CHANGED = 0x0037  # NOMOVE | NOSIZE | NOZORDER | NOACTIVATE | FRAMECHANGED

WM_NCCALCSIZE = 0x0083
WM_NCHITTEST = 0x0084
WM_NCDESTROY = 0x0082
HTCLIENT = 1

def chrome_styles(style, exstyle):
    # Keep the native overlapped-window style, including WS_CAPTION.
    # The subclass removes the non-client area instead of invalidating
    # the combination of caption, system menu and minimize/maximize flags.
    return style, (exstyle | WS_EX_APPWINDOW) & ~WS_EX_TOOLWINDOW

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
        self.original_styles = None
        self.wanted = True
        self.last_error = None
        self._subclass = None
        self._subclass_hwnd = None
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
        api.IsWindowVisible.argtypes = [wintypes.HWND]
        api.IsWindowVisible.restype = wintypes.BOOL
        api.IsZoomed.argtypes = [wintypes.HWND]
        api.IsZoomed.restype = wintypes.BOOL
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
        # wm frame is the actual Win32 top-level wrapper, not the Tk child.
        frame = self.root.tk.call('wm', 'frame', self.root._w)
        try:
            hwnd = int(str(frame), 0)
        except (TypeError, ValueError):
            hwnd = 0
        return self.user32().GetAncestor(hwnd or self.root.winfo_id(), 2)

    def shell_styles(self, exstyle):
        api, hwnd = self.user32(), self.hwnd()
        if not hwnd:
            raise OSError('Missing window handle')
        api.SetWindowLongW(hwnd, GWL_EXSTYLE, exstyle)
        actual = api.GetWindowLongW(hwnd, GWL_EXSTYLE)
        mask = WS_EX_APPWINDOW | WS_EX_TOOLWINDOW
        if actual & mask != exstyle & mask:
            raise OSError(f'Could not set shell flags: expected {exstyle & mask:#x}, got {actual & mask:#x}')

    def refresh_frame(self):
        if not self.user32().SetWindowPos(self.hwnd(), None, 0, 0, 0, 0, FRAME_CHANGED):
            raise OSError('Could not refresh window frame')

    def install_subclass(self, hwnd):
        # Install on the GUI thread only. comctl32 manages the subclass
        # chain; no replacement of Tk's own window procedure is needed.
        comctl = ctypes.windll.comctl32
        result_type = ctypes.c_ssize_t
        proc_type = ctypes.WINFUNCTYPE(result_type, wintypes.HWND, wintypes.UINT,
                                       wintypes.WPARAM, wintypes.LPARAM,
                                       ctypes.c_size_t, ctypes.c_size_t)
        comctl.SetWindowSubclass.argtypes = [wintypes.HWND, proc_type, ctypes.c_size_t, ctypes.c_size_t]
        comctl.SetWindowSubclass.restype = wintypes.BOOL
        comctl.RemoveWindowSubclass.argtypes = [wintypes.HWND, proc_type, ctypes.c_size_t]
        comctl.RemoveWindowSubclass.restype = wintypes.BOOL
        comctl.DefSubclassProc.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        comctl.DefSubclassProc.restype = result_type
        api = self.user32()

        @proc_type
        def callback(window, message, wparam, lparam, subclass_id, ref_data):
            if message == WM_NCCALCSIZE:
                # The custom Tk header occupies the full client area.
                # An OS-maximized window must not cover the taskbar.
                if lparam and api.IsZoomed(window):
                    info = MonitorInfo()
                    info.cbSize = ctypes.sizeof(info)
                    monitor = api.MonitorFromWindow(window, 2)
                    if api.GetMonitorInfoW(monitor, ctypes.byref(info)):
                        target = ctypes.cast(lparam, ctypes.POINTER(wintypes.RECT))
                        target.contents = info.rcWork
                return 0
            if message == WM_NCHITTEST:
                # Let the real Tk controls receive clicks, including the
                # custom resize grip and the three window buttons.
                return HTCLIENT
            if message == WM_NCDESTROY:
                comctl.RemoveWindowSubclass(window, callback, subclass_id)
            return comctl.DefSubclassProc(window, message, wparam, lparam)

        self._subclass = callback
        self._subclass_hwnd = hwnd
        if not comctl.SetWindowSubclass(hwnd, callback, 1, 0):
            self._subclass = None
            self._subclass_hwnd = None
            raise OSError('SetWindowSubclass failed')

    def remove_subclass(self):
        if self._subclass is not None:
            # Keep the Python callback alive until removal has completed.
            if not ctypes.windll.comctl32.RemoveWindowSubclass(self._subclass_hwnd, self._subclass, 1):
                raise OSError('RemoveWindowSubclass failed')
            self._subclass = None
            self._subclass_hwnd = None

    def enable(self):
        if self.active or not self.wanted or self.root.state() != 'normal' or not self.root.winfo_ismapped():
            return
        try:
            api, hwnd = self.user32(), self.hwnd()
            if not hwnd or not api.IsWindowVisible(hwnd):
                raise OSError('Missing or invisible top-level window')
            self.original_styles = (api.GetWindowLongW(hwnd, GWL_STYLE),
                                    api.GetWindowLongW(hwnd, GWL_EXSTYLE))
            self.shell_styles(chrome_styles(*self.original_styles)[1])
            self.install_subclass(hwnd)
            self.refresh_frame()
            self.active = True
            self.last_error = None
            self.grip.place(relx=1, rely=1, anchor='se')
            self.root.event_generate('<<ChromeChanged>>', when='tail')
        except (OSError, AttributeError, tk.TclError) as error:
            self.last_error = str(error)
            logging.warning('Custom Windows frame: %s', error)
            self.native()

    def native(self):
        self.wanted = False
        self.active = False
        self.maximized = False
        self.grip.place_forget()
        self.bar.pack_forget()
        original, self.original_styles = self.original_styles, None
        try:
            self.remove_subclass()
            if original is not None:
                current = self.user32().GetWindowLongW(self.hwnd(), GWL_EXSTYLE)
                mask = WS_EX_APPWINDOW | WS_EX_TOOLWINDOW
                self.shell_styles((current & ~mask) | (original[1] & mask))
                self.refresh_frame()
        except (OSError, AttributeError, tk.TclError) as error:
            self.last_error = str(error)
            logging.warning('Restore native Windows frame: %s', error)
        self.root.event_generate('<<ChromeChanged>>', when='tail')

    def toggle_native(self, event=None):
        if self.active:
            if self.maximized:
                self.toggle_maximize()
            self.native()
        else:
            self.wanted = True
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
        # The window is managed by Windows, so normal Tk minimization works.
        try:
            self.root.iconify()
        except tk.TclError:
            self.native()

    def on_map(self, event):
        if event.widget is self.root and self.wanted:
            self.root.after_idle(self.ensure_styles if self.active else self.enable)

    def ensure_styles(self):
        if not self.active or self.root.state() == 'iconic':
            return
        try:
            api, hwnd = self.user32(), self.hwnd()
            if hwnd != self._subclass_hwnd:
                raise OSError('Native window handle changed unexpectedly')
            current = api.GetWindowLongW(hwnd, GWL_EXSTYLE)
            desired = chrome_styles(0, current)[1]
            if current != desired:
                self.shell_styles(desired)
            self.root.event_generate('<<ChromeChanged>>', when='tail')
        except (OSError, AttributeError, tk.TclError) as error:
            self.last_error = str(error)
            logging.warning('Refresh Windows shell flags: %s', error)
            self.native()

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

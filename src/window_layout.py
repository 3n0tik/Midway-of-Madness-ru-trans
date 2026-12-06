"""Screen-aware starting geometry and responsive layout rules."""
import ctypes
from ctypes import wintypes
import sys

def work_area(root):
    # Primary display work area, excluding the taskbar. Tk and user32 use
    # the process's existing DPI-awareness context; don't change it here.
    if sys.platform == 'win32':
        try:
            rect = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(rect), 0):
                if rect.right > rect.left and rect.bottom > rect.top:
                    return rect.left, rect.top, rect.right, rect.bottom
        except (AttributeError, OSError):
            pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()

def initial_geometry(area, *, native_frame=True):
    left, top, right, bottom = area
    available_w, available_h = right-left, bottom-top
    margin_w = 32
    # Reserve room for the native title bar until custom chrome is enabled.
    margin_h = 64 if native_frame else 32
    width = min(1200, max(1, available_w-margin_w))
    height = min(900, max(1, available_h-margin_h))
    x = left + max(0, (available_w-width)//2)
    y = top + max(0, (available_h-height-(32 if native_frame else 0))//2)
    minimum = min(980, width), min(600, height)
    return (width, height, x, y), minimum

def layout_mode(width, height):
    return width < 1080, height < 850

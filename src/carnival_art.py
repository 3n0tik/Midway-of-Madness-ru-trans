"""Artwork-backed Tk theme. External PNG assets are optional; no executable code is loaded."""
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk
from .runtime import resource_root

SIZES = {'mascot': (280, 476), 'banner': (500, 100), 'panel': (128, 80),
         'metric': (128, 80), 'button': (96, 44), 'primary': (96, 44),
         'danger': (96, 44), 'hover': (96, 44), 'disabled': (96, 44),
         'tab': (96, 44), 'tab_active': (96, 44), 'icon': (32, 25)}

def directories():
    # Prefer the exact theme shipped with this version of the executable.
    yield resource_root() / 'MidwayTheme'
    if getattr(sys, 'frozen', False):
        yield Path(sys.executable).resolve().parent / 'MidwayTheme'

def load(root, *, bundled_only=False):
    candidates = (resource_root() / 'MidwayTheme',) if bundled_only else directories()
    for directory in candidates:
        try:
            images = {}
            for name, size in SIZES.items():
                path = directory / (name + '.png')
                if not path.is_file() or path.stat().st_size > 2_000_000:
                    raise ValueError('Missing or oversized artwork')
                image = tk.PhotoImage(master=root, file=str(path))
                if (image.width(), image.height()) != size:
                    raise ValueError('Unexpected artwork size')
                images[name] = image
            return images
        except (OSError, ValueError, tk.TclError):
            continue
    return {}

def _image_element(style, element, normal, states=(), border=(10, 8, 10, 8)):
    style.element_create(element, 'image', normal, *states,
                         border=border, sticky='nsew')

def apply(root, style, art):
    if not art:
        return
    root.iconphoto(True, art['icon'])
    for prefix, image in (('', 'button'), ('Primary.', 'primary'), ('Danger.', 'danger')):
        element = 'Art' + prefix.replace('.', '') + '.Button.border'
        _image_element(style, element, art[image], (('disabled', art['disabled']), ('active', art['hover'])))
        style.layout(prefix+'TButton', [(element, {'sticky':'nsew','children':[
            ('Button.focus', {'sticky':'nsew','children':[
                ('Button.padding', {'sticky':'nsew','children':[('Button.label', {'sticky':'nsew'})]})]})]})])
        style.configure(prefix+'TButton', padding=(7, 2))
    _image_element(style, 'Art.Notebook.tab', art['tab'], (('selected', art['tab_active']), ('active', art['hover'])))
    style.layout('TNotebook.Tab', [('Art.Notebook.tab', {'sticky':'nsew','children':[
        ('Notebook.padding', {'sticky':'nsew','children':[('Notebook.focus', {'sticky':'nsew','children':[
            ('Notebook.label', {'sticky':''})]})]})]})])
    style.configure('TNotebook.Tab', padding=(14, 4))
    # The tiny tile repeats its brass rivets on long panels and child widgets
    # cover the wood with solid strips. Use a single clean brass frame here;
    # keep the illustrated texture on the unobstructed metric plates and buttons.
    style.configure('TLabelframe', background='#133230', bordercolor='#a17b48',
                    lightcolor='#a17b48', darkcolor='#60432c', borderwidth=1,
                    relief='solid')
    style.configure('TLabelframe.Label', background='#160f23', foreground='#f2d89d')
    style.configure('Panel.TFrame', background='#133230')
    style.configure('Panel.TLabel', background='#133230', foreground='#eee8df')
    style.configure('Panel.TCheckbutton', background='#133230', foreground='#eee8df')
    style.map('Panel.TCheckbutton', background=[('active', '#133230')])

def nine_slice(master, source, width, height, border=13):
    """Tile the center/edge patches while retaining intact ornamental corners."""
    width, height = max(2*border+1, width), max(2*border+1, height)
    image = tk.PhotoImage(master=master, width=width, height=height)
    sx = (0, border, source.width()-border, source.width())
    sy = (0, border, source.height()-border, source.height())
    dx = (0, border, width-border, width)
    dy = (0, border, height-border, height)
    for i in range(3):
        for j in range(3):
            master.tk.call(str(image), 'copy', str(source), '-from',
                           sx[i],sy[j],sx[i+1],sy[j+1], '-to',
                           dx[i],dy[j],dx[i+1],dy[j+1])
    return image

def banner(parent, art):
    c = tk.Canvas(parent, height=100, background='#160f23', highlightthickness=0)
    def draw(event):
        w,h = event.width,event.height
        c.delete('all')
        c.create_image(w, h//2, image=art['banner'], anchor='e')
        c.create_rectangle(1,1,w-2,h-2,outline='#c99b56',width=2)
        c.create_rectangle(4,4,w-5,h-5,outline='#765034')
        c.create_rectangle(15,9,min(w-15,410),h-9,fill='#160f23',outline='')
        compact = h < 90
        c.create_text(24,10 if compact else 18,text='Балаган безумия',font=('Georgia',20 if compact else 24,'bold'),fill='#f2d89d',anchor='nw')
        c.create_text(26,46 if compact else 66,text='Midway RU  •  сборка и проверка локализации',
                      font=('Segoe UI',10),fill='#ddd0de',anchor='nw')
    c.bind('<Configure>',draw)
    return c

def mascot(parent, art):
    c = tk.Canvas(parent, width=210, height=324, background='#160f23', highlightthickness=0)
    c.art = art['mascot'].zoom(2).subsample(3)
    c.small_art = art['mascot'].subsample(2)
    def draw(event):
        c.delete('all')
        image = c.small_art if event.height < 320 or event.width < 190 else c.art
        c.create_image(event.width//2, event.height//2, image=image)
        c.create_rectangle(2,2,event.width-3,event.height-3,outline='#c99b56',width=2)
    c.bind('<Configure>',draw)
    return c

def metric(parent,label,variable,symbol,art):
    c = tk.Canvas(parent,width=165,height=80,background='#160f23',highlightthickness=0)
    def draw(*_):
        if not c.winfo_exists():
            return
        w,h = c.winfo_width(),c.winfo_height()
        if w<30 or h<30:
            return
        c.delete('all')
        c.plate = nine_slice(c,art['metric'],w,h)
        c.create_image(0,0,image=c.plate,anchor='nw')
        compact = h < 75
        center = h//2
        c.create_oval(12,center-19,50,center+19,fill='#17252b',outline='#e3b46e',width=2)
        c.create_text(31,center,text=symbol,fill='#f2d89d',font=('Georgia',17,'bold'))
        c.create_text(60,9 if compact else 14,text=label,fill='#eee8df',font=('Segoe UI',9),anchor='nw')
        c.create_text(60,25 if compact else 34,text=variable.get(),fill='#f2d89d',font=('Georgia',18 if compact else 21,'bold'),anchor='nw')
    c.bind('<Configure>',draw)
    token=variable.trace_add('write',draw)
    def cleanup(event):
        if event.widget is c:
            variable.trace_remove('write',token)
    c.bind('<Destroy>',cleanup)
    return c

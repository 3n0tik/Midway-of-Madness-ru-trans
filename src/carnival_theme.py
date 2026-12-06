"""Original, dependency-free carnival decoration for the Tk desktop manager."""
import math
import tkinter as tk
from tkinter import ttk
from . import carnival_art

BG = '#160f23'
PURPLE = '#2c1b3d'
TEAL = '#153b39'
FIELD = '#151d29'
GOLD = '#c99b56'
LIGHT = '#f2d89d'
TEXT = '#eee8df'
MUTED = '#bdb2c5'

def configure(root):
    root.configure(background=BG)
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('.', background=BG, foreground=TEXT, bordercolor=GOLD,
                    lightcolor=GOLD, darkcolor='#69482e', troughcolor=FIELD)
    style.configure('TFrame', background=BG)
    style.configure('TLabel', background=BG, foreground=TEXT)
    style.configure('TButton', background=PURPLE, foreground=LIGHT, padding=(9, 7),
                    borderwidth=1, focuscolor=LIGHT, font=('Segoe UI', 10, 'bold'))
    style.map('TButton', background=[('disabled', '#292432'), ('pressed', '#4c3258'),
                                    ('active', '#493454')], foreground=[('disabled', '#958c9e')])
    style.configure('Primary.TButton', background='#225047', foreground=LIGHT,
                    bordercolor='#e7b66b', lightcolor='#e7b66b', darkcolor='#76512d')
    style.map('Primary.TButton', background=[('disabled', '#293b38'), ('pressed', '#183d37'),
                                            ('active', '#356b57')])
    style.configure('Danger.TButton', background='#422635', foreground='#f3c9b9')
    style.map('Danger.TButton', background=[('disabled', '#292432'), ('active', '#63374b')])
    style.configure('TEntry', fieldbackground=FIELD, foreground=TEXT, insertcolor=TEXT,
                    padding=5, bordercolor='#95744c')
    style.map('TEntry', fieldbackground=[('disabled', '#2a2635')])
    style.configure('TCheckbutton', background=BG, foreground=TEXT, indicatorcolor=FIELD)
    style.map('TCheckbutton', background=[('active', BG)],
              indicatorcolor=[('selected', GOLD)], foreground=[('disabled', '#958c9e')])
    style.configure('TNotebook', background=BG, bordercolor='#805c3b', borderwidth=1)
    style.configure('TNotebook.Tab', padding=(19, 9), background=PURPLE,
                    foreground=MUTED, font=('Segoe UI', 11, 'bold'))
    style.map('TNotebook.Tab', background=[('selected', TEAL), ('active', '#44304f')],
              foreground=[('selected', LIGHT)])
    style.configure('TLabelframe', background=BG, bordercolor=GOLD, borderwidth=1,
                    relief='solid')
    style.configure('TLabelframe.Label', background=BG, foreground=LIGHT,
                    font=('Georgia', 12, 'bold'))
    style.configure('Horizontal.TProgressbar', background=GOLD, troughcolor=FIELD,
                    bordercolor='#805c3b', lightcolor=LIGHT, darkcolor='#805c3b')
    style.configure('Vertical.TScrollbar', background=PURPLE, troughcolor=FIELD)
    root._carnival_art = carnival_art.load(root)
    carnival_art.apply(root, style, root._carnival_art)
    return style

def _star(canvas, x, y, r, color):
    canvas.create_polygon(x, y-r, x+r*.25, y-r*.25, x+r, y, x+r*.25, y+r*.25,
                          x, y+r, x-r*.25, y+r*.25, x-r, y, x-r*.25, y-r*.25,
                          fill=color, outline='')

def _frame(canvas, w, h):
    canvas.create_rectangle(1, 1, w-2, h-2, outline='#6b462d', width=2)
    canvas.create_rectangle(4, 4, w-5, h-5, outline=GOLD)
    for x in (8, w-9):
        for y in (8, h-9):
            canvas.create_oval(x-3, y-3, x+3, y+3, fill=GOLD, outline='#795236')

def banner(parent):
    """Responsive night carnival panorama; no embedded fonts or game assets."""
    art = getattr(parent.winfo_toplevel(), '_carnival_art', {})
    if art:
        return carnival_art.banner(parent, art)
    c = tk.Canvas(parent, height=100, background=BG, highlightthickness=0)
    def draw(event):
        w, h = event.width, event.height
        c.delete('all')
        for i in range(28):
            t = i / 27
            color = '#%02x%02x%02x' % (int(20+19*t), int(15+9*t), int(36+23*t))
            c.create_rectangle(0, i*h/28, w, (i+1)*h/28+1, fill=color, outline='')
        for i in range(42):
            x = (i*127+43) % max(w, 1)
            y = 8+(i*29)%65
            _star(c, x, y, 1+(i%3)*.65, '#b7a2c6' if i%4 else '#f7d99a')
        moonx = w*.74
        c.create_oval(moonx-23, 9, moonx+23, 55, fill='#5a74a7', outline='#99b3e4', width=2)
        c.create_oval(moonx-14, 17, moonx+5, 37, fill='#6d86b5', outline='')
        for center, peak, width in ((.49, 39, 88), (.60, 16, 135), (.76, 43, 82), (.90, 27, 105)):
            x = w*center
            c.create_polygon(x-width/2, h-6, x-width*.38, peak+31, x, peak,
                             x+width*.38, peak+31, x+width/2, h-6,
                             fill='#352044', outline='#af7950', width=1)
            c.create_polygon(x, peak, x-width*.18, peak+32, x-width*.24, h-6,
                             x+width*.15, h-6, x+width*.12, peak+31,
                             fill='#713552', outline='')
            c.create_line(x, peak, x, max(4, peak-12), fill=GOLD)
            c.create_polygon(x, max(4,peak-12), x+19, max(6,peak-7), x, peak-2, fill='#ad4257', outline='')
        for i in range(21):
            x = w*.43 + i*w*.53/20
            y = 18+18*math.sin(i*math.pi/20)
            c.create_oval(x-2, y-2, x+2, y+2, fill='#ffdc91', outline='')
        c.create_polygon(0, 0, w*.12, 0, 42, 44, 9, h-9, 0, h, fill='#492144', outline='')
        c.create_line(w*.12, 1, 42, 44, 9, h-9, fill=GOLD, width=2, smooth=True)
        # Keep the text zone visually quiet and legible.
        c.create_rectangle(20, 15, min(w*.47, 510), h-15, fill=BG, outline='')
        c.create_text(32, 29, text='Балаган безумия', anchor='nw',
                      font=('Georgia', 23, 'bold'), fill=LIGHT)
        c.create_text(34, 73, text='MIDWAY RU  /  МЕНЕДЖЕР ЛОКАЛИЗАЦИИ',
                      anchor='nw', font=('Segoe UI', 9, 'bold'), fill=MUTED)
        _frame(c, w, h)
    c.bind('<Configure>', draw)
    return c

def mascot(parent):
    """Hand-drawn original mechanical jester on a carnival pedestal."""
    art = getattr(parent.winfo_toplevel(), '_carnival_art', {})
    if art:
        return carnival_art.mascot(parent, art)
    c = tk.Canvas(parent, width=205, height=310, bg=BG, highlightthickness=0)
    def draw(event):
        w, h = event.width, event.height
        c.delete('all')
        for i in range(14):
            r = 1-i/15
            c.create_oval(w*.5-w*.49*r, h*.43-h*.40*r, w*.5+w*.49*r, h*.43+h*.40*r,
                          fill='#%02x%02x%02x' % (28+i*3, 17+i, 45+i*3), outline='')
        sx, sy = w/205, h/330
        def xy(coords):
            return [n*(sx if i%2==0 else sy) for i,n in enumerate(coords)]
        def poly(coords, fill, outline=GOLD, width=1):
            c.create_polygon(*xy(coords), fill=fill, outline=outline, width=width)
        def oval(coords, fill, outline=GOLD, width=1):
            c.create_oval(*xy(coords), fill=fill, outline=outline, width=width)
        def line(coords, fill, width=1):
            c.create_line(*xy(coords), fill=fill, width=width, capstyle='round', joinstyle='round')
        for x,y in ((24,49),(177,67),(37,136),(169,169),(22,216),(181,225)):
            _star(c,x*sx,y*sy,3,'#caa3ef')
        oval((30,258,175,310),'#1c142d','#886044',2)
        poly((30,270,175,270,168,301,37,301),'#452342',GOLD)
        for i in range(5):
            x=37+i*26
            poly((x,273,x+13,296,x+26,273),'#b27545','#dbab6c')
        oval((30,251,175,278),'#32445b','#e2b56c',2)
        oval((42,255,163,271),'#755b93','#bda8dc')
        # Legs, arms, segmented torso.
        for points in ((85,194,71,229,64,250),(119,194,133,229,142,250)):
            line(points,'#272b41',16)
            line(points,'#8a85aa',7)
        for points in ((75,127,49,152,34,185),(130,127,155,152,172,184)):
            line(points,'#222838',16)
            line(points,'#8784ac',7)
        for x,y in ((50,152),(155,152),(71,229),(133,229),(34,185),(172,184)):
            oval((x-7,y-7,x+7,y+7),'#80799d','#d5badb')
        for x in (55,133):
            poly((x,245,x+19,245,x+25,256,x-5,256),'#302638','#a88caa')
        poly((81,119,124,119,135,150,119,193,85,193,70,150),'#292d43','#b69bc6',2)
        poly((82,128,103,145,124,128,116,173,91,173),'#674d7c','#a889b8')
        oval((91,150,114,173),'#172735','#e1b06d',2)
        oval((98,157,107,166),'#8ff5ed','#baf8ed')
        line((103,118,103,108),'#a7a0bd',9)
        # Jester hat and mask.
        poly((70,83,56,52,68,31,96,55,103,71,111,55,139,31,150,52,136,83),
             '#912b49','#d7a464',2)
        poly((70,83,56,52,68,31,81,62,103,71,96,85),'#bc4059','#f4bd78')
        poly((103,71,111,55,139,31,129,62,136,83,110,85),'#6b2141','#d7a464')
        oval((49,45,63,59),'#d0a15b','#ffe3a2',2)
        oval((143,45,157,59),'#d0a15b','#ffe3a2',2)
        poly((70,78,87,68,119,68,136,78,132,108,116,125,90,125,74,108),
             '#a29bb8','#e1cce3',2)
        poly((75,85,94,81,101,93,95,101,77,98),'#343756','#635c80')
        poly((105,93,112,81,131,85,129,98,111,101),'#343756','#635c80')
        oval((82,86,94,97),'#c9e7ff','#f4f4ff')
        oval((112,86,124,97),'#c9e7ff','#f4f4ff')
        poly((103,93,97,105,109,105),'#d7c4e0','#8c7c9f')
        poly((82,107,124,107,116,119,90,119),'#211a35','#6c557a')
        for i in range(5):
            line((91+i*6,108,91+i*6,115),'#e2d9ed',2)
        c.create_text(w/2, h-10, text='МЕХАНИЧЕСКИЙ ШУТ', anchor='s',
                      fill=LIGHT, font=('Georgia', 9, 'bold'))
        _frame(c,w,h)
    c.bind('<Configure>', draw)
    return c

def metric(parent, label, variable, symbol):
    art = getattr(parent.winfo_toplevel(), '_carnival_art', {})
    if art:
        return carnival_art.metric(parent, label, variable, symbol, art)
    outer = tk.Frame(parent, bg=GOLD, padx=1, pady=1)
    inner = tk.Frame(outer, bg=TEAL, padx=10, pady=8,
                     highlightbackground='#6f543c', highlightthickness=1)
    inner.pack(fill='both', expand=True)
    medallion = tk.Canvas(inner, width=42, height=42, bg=TEAL, highlightthickness=0)
    medallion.pack(side='left', padx=(0,8))
    medallion.create_oval(2,2,40,40, fill='#17252b', outline=GOLD, width=2)
    medallion.create_text(21,21,text=symbol,fill=LIGHT,font=('Georgia',17,'bold'))
    labels = tk.Frame(inner,bg=TEAL)
    labels.pack(side='left',fill='x',expand=True)
    tk.Label(labels,text=label,bg=TEAL,fg=TEXT,font=('Segoe UI',9)).pack(anchor='w')
    tk.Label(labels,textvariable=variable,bg=TEAL,fg=LIGHT,font=('Georgia',21,'bold')).pack(anchor='w')
    return outer

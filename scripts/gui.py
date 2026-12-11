#!/usr/bin/env python3
"""Russian desktop interface for building and testing packages outside Dota 2."""
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
import threading
import webbrowser
import tkinter as tk
from tkinter import font as tkfont
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.gui_actions import run_action
from src.selftest import selftest
from src.version import VERSION
from src.release_check import RELEASES_URL
from src import carnival_theme as carnival
from datetime import datetime
from src.window_chrome import WindowChrome
from src.window_layout import work_area, initial_geometry, layout_mode

class ScrollPane(ttk.Frame):
    """Scroll ordinary child widgets inside a clipped viewport, not a Canvas."""
    def __init__(self, parent):
        super().__init__(parent)
        self.viewport = tk.Frame(self, background=carnival.BG, width=1, height=1)
        self.bar = ttk.Scrollbar(self, orient='vertical', command=self.scroll)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, minsize=self.bar.winfo_reqwidth())
        self.rowconfigure(0, weight=1)
        self.viewport.grid(row=0, column=0, sticky='nsew')
        self.content = ttk.Frame(self.viewport, padding=(2, 2, 6, 2))
        self.content.place(x=0, y=0, relwidth=1)
        self.offset = 0
        self._refresh_job = None
        self.viewport.bind('<Configure>', self.schedule_refresh, add='+')
        self.viewport.bind('<Map>', self.schedule_refresh, add='+')
        self.content.bind('<Configure>', self.schedule_refresh, add='+')
        self.viewport.bind('<MouseWheel>', self._wheel)
        self.content.bind('<MouseWheel>', self._wheel)

    def schedule_refresh(self, event=None):
        if self._refresh_job is None:
            self._refresh_job = self.after_idle(self.refresh_visible)

    def refresh_visible(self):
        self._refresh_job = None
        if not self.viewport.winfo_ismapped():
            return
        height = max(1, self.viewport.winfo_height())
        total = max(1, self.content.winfo_reqheight())
        self.offset = max(0, min(self.offset, total-height))
        # Ordinary child frames are clipped by their real parent window.
        # No Canvas window item or detach/reattach operation is involved.
        self.content.place_configure(y=-self.offset)
        if total > height:
            self.bar.grid(row=0, column=1, sticky='ns')
            self.bar.set(self.offset/total, min(1, (self.offset+height)/total))
        else:
            self.bar.grid_remove()
            self.bar.set(0, 1)

    def scroll(self, *args):
        total = max(1, self.content.winfo_reqheight())
        height = max(1, self.viewport.winfo_height())
        if args[0] == 'moveto':
            self.offset = round(float(args[1])*total)
        elif args[0] == 'scroll':
            step = 32 if args[2] == 'units' else max(32, height-32)
            self.offset += int(args[1])*step
        self.refresh_visible()

    def scroll_to(self, fraction):
        self.scroll('moveto', fraction)

    def _wheel(self, event):
        if event.delta:
            count = max(1, abs(event.delta)//120)
            self.scroll('scroll', -count if event.delta > 0 else count, 'units')
        return 'break'

    def bind_descendants(self, widget=None):
        widget = self.content if widget is None else widget
        for child in widget.winfo_children():
            child.bind('<MouseWheel>', self._wheel, add='+')
            child.bind('<FocusIn>', self.reveal_focus, add='+')
            self.bind_descendants(child)

    def reveal_focus(self, event):
        y = event.widget.winfo_rooty() - self.content.winfo_rooty()
        bottom = y + event.widget.winfo_height()
        height = self.viewport.winfo_height()
        if y < self.offset:
            self.offset = y-4
        elif bottom > self.offset+height:
            self.offset = bottom-height+4
        self.refresh_visible()


class PageTabs(ttk.Frame):
    """Themed navigation with regular frame pages, independent of ttk.Notebook."""
    def __init__(self, parent):
        super().__init__(parent)
        nav = ttk.Frame(self)
        nav.pack(fill='x', pady=(0, 4))
        self.nav = nav
        border = tk.Frame(self, bg=carnival.GOLD, padx=1, pady=1)
        border.pack(fill='both', expand=True)
        self.pages = ttk.Frame(border)
        self.pages.pack(fill='both', expand=True)
        self._buttons = {}
        self._selected = None

    def add(self, page, *, text):
        button = ttk.Button(self.nav, text=text, command=lambda: self.select(page))
        button.pack(side='left', padx=(0, 5))
        self._buttons[page] = button

    def select(self, page=None):
        if page is None:
            return str(self._selected) if self._selected is not None else ''
        if page not in self._buttons:
            raise ValueError('Unknown page')
        if self._selected is not None and self._selected is not page:
            self._selected.pack_forget()
        self._selected = page
        if not page.winfo_manager():
            page.pack(fill='both', expand=True)
        for candidate, button in self._buttons.items():
            button.configure(style='Primary.TButton' if candidate is page else 'TButton')
        self.event_generate('<<NotebookTabChanged>>', when='tail')


class Manager:
    def __init__(self, root, *, custom_chrome=False):
        self.root = root
        root.title(f'Midway RU {VERSION} — менеджер локализации')
        (width, height, x, y), minimum = initial_geometry(work_area(root))
        root.geometry(f'{width}x{height}{x:+d}{y:+d}')
        root.minsize(*minimum)
        style = carnival.configure(root)
        bg, surface, fg, gold = carnival.BG, carnival.FIELD, carnival.TEXT, carnival.LIGHT
        for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont'):
            tkfont.nametofont(name).configure(size=10)
        style.configure('Status.TLabel', foreground='#a5d7ab', font=('Segoe UI', 11, 'bold'))
        self.style = style
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.archive = tk.StringVar()
        self.folder = tk.StringVar()
        self.subtitles = tk.BooleanVar(value=True)
        self.dota_keys = tk.BooleanVar(value=True)
        self.dry_run = tk.BooleanVar(value=True)
        self.game_state = tk.StringVar(value='Установка не проверена')
        self.quality_state = tk.StringVar(value='Соберите пакет для проверки английских строк.')
        self.state = tk.StringVar(value='Готово к работе')
        self.state.trace_add('write', self.update_status_style)
        self.busy = False
        self.queue = Queue()
        self.controls = []
        self.metrics = [tk.StringVar(value='—') for _ in range(4)]

        self.chrome = WindowChrome(root, f'Midway RU  •  v{VERSION}', self.close) if custom_chrome and sys.platform == 'win32' else None
        panel = ttk.Frame(root, padding=10)
        panel.pack(fill='both', expand=True)
        top = ttk.Frame(panel)
        top.pack(fill='x', pady=(0, 8))
        self.banner = carnival.banner(top)
        self.banner.pack(side='left', fill='x', expand=True)
        release_button = ttk.Button(top, text='↻  Проверить обновления',
                                    style='Primary.TButton', command=lambda: self.start('releases'))
        release_button.pack(side='right', padx=(10, 0), anchor='center', pady=4)
        self.controls.append(release_button)
        ttk.Label(panel, text='Экспериментальная установка · VAC не подтверждён · Закройте Dota 2 перед записью',
                  foreground=gold, wraplength=950).pack(anchor='w', pady=(0, 8))
        body = ttk.Frame(panel)
        body.pack(fill='both', expand=True)
        side = ttk.Frame(body, width=205)
        self.side = side
        side.pack(side='left', fill='y', padx=(0, 12))
        self.mascot = carnival.mascot(side)
        self.mascot.pack(fill='x', pady=(0, 8))
        status = ttk.LabelFrame(side, text='Состояние', padding=10)
        status.pack(fill='x')
        ttk.Label(status, textvariable=self.state, style='Status.TLabel',
                  wraplength=170).pack(anchor='w', pady=(0, 8))
        ttk.Label(status, text='Ход операции').pack(anchor='w')
        self.progress = ttk.Progressbar(status, mode='determinate', maximum=100, length=170)
        self.progress.pack(fill='x', pady=(5, 0))
        ttk.Label(side, text='НЕОФИЦИАЛЬНЫЙ ПРОЕКТ', foreground=carnival.MUTED,
                  font=('Segoe UI', 8, 'bold')).pack(anchor='center', pady=10)
        content = ttk.Frame(body)
        self.content_area = content
        content.pack(side='left', fill='both', expand=True)
        metrics = ttk.Frame(content)
        metrics.pack(fill='x', pady=(0, 8))
        self.metric_cells = []
        for i, (label, symbol) in enumerate(zip(
                ('Наш перевод', 'Субтитры', 'Пропуски', 'Ресурсы VPK'), ('§', '≡', '!', '◇'))):
            cell = carnival.metric(metrics, label, self.metrics[i], symbol)
            cell.grid(row=0, column=i, sticky='nsew', padx=(0, 7 if i < 3 else 0))
            self.metric_cells.append(cell)
            metrics.columnconfigure(i, weight=1, uniform='metric')
        tabs = PageTabs(content)
        tabs.pack(fill='both', expand=True, pady=(0, 8))
        main_tab = ttk.Frame(tabs.pages, padding=7)
        diagnostics_tab = ttk.Frame(tabs.pages, padding=7)
        journal_tab = ttk.Frame(tabs.pages, padding=7)
        tabs.add(main_tab, text='Русификатор')
        tabs.add(diagnostics_tab, text='Диагностика')
        tabs.add(journal_tab, text='Журнал')
        self.tabs, self.main_tab = tabs, main_tab
        # Reserve the installation controls before allocating the scrollable form.
        game = ttk.LabelFrame(content, text='3 · Установка в Dota 2', padding=8)
        game.pack(side='bottom', fill='x', pady=(5, 0), before=tabs)
        self.game_panel = game
        def show_game_panel(event=None):
            if tabs.select() == str(main_tab):
                if not game.winfo_manager():
                    game.pack(side='bottom', fill='x', pady=(5, 0), before=tabs)
            else:
                game.pack_forget()
        tabs.bind('<<NotebookTabChanged>>', show_game_panel)
        action_row = ttk.Frame(game)
        action_row.pack(side='bottom', fill='x')
        self.button(action_row, 'Установить в игру', lambda: self.start('game_install'), style='Primary.TButton')
        self.install_button = self.controls[-1]
        self.button(action_row, 'Удалить из игры', lambda: self.start('game_remove'), style='Danger.TButton')
        self.button(action_row, 'Проверить установку', lambda: self.start('game_status'))
        ttk.Label(game, textvariable=self.game_state, foreground=gold,
                  wraplength=680).pack(anchor='w', pady=(0, 3))
        ttk.Label(game, text='Для обновления удалите старый пакет, затем соберите и установите новый. '
                  'Исходный файл перевода ивента сохраняется в резервной копии.',
                  wraplength=680).pack(anchor='w', pady=(0, 4))
        self.main_scroll = ScrollPane(main_tab)
        self.main_scroll.pack(fill='both', expand=True)
        self.diagnostic_scroll = ScrollPane(diagnostics_tab)
        self.diagnostic_scroll.pack(fill='both', expand=True)
        source = ttk.LabelFrame(self.main_scroll.content, text='1 · Источник Dota 2', padding=6)
        source.pack(fill='x', pady=(0, 8))
        self.path_row(source, self.archive, 'Автопоиск', lambda: self.start('locate'), self.choose_archive)
        ttk.Label(source, text='Пустое поле = автоматический поиск Steam. Можно выбрать pak01_dir.vpk.',
                  wraplength=660).pack(anchor='w', pady=(5, 0))

        build = ttk.LabelFrame(self.main_scroll.content, text='2 · Языковой пакет', padding=6)
        build.pack(fill='x', pady=(0, 8))
        self.path_row(build, self.folder, 'Выбрать', self.choose_package, None)
        opts = ttk.Frame(build)
        opts.pack(fill='x', pady=(8, 4))
        for label, variable in [('Субтитры', self.subtitles), ('Дополнительные строки', self.dota_keys)]:
            control = ttk.Checkbutton(opts, text=label, variable=variable)
            control.pack(side='left', padx=(0, 14))
            self.controls.append(control)
        row = ttk.Frame(build)
        row.pack(fill='x')
        self.button(row, 'Собрать и проверить', lambda: self.start('build'), style='Primary.TButton')
        self.build_button = self.controls[-1]
        self.button(row, 'Проверить пакет', lambda: self.start('verify'))
        self.button(row, 'Открыть папку', self.open_package)
        self.quality_hint = ttk.Label(build, textvariable=self.quality_state, wraplength=650)
        self.quality_hint.pack(anchor='w', pady=(5, 0))

        checks = ttk.LabelFrame(self.diagnostic_scroll.content, text='Актуальность и качество', padding=6)
        checks.pack(fill='x', pady=(0, 12))
        ttk.Label(checks, textvariable=self.quality_state, wraplength=640).pack(anchor='w', pady=(0, 8))
        row = ttk.Frame(checks)
        row.pack(fill='x')
        self.button(row, 'Ресурсы игры', lambda: self.start('freshness'))
        self.button(row, 'Словари', lambda: self.start('dictionaries'))
        self.button(row, 'Открыть папку пакета', self.open_package)
        audit_row = ttk.Frame(checks)
        audit_row.pack(fill='x', pady=(8, 0))
        self.button(audit_row, 'Глубокая проверка установки', lambda: self.start('game_audit'), style='Primary.TButton')
        self.audit_report = None
        self.button(audit_row, 'Открыть отчёт проверки', self.open_audit_report)
        safe = ttk.LabelFrame(self.diagnostic_scroll.content, text='Предварительная проверка · без записи', padding=8)
        safe.pack(fill='x', pady=(0, 8))
        safe_row = ttk.Frame(safe)
        safe_row.pack(fill='x')
        self.button(safe_row, 'Пробная установка', lambda: self.start('game_install', dry_override=True))
        self.button(safe_row, 'Пробное удаление', lambda: self.start('game_remove', dry_override=True))
        if self.chrome:
            self.button(safe_row, 'Системная рамка', self.chrome.toggle_native)
        test = ttk.LabelFrame(self.diagnostic_scroll.content, text='Тестовая установка (вне игры)', padding=6)
        test.pack(fill='x', pady=(0, 8))
        ttk.Label(test, text=str(Path.home()/'MidwayInstallTest'), wraplength=660).pack(anchor='w')
        check = ttk.Checkbutton(test, text='Dry-run — только предварительная проверка', variable=self.dry_run)
        check.pack(anchor='w', pady=(4, 6))
        self.controls.append(check)
        row = ttk.Frame(test)
        row.pack(fill='x')
        for label, action in [('Установить', 'install'), ('Обновить', 'update'),
                              ('Удалить', 'remove'), ('Статус', 'status')]:
            self.button(row, label, lambda a=action: self.start(a))

        self.main_scroll.bind_descendants()
        self.diagnostic_scroll.bind_descendants()

        log_frame = ttk.LabelFrame(journal_tab, text='Журнал операций', padding=8)
        log_frame.pack(fill='both', expand=True)
        toolbar = ttk.Frame(log_frame)
        toolbar.pack(fill='x', pady=(0, 6))
        self.button(toolbar, 'Копировать журнал', self.copy_log)
        self.button(toolbar, 'Очистить журнал', self.clear_log)
        log_body = ttk.Frame(log_frame)
        log_body.pack(fill='both', expand=True)
        self.log = tk.Text(log_body, height=6, wrap='word', state='disabled', font=('Consolas', 10), background=surface, foreground=fg, insertbackground=fg, relief='flat')
        bar = ttk.Scrollbar(log_body, command=self.log.yview)
        self.log.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        self.log.pack(side='left', fill='both', expand=True)
        self.last_log = tk.StringVar(value='—')
        preview = ttk.Frame(panel, padding=(5, 2))
        preview.pack(side='bottom', fill='x', pady=(4, 0), before=body)
        ttk.Label(preview, textvariable=self.last_log, wraplength=650).pack(side='left', fill='x', expand=True)
        ttk.Button(preview, text='Открыть журнал', command=lambda: tabs.select(journal_tab)).pack(side='right')
        self.write('Выберите пакет или нажмите «Собрать и проверить».')
        if getattr(root, '_carnival_art', {}):
            self.style_panel_children(panel)
            self.write('Оформление Dark Carnival: загружены иллюстрации и текстуры.')
        else:
            self.write('Графический комплект не найден. Распакуйте MidwayTheme рядом с MidwayRU.exe для оформления из макета.')
        self.folder.trace_add('write', self.reset_metrics)
        self.folder.trace_add('write', self.reset_game_state)
        self.archive.trace_add('write', self.reset_game_state)
        self._layout_mode = None
        root.bind('<Configure>', self.adapt_layout, add='+')
        root.after_idle(self.adapt_layout)
        root.bind('<<ChromeChanged>>', self.refresh_active_page, add='+')
        tabs.bind('<<NotebookTabChanged>>', self.refresh_active_page, add='+')
        tabs.select(main_tab)
        show_game_panel()
        root.after_idle(self.refresh_active_page)
        root.after(100, self.poll)

    def refresh_active_page(self, event=None):
        for pane in (self.main_scroll, self.diagnostic_scroll):
            pane.schedule_refresh()

    def adapt_layout(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        # Configure carries the actual client geometry, not the requested
        # geometry (which Windows may clamp to the current desktop).
        if event is None:
            width, height = self.root.winfo_width(), self.root.winfo_height()
        else:
            width, height = event.width, event.height
        if width < 10 or height < 10:
            return
        mode = layout_mode(width, height)
        if mode == self._layout_mode:
            return
        self._layout_mode = mode
        narrow, compact = mode
        if narrow:
            self.side.pack_forget()
        elif not self.side.winfo_manager():
            self.side.pack(side='left', fill='y', padx=(0, 12), before=self.content_area)
        self.banner.configure(height=76 if compact else 100)
        self.mascot.configure(height=242 if compact else 324)
        for cell in self.metric_cells:
            if isinstance(cell, tk.Canvas):
                cell.configure(height=64 if compact else 80)
        # Keep essential actions on the main screen. The same quality count
        # remains in Diagnostics when vertical space is limited.
        if compact:
            self.quality_hint.pack_forget()
        elif not self.quality_hint.winfo_manager():
            self.quality_hint.pack(anchor='w', pady=(5, 0))

    def style_panel_children(self, widget, inside=False):
        inside = inside or isinstance(widget, ttk.LabelFrame)
        for child in widget.winfo_children():
            if inside:
                for cls, style in ((ttk.Label, 'Panel.TLabel'), (ttk.Frame, 'Panel.TFrame'), (ttk.Checkbutton, 'Panel.TCheckbutton')):
                    if isinstance(child, cls) and not child.cget('style'):
                        child.configure(style=style)
                        break
            self.style_panel_children(child, inside)

    def update_status_style(self, *_):
        value = self.state.get().lower()
        bad = ('ошибка', 'расхождения', 'изменены', 'чужой', 'неполная')
        caution = ('выполняется', 'изменились', 'отсутствует', 'пересоберите', 'неизвест')
        color = '#f0a29b' if any(word in value for word in bad) else '#e6c37c' if any(word in value for word in caution) else '#a5d7ab'
        self.style.configure('Status.TLabel', foreground=color)

    def reset_game_state(self, *_):
        self.game_state.set('Установка не проверена для выбранных путей')

    def reset_metrics(self, *_):
        self.quality_state.set('Проверка английских строк ещё не выполнена.')
        for value in self.metrics:
            value.set('—')

    def show_metrics(self, result):
        event, subtitles = result['event'], result['subtitles']
        addon = result.get('addon', {})
        values = (event.get('translated', 0) + addon.get('translated', 0), subtitles.get('translated', 0),
                  event.get('missing', 0) + addon.get('missing', 0),
                  len(result['resources']) + bool(addon))
        for variable, value in zip(self.metrics, values):
            variable.set(f'{value:,}'.replace(',', ' '))
        count = result.get('quality', {}).get('latin_only')
        if count is not None:
            count += result.get('quality', {}).get('addon_latin_only', 0)
        self.quality_state.set('Пересоберите пакет для проверки качества.' if count is None else
                               f'Английские строки: {count} (включая намеренные названия). Подробности: report.json.')

    def button(self, parent, label, callback, style='TButton'):
        widget = ttk.Button(parent, text=label, command=callback, style=style)
        widget.pack(side='left', padx=(0, 6))
        self.controls.append(widget)

    def path_row(self, parent, variable, label, callback, extra):
        row = ttk.Frame(parent)
        row.pack(fill='x')
        entry = ttk.Entry(row, textvariable=variable)
        entry.pack(side='left', fill='x', expand=True, padx=(0, 8))
        self.controls.append(entry)
        self.button(row, label, callback)
        if extra is not None:
            self.button(row, 'Файл…', extra)

    def choose_archive(self):
        path = filedialog.askopenfilename(parent=self.root, title='Оригинальный архив Dota 2',
                                          filetypes=[('VPK', '*.vpk')])
        if path:
            self.archive.set(path)

    def choose_package(self):
        path = filedialog.askdirectory(parent=self.root, title='Папка собранного пакета', mustexist=True)
        if path:
            self.folder.set(path)

    def open_audit_report(self):
        if not self.audit_report:
            messagebox.showinfo('Проверка', 'Сначала выполните глубокую проверку.', parent=self.root)
            return
        try:
            path = Path(self.audit_report)
            if os.name == 'nt':
                os.startfile(str(path))
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', str(path)])
            else:
                subprocess.Popen(['xdg-open', str(path)])
        except OSError as error:
            messagebox.showerror('Ошибка', str(error), parent=self.root)

    def open_package(self):
        try:
            if not self.folder.get().strip():
                raise ValueError('Выберите папку пакета.')
            path = Path(self.folder.get()).resolve()
            if not path.is_dir():
                raise ValueError('Папка не найдена.')
            if os.name == 'nt':
                os.startfile(str(path))
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', str(path)])
            else:
                subprocess.Popen(['xdg-open', str(path)])
        except (OSError, ValueError) as error:
            messagebox.showerror('Ошибка', str(error), parent=self.root)

    def copy_log(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.log.get('1.0', 'end-1c'))

    def clear_log(self):
        self.log.configure(state='normal')
        self.log.delete('1.0', 'end')
        self.log.configure(state='disabled')
        self.last_log.set('Журнал очищен')

    def write(self, text):
        stamp = datetime.now().strftime('%H:%M:%S')
        preview = text.splitlines()[0] if text else '—'
        self.last_log.set(f'[{stamp}] {preview[:140]}')
        self.log.configure(state='normal')
        self.log.insert('end', f'[{stamp}] ' + text + '\n\n')
        self.log.see('end')
        self.log.configure(state='disabled')

    def start(self, action, expected_tag=None, *, dry_override=None):
        if self.busy:
            return
        # Main game buttons perform real operations only after explicit consent.
        # Diagnostic preview buttons pass True independently of sandbox settings.
        dry = (bool(dry_override) if action.startswith('game_') else self.dry_run.get())
        if action == 'remove' and not dry:
            if not messagebox.askyesno('Удаление тестовой копии',
                                       'Удалить только проверенную копию MidwayInstallTest?',
                                       parent=self.root):
                return
        confirmed = False
        if action in ('game_install', 'game_remove') and not dry:
            operation = ('Установить выбранный перевод в Dota 2?\n'
                         'Новые описания ивента записываются в addon_russian.txt с резервной копией. '
                         'Официальные русские строки сохраняются.' if action == 'game_install' else
                         'Удалить наш перевод из Dota 2?\n'
                         'Файл ивента будет восстановлен из резервной копии, только если его не изменил Steam '
                         'или другая программа.')
            confirmed = messagebox.askyesno('Подтвердите действие',
                operation + '\n\nПодтвердите, что Dota 2 закрыта. Совместимость с VAC не подтверждена. '
                'Не используйте защищённые серверы для тестирования.',
                default=messagebox.NO, parent=self.root)
            if not confirmed:
                return
        args = dict(archive=self.archive.get(), folder=self.folder.get(),
                    subtitles=self.subtitles.get(), dota_keys=self.dota_keys.get(), dry_run=dry,
                    confirmed=confirmed, expected_tag=expected_tag)
        self.busy = True
        for widget in self.controls:
            widget.configure(state='disabled')
        self.progress.configure(mode='indeterminate')
        self.progress.start(12)
        self.state.set('Выполняется операция…')
        self.write('Операция: ' + action + (' (без записи)' if dry and action in ('game_install', 'game_remove') else ''))
        threading.Thread(target=self.worker, args=(action, args), daemon=True).start()

    def worker(self, action, args):
        # Tkinter must only be accessed from the main thread.
        try:
            self.queue.put((action, run_action(action, **args), None))
        except Exception as error:
            self.queue.put((action, None, str(error)))

    def poll(self):
        try:
            action, result, error = self.queue.get_nowait()
        except Empty:
            pass
        else:
            self.busy = False
            self.progress.stop()
            self.progress.configure(mode='determinate', value=0 if error is not None else 100)
            for widget in self.controls:
                widget.configure(state='normal')
            if error is not None:
                self.state.set('Ошибка — подробности в журнале')
                self.write(error)
                if action.startswith('game_'):
                    self.game_state.set('Не удалось подтвердить установку')
            else:
                if action == 'locate':
                    self.archive.set(result['archive'])
                if action == 'build':
                    self.folder.set(result['package'])
                if action in ('build', 'verify'):
                    self.show_metrics(result)
                states = {'installed':'Тестовая копия установлена', 'not_installed':'Тестовая копия отсутствует',
                          'update_available':'Доступна другая версия', 'unchanged':'Пакет не изменился',
                          'removed':'Тестовая копия удалена', 'planned':'Предварительная проверка пройдена',
                          'fresh':'Исходные ресурсы актуальны', 'stale':'Исходные ресурсы изменились'}
                if action == 'releases':
                    if result['state'] == 'new_release':
                        self.state.set('Доступна новая версия: ' + result['latest'])
                        if messagebox.askyesno('Новая версия',
                            f"Доступна версия {result['latest']}. Скачать проверяемый EXE в отдельную папку?",
                            parent=self.root):
                            self.start('download_update', expected_tag=result['latest'])
                    elif result['state'] == 'no_release':
                        self.state.set('Публичных стабильных релизов пока нет')
                    else:
                        self.state.set('Более новой стабильной версии нет')
                elif action == 'download_update':
                    self.state.set('Новая версия скачана и проверена по SHA-256')
                    if messagebox.askyesno('Обновление готово',
                        'Запустить новый EXE? Прежняя версия сохранится. '
                        'Цифровая подпись издателя не подтверждена.',
                        parent=self.root):
                        try:
                            subprocess.Popen([result['path']])
                            self.root.destroy()
                            return
                        except OSError as exc:
                            self.write(str(exc))
                elif action == 'game_audit':
                    self.audit_report = result['report']
                    self.state.set('Архивы проверены' if result['disk_verified'] else 'Обнаружены расхождения или нет установки')
                    detail = f"Совпало ключей: {result['matching_keys']} / {result['expected_keys']}. Английские строки: {result['latin_only_count']}."
                    self.game_state.set(self.state.get() + ' · ' + detail)
                    messagebox.showinfo('Аудит установки', self.state.get() + '\n' + detail +
                                        '\nЗагрузка клиентом не проверена.\nОтчёт: ' + result['report'], parent=self.root)
                elif action.startswith('game_'):
                    self.state.set({'installed':'Пакет размещён в игре (загрузка не проверена)',
                                    'not_installed':'Наш пакет отсутствует', 'removed':'Наш пакет удалён',
                                    'planned':'Проверка игровой установки пройдена',
                                    'partial':'Обнаружена неполная установка',
                                    'modified':'Файлы изменены; не удаляем автоматически',
                                    'conflict':'Найден чужой VPK; не перезаписываем'}[result['state']])
                    if result['state'] != 'planned':
                        self.game_state.set(self.state.get())
                        if result.get('package_matches') is not None:
                            self.game_state.set(self.game_state.get() + (' · совпадает с пакетом' if result['package_matches'] else ' · отличается от пакета'))
                        if result.get('addon', {}).get('preserved_external'):
                            self.game_state.set(self.game_state.get() + ' · обновлённый файл ивента сохранён')
                elif action == 'dictionaries':
                    self.state.set({'fresh':'Словари не изменились', 'stale':'Словари изменились — пересоберите пакет',
                                    'unknown':'Старая сборка — пересоберите для проверки словарей'}[result['state']])
                else:
                    self.state.set(states.get(result.get('state'), 'Операция завершена'))
                self.write(json.dumps(result, ensure_ascii=False, indent=2))
                self.last_log.set(f"[{datetime.now().strftime('%H:%M:%S')}] {self.state.get()}")
        self.root.after(100, self.poll)

    def close(self):
        if self.busy:
            messagebox.showinfo('Операция выполняется', 'Дождитесь завершения текущей операции.',
                                parent=self.root)
            return
        self.root.destroy()

def ui_self_test():
    """Exercise the actual frozen app, including the first visible main page."""
    root = tk.Tk()
    try:
        manager = Manager(root, custom_chrome=True)
        settled = tk.BooleanVar(root, False)
        root.after(300, lambda: settled.set(True))
        root.wait_variable(settled)
        root.update_idletasks()
        pane = manager.main_scroll
        visible = (manager.tabs.select() == str(manager.main_tab)
                   and pane.viewport.winfo_ismapped()
                   and pane.content.winfo_ismapped()
                   and manager.build_button.winfo_ismapped()
                   and manager.install_button.winfo_ismapped()
                   and pane.content.winfo_width() > 1
                   and pane.content.winfo_height() > 1
                   and pane.content.winfo_manager() == 'place')
        if sys.platform == 'win32':
            visible = visible and bool(manager.chrome and manager.chrome.active)
        return 0 if visible else 1
    finally:
        root.destroy()


def main():
    if sys.argv[1:] == ['--self-test']:
        return selftest()
    if sys.argv[1:] == ['--theme-self-test']:
        # CI must verify the embedded assets, never an adjacent external folder.
        from src.carnival_art import load, SIZES
        root = tk.Tk()
        try:
            root.withdraw()
            art = load(root, bundled_only=True)
            return 0 if set(art) == set(SIZES) else 1
        finally:
            root.destroy()
    if sys.argv[1:] == ['--ui-self-test']:
        return ui_self_test()
    root = tk.Tk()
    Manager(root, custom_chrome='--native-window' not in sys.argv[1:])
    root.mainloop()
    return 0

if __name__ == '__main__':
    raise SystemExit(main())

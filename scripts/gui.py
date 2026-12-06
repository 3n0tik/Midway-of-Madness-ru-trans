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

class Manager:
    def __init__(self, root):
        self.root = root
        root.title(f'Midway RU {VERSION} — менеджер локализации')
        root.geometry('1000x850')
        root.minsize(920, 740)
        style = ttk.Style(root)
        for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont'):
            tkfont.nametofont(name).configure(size=11)
        style.configure('TButton', padding=(10, 7))
        style.configure('Metric.TLabel', font=('TkDefaultFont', 20, 'bold'))
        style.configure('TLabelframe.Label', font=('TkDefaultFont', 11, 'bold'))
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.archive = tk.StringVar()
        self.folder = tk.StringVar()
        self.subtitles = tk.BooleanVar(value=True)
        self.dota_keys = tk.BooleanVar(value=True)
        self.dry_run = tk.BooleanVar(value=True)
        self.state = tk.StringVar(value='Готово к работе')
        self.busy = False
        self.queue = Queue()
        self.controls = []
        self.metrics = [tk.StringVar(value='—') for _ in range(4)]

        panel = ttk.Frame(root, padding=18)
        panel.pack(fill='both', expand=True)
        header = ttk.Frame(panel)
        header.pack(fill='x')
        ttk.Label(header, text='Балаган безумия', font=('TkDefaultFont', 20, 'bold')).pack(side='left')
        release_button = ttk.Button(header, text='Проверить обновления', command=lambda: self.start('releases'))
        release_button.pack(side='right')
        self.controls.append(release_button)
        ttk.Label(panel, text='Midway RU  •  сборка и проверка локализации', 
                  font=('TkDefaultFont', 11)).pack(anchor='w', pady=(2, 8))
        ttk.Label(panel, text='Экспериментальная установка: совместимость с VAC не подтверждена. Закройте Dota 2 перед записью.',
                  wraplength=670, foreground='#946200').pack(anchor='w', pady=(0, 12))

        metrics = ttk.Frame(panel)
        metrics.pack(fill='x', pady=(0, 12))
        for i, label in enumerate(('Наш перевод', 'Субтитры', 'Пропуски', 'Ресурсы VPK')):
            cell = ttk.Frame(metrics, padding=(12, 8), relief='groove')
            cell.grid(row=0, column=i, sticky='nsew', padx=(0, 8 if i < 3 else 0))
            metrics.columnconfigure(i, weight=1, uniform='metric')
            ttk.Label(cell, text=label).pack(anchor='w')
            ttk.Label(cell, textvariable=self.metrics[i], style='Metric.TLabel').pack(anchor='w')
        source = ttk.LabelFrame(panel, text='Источник — Dota 2', padding=10)
        source.pack(fill='x', pady=(0, 8))
        self.path_row(source, self.archive, 'Автопоиск', lambda: self.start('locate'), self.choose_archive)
        ttk.Label(source, text='Пустое поле = автоматический поиск Steam. Можно выбрать pak01_dir.vpk.',
                  wraplength=660).pack(anchor='w', pady=(5, 0))

        build = ttk.LabelFrame(panel, text='Языковой пакет', padding=10)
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
        for label, action in [('Собрать новый пакет', 'build'), ('Проверить', 'verify'),
                              ('Ресурсы игры', 'freshness'), ('Словари', 'dictionaries')]:
            self.button(row, label, lambda a=action: self.start(a))
        self.button(row, 'Открыть папку', self.open_package)

        test = ttk.LabelFrame(panel, text='Тестовая установка (вне игры)', padding=10)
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

        game = ttk.LabelFrame(panel, text='Экспериментальная установка в Dota 2', padding=10)
        game.pack(fill='x', pady=(0, 8))
        row = ttk.Frame(game)
        row.pack(fill='x')
        for label, action in [('Установить в игру', 'game_install'), ('Удалить из игры', 'game_remove'),
                              ('Статус игры', 'game_status')]:
            self.button(row, label, lambda a=action: self.start(a))
        ttk.Label(game, text='Общая галочка Dry-run действует и здесь. Только существующая dota_russian.',
                  wraplength=800).pack(anchor='w', pady=(4, 0))

        ttk.Label(panel, textvariable=self.state).pack(anchor='w', pady=(4, 3))
        self.progress = ttk.Progressbar(panel, mode='determinate', maximum=100)
        self.progress.pack(fill='x', pady=(0, 6))
        log_frame = ttk.LabelFrame(panel, text='Журнал операций', padding=6)
        log_frame.pack(fill='both', expand=True)
        self.log = tk.Text(log_frame, height=6, wrap='word', state='disabled', font=('Consolas', 10))
        bar = ttk.Scrollbar(log_frame, command=self.log.yview)
        self.log.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        self.log.pack(side='left', fill='both', expand=True)
        self.write('Выберите ранее собранный пакет или нажмите «Собрать новый пакет».')
        self.folder.trace_add('write', self.reset_metrics)
        root.after(100, self.poll)

    def reset_metrics(self, *_):
        for value in self.metrics:
            value.set('—')

    def show_metrics(self, result):
        event, subtitles = result['event'], result['subtitles']
        values = (event.get('translated', 0), subtitles.get('translated', 0),
                  event.get('missing', 0), len(result['resources']))
        for variable, value in zip(self.metrics, values):
            variable.set(f'{value:,}'.replace(',', ' '))

    def button(self, parent, label, callback):
        widget = ttk.Button(parent, text=label, command=callback)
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

    def write(self, text):
        self.log.configure(state='normal')
        self.log.insert('end', text + '\n\n')
        self.log.see('end')
        self.log.configure(state='disabled')

    def start(self, action, expected_tag=None):
        if self.busy:
            return
        dry = self.dry_run.get()
        if action == 'remove' and not dry:
            if not messagebox.askyesno('Удаление тестовой копии',
                                       'Удалить только проверенную копию MidwayInstallTest?',
                                       parent=self.root):
                return
        confirmed = False
        if action in ('game_install', 'game_remove') and not dry:
            confirmed = messagebox.askyesno('Экспериментальная установка',
                'Подтверждаете, что Dota 2 закрыта? Совместимость с VAC не подтверждена. '
                'Не используйте защищённые серверы для тестирования. Продолжить операцию?',
                parent=self.root)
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
        self.write('Операция: ' + action)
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
            self.progress.configure(mode='determinate', value=0)
            for widget in self.controls:
                widget.configure(state='normal')
            if error is not None:
                self.state.set('Ошибка — подробности в журнале')
                self.write(error)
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
                elif action.startswith('game_'):
                    self.state.set({'installed':'Пакет размещён в игре (загрузка не проверена)',
                                    'not_installed':'Наш пакет отсутствует', 'removed':'Наш пакет удалён',
                                    'planned':'Проверка игровой установки пройдена',
                                    'partial':'Обнаружена неполная установка',
                                    'modified':'Файлы изменены; не удаляем автоматически',
                                    'conflict':'Найден чужой VPK; не перезаписываем'}[result['state']])
                elif action == 'dictionaries':
                    self.state.set({'fresh':'Словари не изменились', 'stale':'Словари изменились — пересоберите пакет',
                                    'unknown':'Старая сборка — пересоберите для проверки словарей'}[result['state']])
                else:
                    self.state.set(states.get(result.get('state'), 'Операция завершена'))
                self.write(json.dumps(result, ensure_ascii=False, indent=2))
        self.root.after(100, self.poll)

    def close(self):
        if self.busy:
            messagebox.showinfo('Операция выполняется', 'Дождитесь завершения текущей операции.',
                                parent=self.root)
            return
        self.root.destroy()

def main():
    if sys.argv[1:] == ['--self-test']:
        return selftest()
    root = tk.Tk()
    Manager(root)
    root.mainloop()
    return 0

if __name__ == '__main__':
    raise SystemExit(main())

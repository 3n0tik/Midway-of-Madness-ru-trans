# Разработка Midway RU

## Локальная проверка

Python 3.11 или 3.12:

```powershell
python scripts/validate.py
python scripts/validate.py --scope subtitles
python -m unittest discover -s tests -v
```

Сборка Windows:

```powershell
python -m pip install -r requirements-build.txt
python scripts/build_icon.py --output build-assets/MidwayRU.ico
python -m PyInstaller --noconfirm --clean --onefile --windowed --name MidwayRU --paths . --add-data "localization:localization" --add-data "MidwayTheme:MidwayTheme" --icon build-assets/MidwayRU.ico scripts/gui.py
python scripts/verify_exe_icon.py dist/MidwayRU.exe build-assets/MidwayRU.ico
```

CI дополнительно запускает собранный EXE в режимах проверки интерфейса, ресурсов и пакета.

## Ветки

- `main` — проверенная версия проекта.
- Отдельные feature-ветки — новые изменения; перенос через Pull Request после тестов.

## Устройство

| Каталог | Назначение |
|---|---|
| `src/` | Чтение VPK, локализация, менеджер установки, обновления |
| `scripts/` | GUI, сборка, проверка |
| `localization/` | Исходные и переведённые строки |
| `MidwayTheme/` | Встроенная графика |
| `tests/` | Автоматические тесты |

[История разработки (архив прежнего README)](development-history.md) · [Порядок выпуска](release-checklist.md) · [Совместимость](compatibility.md)

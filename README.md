<div align="center">

<img src="MidwayTheme/mascot.png" width="116" alt="Midway RU">

# Midway RU

**Dark Carnival Edition**

Русская локализация события «Балаган безумия» в Dota 2.

![Version](https://img.shields.io/badge/version-1.0.5-bb8b45?style=flat-square)
![Windows](https://img.shields.io/badge/Windows-x64-253f43?style=flat-square)
[![CI](https://github.com/3n0tik/Midway-of-Madness-ru-trans/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/3n0tik/Midway-of-Madness-ru-trans/actions/workflows/validate.yml)

[Релизы](https://github.com/3n0tik/Midway-of-Madness-ru-trans/releases) · [История изменений](CHANGELOG.md) · [Сообщить об ошибке](https://github.com/3n0tik/Midway-of-Madness-ru-trans/issues)

<img src="MidwayTheme/banner.png" width="640" alt="Dark Carnival">

</div>

## Веб-помощник

[Открыть Midway Helper](https://3n0tik.github.io/Midway-of-Madness-ru-trans/) — гайды героев, подбор команды, «Странный обмен», коллекции и прогресс Балагана. [Подключить прогресс Dota](docs/dota-sync.md) · [Разработка сайта](web/README.md).

## Возможности

- Перевод интерфейса события, сувениров, примочек и субтитров.
- Автоматический поиск установленной Dota 2.
- Сборка языкового пакета из актуальных ресурсов игры с сохранением официального перевода.
- Установка языкового VPK и перевода новых описаний ивента в `addon_russian.txt` с проверенной резервной копией.
- Проверка целостности, актуальности и качества перевода.
- Встроенная тема Dark Carnival и проверка обновлений.

## Начало работы

1. Откройте раздел [Releases](https://github.com/3n0tik/Midway-of-Madness-ru-trans/releases). После публикации выпуска скачайте `MidwayRU.exe` и `SHA256SUMS.txt`.
2. Проверьте SHA-256 файла командой `Get-FileHash .\MidwayRU.exe -Algorithm SHA256` и сравните с опубликованной суммой.
3. Запустите менеджер, выберите «Автопоиск» и «Собрать и проверить».
4. В разделе «Диагностика» выполните пробную установку без записи.

Приложение предназначено для Windows x64, отдельная установка Python не нужна. EXE не имеет цифровой подписи. Автоматическая проверка обновлений запускается по запросу; новый EXE не заменяет работающий файл.

> [!IMPORTANT]
> Проект неофициальный. Установка в игру экспериментальная; совместимость с VAC и онлайн-режимом не подтверждена. Не используйте пакет на защищённых серверах до уточнения правил. Публичный выпуск зависит от подтверждения прав на распространение исходных текстов и переводов.

## Поддержка

При ошибке приложите версию приложения, описание проблемы и обезличенный журнал. Не отправляйте личные данные и игровые файлы. Подробности: [совместимость](docs/compatibility.md), [разработка](docs/development.md).

## Благодарности и права

Исходная база: [FluskDev/-dota2-ru-events](https://github.com/FluskDev/-dota2-ru-events). Dota 2 и оригинальные игровые материалы принадлежат их правообладателям. Проект не связан с Valve. Разрешения на распространение исходных материалов пока не подтверждены.

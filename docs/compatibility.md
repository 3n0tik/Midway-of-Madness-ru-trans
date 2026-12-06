# Совместимость и критерии допуска

Дата проверки: 6 декабря 2026 г.

## Подтверждённое на ПК владельца

Версия 0.4-dev: офлайн-пакет из двух текстовых ресурсов, 2320 применённых переводов основного режима, 5 дополнительных, 409 субтитров, 0 пропущенных ключей.

Версия 0.5-dev, коммит 92d4320: тестовое развёртывание в отдельной папке MidwayInstallTest.

| Сценарий | Наблюдавшийся результат |
|---|---|
| Dry-run | planned |
| Повторная установка | Already installed; use update |
| Status | installed, package_matches: true, два ресурса |
| Update той же версией (дважды) | unchanged |
| Remove | removed |
| Status после удаления | not_installed |

Первичная команда успешной установки отдельно не предоставлена; состояние установленного пакета подтверждено status. Замена отличающимся пакетом, откат при отказе и конфликт файлов проверены в CI на синтетических данных. CI 0.5: 44/44 теста на Windows и Linux.

## Официальные источники

- [Valve Anti-Cheat (VAC) System](https://help.steampowered.com/en/faqs/view/571A-97DA-70E9-FF74): сторонние модификации, предназначенные для получения преимущества, считаются читами; Valve рекомендует осторожность с модификациями.
- [Disconnected by VAC](https://help.steampowered.com/en/faqs/view/22c0-03d0-ae4b-04e8): изменение файлов или текстур игры может вызывать отключение от защищённых серверов. Отключение не тождественно VAC-бану.
- [BattlePass](https://battlepass.ru/dota2/temnyy-karnaval/russkiy-perevod): сторонний пример подхода, не разрешение Valve.

Ни один из проверенных официальных источников не подтверждает разрешение на использование именно этого дополнительного неподписанного VPK в онлайн-режиме Dota 2. Проверки формата и хешей не подтверждают допустимость, загрузку клиентом или безопасность для VAC. Отсутствие DLL, инъекций и автоматизации не является гарантией.

## Решение

Статус допуска к игре: НЕ ПОДТВЕРЖДЁН. На этапе 0.6 установка в игровые каталоги не была реализована. В 0.11.0-dev добавлен экспериментальный режим записи двух дополнительных VPK, отключённый по умолчанию (Dry-run). Разрешение Valve и совместимость остаются неподтверждёнными; использование на защищённых серверах не рекомендуется до прояснения правил. Не использовать обходы проверок целостности, античита и ограничения режима. Не тестировать на защищённых серверах для выяснения риска блокировки.

Следующий шаг: запросить разъяснение Steam Support/Valve для конкретного способа подключения дополнительных текстовых ресурсов. Если ответ не даёт разрешения, сохранить проект в режиме внешней локализации и офлайн-просмотра. Отдельно уточнить права на распространение текстов.

## Запрос в поддержку (не отправлен)

Hello, I am developing a community Russian translation for Dota 2's Midway of Madness event. The tool reads original game archives without modifying them and builds a separate unsigned VPK v2 containing only the event's Russian localization and subtitle TXT resources. It does not modify executables, DLLs, original VPKs, gameinfo.gi, anti-cheat settings, or gameplay.

Is adding this separate language VPK to the game's Russian language resource directory permitted for the official online event and VAC-secured servers? Could it cause a VAC ban, integrity error or matchmaking restriction? Is there an officially supported way to provide a community translation instead?

I have not installed the package into the game or used it online. Thank you.

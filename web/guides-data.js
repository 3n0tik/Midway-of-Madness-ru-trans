(function(root){'use strict';const data=[
  {
    "hero": "gyrocopter",
    "id": "gyrocopter-main",
    "skill": "Flak Cannon",
    "boots": "Power Treads",
    "early": [
      "Gloves of Haste",
      "Band of Elvenskin",
      "Blades of Attack"
    ],
    "core": [
      "Mjollnir",
      "Daedalus",
      "Hydra's Breath",
      "Aghanim's Scepter",
      "Satanic"
    ],
    "alternatives": [
      {
        "name": "Butterfly",
        "when": "если уже хватает лечения и нужен урон от атак"
      }
    ],
    "souvenirs": [
      "Napalm Array",
      "Nightsilver Glaive",
      "Jaw of the Vile",
      "Slyrak's Heart"
    ],
    "augments": [
      "Дополнительные цели",
      "Число залпов",
      "Перезарядка"
    ],
    "note": "Сначала обеспечь зачистку комнат, затем наращивай урон атак. Если команда уже быстро убивает волны, Daedalus можно завершить раньше.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/gyrocopter",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "lina",
    "id": "lina-main",
    "skill": "Fiery Soul",
    "boots": "Power Treads",
    "early": [
      "Gloves of Haste",
      "Robe of the Magi",
      "Blade of Alacrity"
    ],
    "core": [
      "Mjollnir",
      "Daedalus",
      "Hydra's Breath",
      "Satanic",
      "Parasma"
    ],
    "alternatives": [
      {
        "name": "Yasha and Kaya",
        "when": "если нужны мобильность и магическое усиление"
      }
    ],
    "souvenirs": [
      "Smoldering Soul",
      "Brightest Core",
      "Nightsilver Glaive",
      "Olympian Gauntlets"
    ],
    "augments": [
      "Максимум зарядов",
      "Скорость атаки за заряд"
    ],
    "note": "Поддерживай Fiery Soul и конвертируй скорость атаки в урон. При хорошей зачистке можно раньше перейти к критам.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/lina",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "sniper",
    "id": "sniper-main",
    "skill": "Take Aim",
    "boots": "Power Treads",
    "early": [
      "Gloves of Haste",
      "Band of Elvenskin"
    ],
    "core": [
      "Hydra's Breath",
      "Daedalus",
      "Mjollnir",
      "Satanic",
      "Butterfly"
    ],
    "alternatives": [
      {
        "name": "Moon Shard",
        "when": "если есть свободный слот и нужна скорость атаки"
      },
      {
        "name": "Ballista",
        "when": "если важна дистанция"
      }
    ],
    "souvenirs": [
      "Drum Magazine",
      "Nightsilver Glaive",
      "Gatling Core",
      "Slyrak's Heart"
    ],
    "augments": [
      "Дальность атаки при активации",
      "Длительность"
    ],
    "note": "Используй дистанцию для безопасности. Если не хватает массового урона, переставь Mjollnir на первое место.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/sniper",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "legion-commander",
    "id": "legion-commander-main",
    "skill": "Gladiators, Unite!",
    "boots": "Sabatons of Mordiggian",
    "early": [
      "Blades of Attack",
      "Chainmail",
      "Phase Boots"
    ],
    "core": [
      "Assault Cuirass",
      "Aghanim's Scepter",
      "Ristul's Devotion",
      "Satanic",
      "Daedalus"
    ],
    "alternatives": [
      {
        "name": "Sange and Yasha",
        "when": "если нужна подвижность и устойчивость"
      }
    ],
    "souvenirs": [
      "Commander's Warhorn",
      "Stonehall Gauntlet",
      "Bronze Legion Emblem",
      "Pyrebrand"
    ],
    "augments": [
      "Перезарядка",
      "Радиус",
      "Урон за убийство существа"
    ],
    "note": "Удерживай врагов рядом с командой и не откладывай защиту ради чистого урона.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/legion-commander",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "kunkka",
    "id": "kunkka-main",
    "skill": "Ghostship",
    "boots": "Sabatons of Mordiggian",
    "early": [
      "Blades of Attack",
      "Chainmail",
      "Phase Boots"
    ],
    "core": [
      "Aghanim's Scepter",
      "Octarine Core",
      "Shiva's Guard",
      "Ristul's Devotion",
      "Assault Cuirass"
    ],
    "alternatives": [
      {
        "name": "Spell Prism",
        "when": "для более частых заклинаний"
      }
    ],
    "souvenirs": [
      "Captain's Wheel",
      "Tiny Boat",
      "Sea Legs",
      "Claddish Cutlass"
    ],
    "augments": [
      "Перезарядка",
      "Ширина",
      "Урон"
    ],
    "note": "Ставка на частое использование корабля и контроль зоны. При нехватке брони раньше собирай Shiva's Guard.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/kunkka",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "axe",
    "id": "axe-main",
    "skill": "Counter Helix",
    "boots": "Sabatons of Mordiggian",
    "early": [
      "Blades of Attack",
      "Chainmail",
      "Phase Boots"
    ],
    "core": [
      "Shiva's Guard",
      "Aghanim's Scepter",
      "Ristul's Devotion",
      "Crimson Guard",
      "Assault Cuirass"
    ],
    "alternatives": [
      {
        "name": "Giant's Ring",
        "when": "если требуется больше запаса здоровья и мобильности"
      }
    ],
    "souvenirs": [
      "Raging Rotor",
      "Rigwarl's Backplate",
      "Bloody Banner",
      "Fishing Pole"
    ],
    "augments": [
      "Радиус",
      "Урон"
    ],
    "note": "Собирай врагов вокруг себя, но не оставайся без защитных предметов. Aghanim's Scepter можно собрать раньше, если выживаемость уже достаточна.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/axe",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "hoodwink",
    "id": "hoodwink-main",
    "skill": "Acorn Shot",
    "boots": "Power Treads",
    "early": [
      "Gloves of Haste",
      "Band of Elvenskin"
    ],
    "core": [
      "Daedalus",
      "Mjollnir",
      "Hydra's Breath",
      "Butterfly",
      "Watcher's Gaze"
    ],
    "alternatives": [
      {
        "name": "Desolator",
        "when": "если нужен дополнительный физический урон"
      }
    ],
    "souvenirs": [
      "Seed Repeater",
      "Conifer Caltrops",
      "Bandit's Net",
      "Nightsilver Glaive"
    ],
    "augments": [
      "Отскоки",
      "Базовый урон",
      "Перезарядка"
    ],
    "note": "Приоритет — эффективность каждого отскока. Если комнаты переполнены врагами, заверши Mjollnir раньше Daedalus.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/hoodwink",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "muerta",
    "id": "muerta-main",
    "skill": "Gunslinger",
    "boots": "Power Treads",
    "early": [
      "Gloves of Haste",
      "Robe of the Magi"
    ],
    "core": [
      "Mjollnir",
      "Daedalus",
      "Hydra's Breath",
      "Parasma",
      "Ballista"
    ],
    "alternatives": [
      {
        "name": "Yasha and Kaya",
        "when": "если важнее мобильность и магический урон"
      }
    ],
    "souvenirs": [
      "Veilwalker's Shroud",
      "Deadeye Flintlocks",
      "Nightsilver Glaive",
      "Olympian Gauntlets"
    ],
    "augments": [
      "Шанс срабатывания",
      "Дополнительный урон"
    ],
    "note": "Скорость и урон атак помогают чаще использовать дополнительные выстрелы.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/muerta",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "timbersaw",
    "id": "timbersaw-main",
    "skill": "Chakram",
    "boots": "Guardian Greaves",
    "early": [
      "Wizard Hat",
      "Ring of Basilius",
      "Arcane Boots"
    ],
    "core": [
      "Kaya and Sange",
      "Bloodstone",
      "Aghanim's Scepter",
      "Shiva's Guard",
      "Octarine Core"
    ],
    "alternatives": [
      {
        "name": "Wind Waker",
        "when": "для выхода из опасной зоны"
      }
    ],
    "souvenirs": [
      "Warped Saw",
      "Barbed Plate",
      "Nishai Totem",
      "Whirlwind Rig"
    ],
    "augments": [
      "Радиус",
      "Моментальный урон"
    ],
    "note": "Нужны мана и выживаемость для постоянного применения способностей. При серьёзном входящем уроне ускорь защитный слот.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/timbersaw",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "dark-seer",
    "id": "dark-seer-main",
    "skill": "Ion Shell",
    "boots": "Guardian Greaves",
    "early": [
      "Ring of Basilius",
      "Wind Lace",
      "Wizard Hat"
    ],
    "core": [
      "Kaya and Sange",
      "Aghanim's Scepter",
      "Octarine Core",
      "Shiva's Guard",
      "Bloodstone"
    ],
    "alternatives": [
      {
        "name": "Ristul's Devotion",
        "when": "если нужен более защищённый состав"
      }
    ],
    "souvenirs": [
      "Ishkafel's Kaleidoscope",
      "Pocket Mirror",
      "Explosive Boots",
      "Frostburn Skull"
    ],
    "augments": [
      "Радиус",
      "Урон в секунду",
      "Перезарядка"
    ],
    "note": "Усиливай длительную зачистку вокруг передней линии. Не жертвуй возможностью часто применять заклинания.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/dark-seer",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "venomancer",
    "id": "venomancer-main",
    "skill": "Noxious Plague",
    "boots": "Boots of Bearing",
    "early": [
      "Wind Lace",
      "Ring of Regen",
      "Tranquil Boots"
    ],
    "core": [
      "Octarine Core",
      "Aghanim's Scepter",
      "Bloodstone",
      "Shiva's Guard",
      "Wind Waker"
    ],
    "alternatives": [
      {
        "name": "Spell Prism",
        "when": "если основной урон зависит от частоты заклинаний"
      }
    ],
    "souvenirs": [
      "Spiteblood Gland",
      "Miasma Fang",
      "Nesting Urn",
      "Ultimyr Hellchains"
    ],
    "augments": [
      "Перезарядка",
      "Начальный урон"
    ],
    "note": "Частое наложение яда и контроль волн. Если выпадают улучшения тотемов, можно переключить акцент на Plague Ward.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/venomancer",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "troll-warlord",
    "id": "troll-warlord-main",
    "skill": "Fervor",
    "boots": "Sabatons of Mordiggian",
    "early": [
      "Blades of Attack",
      "Gloves of Haste",
      "Morbid Mask"
    ],
    "core": [
      "Satanic",
      "Daedalus",
      "Butterfly",
      "Sange and Yasha",
      "Mjollnir"
    ],
    "alternatives": [
      {
        "name": "Battle Fury",
        "when": "если нужен урон по группам"
      }
    ],
    "souvenirs": [
      "Hypnotic Salts",
      "Rage Band",
      "Yurnero's Katana",
      "Aziyog Scythe"
    ],
    "augments": [
      "Скорость атаки за эффект"
    ],
    "note": "Сохраняй возможность непрерывно атаковать. Если урона по боссу уже хватает, раньше добавь предметы для волн.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/troll-warlord",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "crystal-maiden",
    "id": "crystal-maiden-main",
    "skill": "Freezing Field",
    "boots": "Boots of Bearing",
    "early": [
      "Wind Lace",
      "Ring of Regen",
      "Tranquil Boots"
    ],
    "core": [
      "Aghanim's Scepter",
      "Octarine Core",
      "Kaya and Sange",
      "Bloodstone",
      "Shiva's Guard"
    ],
    "alternatives": [
      {
        "name": "Spell Prism",
        "when": "для частого использования заклинаний"
      }
    ],
    "souvenirs": [
      "Arctic Coat",
      "Miniature Igloo",
      "Frosty Locket",
      "Chilling Cane"
    ],
    "augments": [
      "Радиус",
      "Урон взрыва",
      "Перезарядка"
    ],
    "note": "Старайся наносить урон из защищённой позиции. Не задерживай защитные покупки, если не удаётся использовать ультимейт.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/crystal-maiden",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "void-spirit",
    "id": "void-spirit-main",
    "skill": "Astral Step",
    "boots": "Power Treads",
    "early": [
      "Belt of Strength",
      "Gloves of Haste",
      "Robe of the Magi"
    ],
    "core": [
      "Octarine Core",
      "Aghanim's Scepter",
      "Trident",
      "Bloodstone",
      "Daedalus"
    ],
    "alternatives": [
      {
        "name": "Parasma",
        "when": "если акцент смещается на атаки и магический урон"
      }
    ],
    "souvenirs": [
      "Dimensional Blade",
      "Aether Echoes",
      "Reverberating Gloves",
      "Aggron's Lucky Tibia"
    ],
    "augments": [
      "Восстановление зарядов",
      "Урон метки",
      "Дальность"
    ],
    "note": "Оставляй возможность выйти из опасности. Частота Astral Step важнее одного большого удара.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/void-spirit",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "kez",
    "id": "kez-main",
    "skill": "Falcon Rush",
    "boots": "Power Treads",
    "early": [
      "Gloves of Haste",
      "Band of Elvenskin",
      "Blades of Attack"
    ],
    "core": [
      "Aghanim's Scepter",
      "Daedalus",
      "Satanic",
      "Butterfly",
      "Desolator"
    ],
    "alternatives": [
      {
        "name": "Watcher's Gaze",
        "when": "если выпадают подходящие усиления атак"
      }
    ],
    "souvenirs": [
      "Resonant Uchigatana",
      "Kraw's Old Faithful",
      "Yurnero's Katana",
      "Azwraith's Spear"
    ],
    "augments": [
      "Длительность",
      "Перезарядка",
      "Урон повторных атак"
    ],
    "note": "Продлевай окна повторных атак. При нехватке лечения переставь Satanic раньше критов.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/kez",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "largo",
    "id": "largo-main",
    "skill": "Frogstomp",
    "boots": "Guardian Greaves",
    "early": [
      "Ring of Basilius",
      "Wizard Hat",
      "Arcane Boots"
    ],
    "core": [
      "Aghanim's Scepter",
      "Kaya and Sange",
      "Shiva's Guard",
      "Bloodstone",
      "Octarine Core"
    ],
    "alternatives": [
      {
        "name": "Ristul's Devotion",
        "when": "если команде требуется более защищённая передняя линия"
      }
    ],
    "souvenirs": [
      "Stomping Metronome",
      "Frogling Flippers",
      "Swan Song Score",
      "Circlet of the Omniscience"
    ],
    "augments": [
      "Радиус",
      "Урон за притоп",
      "Перезарядка"
    ],
    "note": "Сохраняй ману для командной поддержки и частых применений. Поддержка важнее личного урона, если союзники уже закрывают зачистку.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/largo",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "mirana",
    "id": "mirana-main",
    "skill": "Solar Flare",
    "boots": "Power Treads",
    "early": [
      "Gloves of Haste",
      "Band of Elvenskin",
      "Blade of Alacrity"
    ],
    "core": [
      "Hydra's Breath",
      "Daedalus",
      "Mjollnir",
      "Satanic",
      "Butterfly"
    ],
    "alternatives": [
      {
        "name": "Octarine Core",
        "when": "если чаще используешь заклинания"
      }
    ],
    "souvenirs": [
      "Sunburst Quiver",
      "Moonstrider Saddle",
      "Nightsilver Glaive",
      "Starcaller's Sight"
    ],
    "augments": [
      "Длительность",
      "Макс. скорость атаки",
      "Перезарядка"
    ],
    "note": "Используй окна усиленной атаки. При проблемах с волнами можно ускорить Mjollnir.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/mirana",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "snapfire",
    "id": "snapfire-main",
    "skill": "Lil' Shredder",
    "boots": "Power Treads",
    "early": [
      "Belt of Strength",
      "Gloves of Haste",
      "Blades of Attack"
    ],
    "core": [
      "Daedalus",
      "Hydra's Breath",
      "Satanic",
      "Mjollnir",
      "Watcher's Gaze"
    ],
    "alternatives": [
      {
        "name": "Desolator",
        "when": "для физического урона"
      }
    ],
    "souvenirs": [
      "Spread Shooter",
      "Dragon Shells",
      "Nightsilver Glaive",
      "Slyrak's Heart"
    ],
    "augments": [
      "Число атак",
      "Базовый урон",
      "Перезарядка"
    ],
    "note": "Усиливай очереди Lil' Shredder. При нехватке выживаемости не жди завершения всех атакующих слотов.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/snapfire",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "marci",
    "id": "marci-main",
    "skill": "Unleash",
    "boots": "Sabatons of Mordiggian",
    "early": [
      "Blades of Attack",
      "Chainmail",
      "Phase Boots"
    ],
    "core": [
      "Aghanim's Scepter",
      "Daedalus",
      "Satanic",
      "Sange and Yasha",
      "Ristul's Devotion"
    ],
    "alternatives": [
      {
        "name": "Butterfly",
        "when": "если нужна скорость атаки"
      },
      {
        "name": "Black King Bar",
        "when": "если мешает контроль"
      }
    ],
    "souvenirs": [
      "Tempest Wraps",
      "Springstep Boots",
      "Royal Escort Sash",
      "Aziyog Scythe"
    ],
    "augments": [
      "Длительность",
      "Перезарядка",
      "Радиус пульсации"
    ],
    "note": "Урон строится вокруг окон Unleash. Вне них избегай лишнего риска и используй помощь союзникам.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/marci",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "techies",
    "id": "techies-main",
    "skill": "Proximity Mines",
    "boots": "Guardian Greaves",
    "early": [
      "Wizard Hat",
      "Ring of Basilius",
      "Void Stone"
    ],
    "core": [
      "Octarine Core",
      "Aghanim's Scepter",
      "Bloodstone",
      "Aether Lens",
      "Wind Waker"
    ],
    "alternatives": [
      {
        "name": "Wand of the Brine",
        "when": "если доступен подходящий магический слот"
      }
    ],
    "souvenirs": [
      "Bombastic Ordnance",
      "Cluster Charge",
      "Spare Coil",
      "Keen Beacon"
    ],
    "augments": [
      "Радиус взрыва",
      "Урон"
    ],
    "note": "Размещай мины там, где команда удерживает врагов. Увеличение площади помогает зачистке, урон — плотным целям.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/techies",
    "verified": "2026-12-06",
    "kind": "main"
  },
  {
    "hero": "gyrocopter",
    "id": "gyrocopter-alt",
    "skill": "Rocket Barrage",
    "boots": "Power Treads",
    "early": [
      "Gloves of Haste",
      "Band of Elvenskin"
    ],
    "core": [
      "Aghanim's Scepter",
      "Daedalus",
      "Satanic"
    ],
    "alternatives": [
      {
        "name": "Hydra's Breath",
        "when": "если нужен урон от атак"
      }
    ],
    "souvenirs": [
      "Rocket Rig"
    ],
    "augments": [
      "Ракеты в секунду",
      "Перезарядка",
      "Радиус"
    ],
    "note": "Смещай приоритет на частое применение Rocket Barrage. Запасной маршрут, не доказанная лучшая сборка.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/gyrocopter",
    "verified": "2026-12-06",
    "kind": "alternate"
  },
  {
    "hero": "lina",
    "id": "lina-alt",
    "skill": "Laguna Blade",
    "boots": "Power Treads",
    "early": [
      "Robe of the Magi",
      "Gloves of Haste"
    ],
    "core": [
      "Octarine Core",
      "Aghanim's Scepter",
      "Yasha and Kaya"
    ],
    "alternatives": [
      {
        "name": "Daedalus",
        "when": "если переключаешься на атаки"
      }
    ],
    "souvenirs": [
      "Splintered Bolt",
      "Brightest Core",
      "Smoldering Soul"
    ],
    "augments": [
      "Перезарядка",
      "Урон"
    ],
    "note": "Магическая сборка: предпочитай частоту и мощь заклинаний вместо чистой скорости атаки.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/lina",
    "verified": "2026-12-06",
    "kind": "alternate"
  },
  {
    "hero": "sniper",
    "id": "sniper-alt",
    "skill": "Headshot",
    "boots": "Power Treads",
    "early": [
      "Gloves of Haste",
      "Band of Elvenskin"
    ],
    "core": [
      "Mjollnir",
      "Hydra's Breath",
      "Daedalus",
      "Satanic",
      "Butterfly"
    ],
    "alternatives": [
      {
        "name": "Moon Shard",
        "when": "для дополнительной скорости атаки"
      }
    ],
    "souvenirs": [
      "Drum Magazine",
      "Sawed-off Barrel",
      "Gatling Core"
    ],
    "augments": [
      "Шанс",
      "Урон"
    ],
    "note": "Ставка на частые срабатывания Headshot и безопасную дистанцию.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/sniper",
    "verified": "2026-12-06",
    "kind": "alternate"
  },
  {
    "hero": "snapfire",
    "id": "snapfire-alt",
    "skill": "Mortimer Kisses",
    "boots": "Power Treads",
    "early": [
      "Belt of Strength",
      "Gloves of Haste"
    ],
    "core": [
      "Octarine Core",
      "Kaya and Sange",
      "Hydra's Breath"
    ],
    "alternatives": [
      {
        "name": "Daedalus",
        "when": "при переходе к атакам"
      }
    ],
    "souvenirs": [
      "Autocannon",
      "Dragon Shells",
      "Sugarsnaps"
    ],
    "augments": [
      "Число шаров",
      "Урон шара",
      "Длительность лужи",
      "Перезарядка"
    ],
    "note": "Магический маршрут для случаев, когда выпали сильные примочки ультимейта.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/snapfire",
    "verified": "2026-12-06",
    "kind": "alternate"
  },
  {
    "hero": "venomancer",
    "id": "venomancer-alt",
    "skill": "Plague Ward",
    "boots": "Boots of Bearing",
    "early": [
      "Wind Lace",
      "Ring of Regen",
      "Tranquil Boots"
    ],
    "core": [
      "Octarine Core",
      "Aghanim's Scepter",
      "Bloodstone"
    ],
    "alternatives": [
      {
        "name": "Wind Waker",
        "when": "если требуется мобильность"
      }
    ],
    "souvenirs": [
      "Nesting Urn",
      "Miasma Fang",
      "Spiteblood Gland"
    ],
    "augments": [
      "Перезарядка",
      "Урон тотема"
    ],
    "note": "Вариант для регулярного размещения тотемов и удержания зоны.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/venomancer",
    "verified": "2026-12-06",
    "kind": "alternate"
  },
  {
    "hero": "marci",
    "id": "marci-alt",
    "skill": "Bodyguard",
    "boots": "Sabatons of Mordiggian",
    "early": [
      "Blades of Attack",
      "Chainmail",
      "Phase Boots"
    ],
    "core": [
      "Aghanim's Scepter",
      "Satanic",
      "Daedalus"
    ],
    "alternatives": [
      {
        "name": "Ristul's Devotion",
        "when": "если нужна дополнительная защита"
      }
    ],
    "souvenirs": [
      "Royal Escort Sash",
      "Tempest Wraps",
      "Springstep Boots"
    ],
    "augments": [
      "Вампиризм",
      "Базовый урон",
      "Общий барьер"
    ],
    "note": "Приоритет усиления партнёра и общей защиты, особенно рядом с сильным атакующим героем.",
    "source": "https://battlepass.ru/dota2/temnyy-karnaval/balagan-bezumiya/geroi/marci",
    "verified": "2026-12-06",
    "kind": "alternate"
  }
];if(typeof module!=='undefined'&&module.exports)module.exports=data;else root.MidwayGuides=data;})(globalThis);

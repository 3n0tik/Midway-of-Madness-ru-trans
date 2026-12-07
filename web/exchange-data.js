/* Normalized game facts; original compiled resource is not distributed. */
(function(root){
'use strict';
const data = {
  "schema": 1,
  "snapshotDate": "2026-12-06",
  "source": {
    "resource": "scripts/events/dark_carnival/blessings.vdata_c",
    "sha256": "a3531e33839db5594a30212c0ed206d60d96eaf3c67946dddd10ad1802644c65",
    "decoder": "Source2Viewer CLI 21.2",
    "descriptions": "https://github.com/SteamDatabase/GameTracking-Dota2/blob/master/game/dota/pak01_dir/resource/localization/dark_carnival_game_mode_english.txt"
  },
  "tracks": [
    {
      "id": "luck_1",
      "name": "Удача",
      "nodes": [
        {
          "id": "luck_1",
          "gameId": 77,
          "cost": 1,
          "value": 4.0,
          "type": "luck_increase",
          "requires": [],
          "name": "Талисман удачи",
          "description": "Улучшает удачу. Игра не раскрывает в описании точную вероятность.",
          "short": "Удача"
        },
        {
          "id": "luck_2",
          "gameId": 78,
          "cost": 1,
          "value": 4.0,
          "type": "luck_increase",
          "requires": [
            "luck_1"
          ],
          "name": "Талисман удачи",
          "description": "Улучшает удачу. Игра не раскрывает в описании точную вероятность.",
          "short": "Удача"
        },
        {
          "id": "luck_3",
          "gameId": 79,
          "cost": 1,
          "value": 4.0,
          "type": "luck_increase",
          "requires": [
            "luck_2"
          ],
          "name": "Талисман удачи",
          "description": "Улучшает удачу. Игра не раскрывает в описании точную вероятность.",
          "short": "Удача"
        },
        {
          "id": "legendary_augment_chance_1",
          "gameId": 128,
          "cost": 3,
          "value": 1.0,
          "type": "legendary_augment_chance",
          "requires": [
            "luck_3"
          ],
          "name": "Легендарные примочки",
          "description": "Шанс легендарного качества примочки удваивается.",
          "short": "×2"
        },
        {
          "id": "luck_4",
          "gameId": 114,
          "cost": 2,
          "value": 8.0,
          "type": "luck_increase",
          "requires": [
            "legendary_augment_chance_1"
          ],
          "name": "Талисман удачи",
          "description": "Улучшает удачу. Игра не раскрывает в описании точную вероятность.",
          "short": "Удача"
        },
        {
          "id": "luck_5",
          "gameId": 115,
          "cost": 2,
          "value": 8.0,
          "type": "luck_increase",
          "requires": [
            "luck_4"
          ],
          "name": "Талисман удачи",
          "description": "Улучшает удачу. Игра не раскрывает в описании точную вероятность.",
          "short": "Удача"
        },
        {
          "id": "luck_6",
          "gameId": 116,
          "cost": 2,
          "value": 8.0,
          "type": "luck_increase",
          "requires": [
            "luck_5"
          ],
          "name": "Талисман удачи",
          "description": "Улучшает удачу. Игра не раскрывает в описании точную вероятность.",
          "short": "Удача"
        },
        {
          "id": "augment_frequency_1",
          "gameId": 75,
          "cost": 6,
          "value": 1.0,
          "type": "augment_frequency",
          "requires": [
            "luck_6"
          ],
          "name": "Больше примочек",
          "description": "При обновлении лавки добавляется компонент с примочкой.",
          "short": "+1"
        }
      ]
    },
    {
      "id": "discount_amount_1",
      "name": "Скидки",
      "nodes": [
        {
          "id": "discount_amount_1",
          "gameId": 13,
          "cost": 1,
          "value": 1.0,
          "type": "shop_discount_amount",
          "requires": [],
          "name": "Больше скидка",
          "description": "Скидка на уценённые товары увеличивается на 1%.",
          "short": "+1%"
        },
        {
          "id": "augment_cost_1",
          "gameId": 17,
          "cost": 1,
          "value": 1.0,
          "type": "augment_cost",
          "requires": [
            "discount_amount_1"
          ],
          "name": "Дешёвые примочки",
          "description": "Примочки в лавке дешевле на 1%.",
          "short": "−1%"
        },
        {
          "id": "discount_amount_2",
          "gameId": 14,
          "cost": 1,
          "value": 1.0,
          "type": "shop_discount_amount",
          "requires": [
            "augment_cost_1"
          ],
          "name": "Больше скидка",
          "description": "Скидка на уценённые товары увеличивается на 1%.",
          "short": "+1%"
        },
        {
          "id": "life_cost_1",
          "gameId": 24,
          "cost": 3,
          "value": 15.0,
          "type": "life_cost",
          "requires": [
            "discount_amount_2"
          ],
          "name": "Дешёвые жизни",
          "description": "Жизни дешевле на 15%.",
          "short": "−15%"
        },
        {
          "id": "augment_cost_2",
          "gameId": 18,
          "cost": 2,
          "value": 2.0,
          "type": "augment_cost",
          "requires": [
            "life_cost_1"
          ],
          "name": "Дешёвые примочки",
          "description": "Примочки в лавке дешевле на 2%.",
          "short": "−2%"
        },
        {
          "id": "discount_amount_3",
          "gameId": 69,
          "cost": 2,
          "value": 3.0,
          "type": "shop_discount_amount",
          "requires": [
            "augment_cost_2"
          ],
          "name": "Больше скидка",
          "description": "Скидка на уценённые товары увеличивается на 3%.",
          "short": "+3%"
        },
        {
          "id": "augment_cost_3",
          "gameId": 73,
          "cost": 2,
          "value": 2.0,
          "type": "augment_cost",
          "requires": [
            "discount_amount_3"
          ],
          "name": "Дешёвые примочки",
          "description": "Примочки в лавке дешевле на 2%.",
          "short": "−2%"
        },
        {
          "id": "discount_item_1",
          "gameId": 28,
          "cost": 6,
          "value": 50.0,
          "type": "shop_discount_item",
          "requires": [
            "augment_cost_3"
          ],
          "name": "Больше уценённых товаров",
          "description": "При обновлении лавки шанс скидки на ещё один товар: 50%.",
          "short": "50%"
        }
      ]
    },
    {
      "id": "starting_gold_1",
      "name": "Лавка",
      "nodes": [
        {
          "id": "starting_gold_1",
          "gameId": 7,
          "cost": 1,
          "value": 25.0,
          "type": "bonus_starting_gold",
          "requires": [],
          "name": "Начальное золото",
          "description": "+25 золота в начале забега.",
          "short": "+25 зол."
        },
        {
          "id": "shop_reroll_cost_1",
          "gameId": 11,
          "cost": 1,
          "value": 5.0,
          "type": "shop_reroll_cost",
          "requires": [
            "starting_gold_1"
          ],
          "name": "Дешёвое обновление",
          "description": "Обновление лавки дешевле на 5%.",
          "short": "−5%"
        },
        {
          "id": "starting_gold_2",
          "gameId": 8,
          "cost": 1,
          "value": 25.0,
          "type": "bonus_starting_gold",
          "requires": [
            "shop_reroll_cost_1"
          ],
          "name": "Начальное золото",
          "description": "+25 золота в начале забега.",
          "short": "+25 зол."
        },
        {
          "id": "lto_slot_1",
          "gameId": 23,
          "cost": 3,
          "value": 1.0,
          "type": "limited_time_offer_slot",
          "requires": [
            "starting_gold_2"
          ],
          "name": "Дополнительное спецпредложение",
          "description": "В лавке появляется ещё одно временное предложение.",
          "short": "+1"
        },
        {
          "id": "free_reroll_2",
          "gameId": 12,
          "cost": 2,
          "value": 1.0,
          "type": "shop_free_reroll",
          "requires": [
            "lto_slot_1"
          ],
          "name": "Бесплатное обновление",
          "description": "Бесплатных обновлений лавки за забег: +1.",
          "short": "+1 раз"
        },
        {
          "id": "starting_gold_3",
          "gameId": 9,
          "cost": 2,
          "value": 50.0,
          "type": "bonus_starting_gold",
          "requires": [
            "free_reroll_2"
          ],
          "name": "Начальное золото",
          "description": "+50 золота в начале забега.",
          "short": "+50 зол."
        },
        {
          "id": "free_reroll_3",
          "gameId": 111,
          "cost": 2,
          "value": 1.0,
          "type": "shop_free_reroll",
          "requires": [
            "starting_gold_3"
          ],
          "name": "Бесплатное обновление",
          "description": "Бесплатных обновлений лавки за забег: +1.",
          "short": "+1 раз"
        },
        {
          "id": "shop_slot_1",
          "gameId": 22,
          "cost": 6,
          "value": 1.0,
          "type": "shop_item_slot",
          "requires": [
            "free_reroll_3"
          ],
          "name": "Ещё один товар",
          "description": "Лавка предлагает дополнительный предмет.",
          "short": "+1"
        }
      ]
    },
    {
      "id": "magic_resistance_1",
      "name": "Выживание",
      "nodes": [
        {
          "id": "magic_resistance_1",
          "gameId": 125,
          "cost": 1,
          "value": 2.0,
          "type": "bonus_magic_resistance",
          "requires": [],
          "name": "Магическое сопротивление",
          "description": "+2% к сопротивлению магии.",
          "short": "+2%"
        },
        {
          "id": "movement_speed_1",
          "gameId": 42,
          "cost": 1,
          "value": 4.0,
          "type": "bonus_movement_speed",
          "requires": [
            "magic_resistance_1"
          ],
          "name": "Скорость передвижения",
          "description": "+4 к скорости передвижения.",
          "short": "+4"
        },
        {
          "id": "armor_1",
          "gameId": 124,
          "cost": 1,
          "value": 2.0,
          "type": "bonus_armor",
          "requires": [
            "movement_speed_1"
          ],
          "name": "Броня",
          "description": "+2 к броне.",
          "short": "+2"
        },
        {
          "id": "evasion_1",
          "gameId": 126,
          "cost": 3,
          "value": 4.0,
          "type": "bonus_evasion",
          "requires": [
            "armor_1"
          ],
          "name": "Уклонение",
          "description": "+4% уклонения.",
          "short": "+4%"
        },
        {
          "id": "movement_speed_2",
          "gameId": 43,
          "cost": 2,
          "value": 4.0,
          "type": "bonus_movement_speed",
          "requires": [
            "evasion_1"
          ],
          "name": "Скорость передвижения",
          "description": "+4 к скорости передвижения.",
          "short": "+4"
        },
        {
          "id": "magic_resistance_2",
          "gameId": 127,
          "cost": 2,
          "value": 4.0,
          "type": "bonus_magic_resistance",
          "requires": [
            "movement_speed_2"
          ],
          "name": "Магическое сопротивление",
          "description": "+4% к сопротивлению магии.",
          "short": "+4%"
        },
        {
          "id": "movement_speed_3",
          "gameId": 92,
          "cost": 2,
          "value": 4.0,
          "type": "bonus_movement_speed",
          "requires": [
            "magic_resistance_2"
          ],
          "name": "Скорость передвижения",
          "description": "+4 к скорости передвижения.",
          "short": "+4"
        },
        {
          "id": "movement_speed_pct_1",
          "gameId": 44,
          "cost": 6,
          "value": 5.0,
          "type": "bonus_movement_speed_pct",
          "requires": [
            "movement_speed_3"
          ],
          "name": "Большая скорость",
          "description": "+5% к скорости передвижения.",
          "short": "+5%"
        }
      ]
    },
    {
      "id": "cast_range_1",
      "name": "Заклинания",
      "nodes": [
        {
          "id": "cast_range_1",
          "gameId": 58,
          "cost": 1,
          "value": 40.0,
          "type": "bonus_cast_range",
          "requires": [],
          "name": "Дальность заклинаний",
          "description": "+40 к дальности применения заклинаний.",
          "short": "+40"
        },
        {
          "id": "spell_amp_1",
          "gameId": 60,
          "cost": 1,
          "value": 2.0,
          "type": "bonus_spell_amp",
          "requires": [
            "cast_range_1"
          ],
          "name": "Усиление заклинаний",
          "description": "+2% к усилению заклинаний.",
          "short": "+2%"
        },
        {
          "id": "cast_range_2",
          "gameId": 59,
          "cost": 1,
          "value": 40.0,
          "type": "bonus_cast_range",
          "requires": [
            "spell_amp_1"
          ],
          "name": "Дальность заклинаний",
          "description": "+40 к дальности применения заклинаний.",
          "short": "+40"
        },
        {
          "id": "cooldown_1",
          "gameId": 108,
          "cost": 3,
          "value": 5.0,
          "type": "cooldown_reduction",
          "requires": [
            "cast_range_2"
          ],
          "name": "Сокращение перезарядки",
          "description": "Перезарядки уменьшаются на 5%.",
          "short": "5%"
        },
        {
          "id": "spell_amp_2",
          "gameId": 61,
          "cost": 2,
          "value": 2.0,
          "type": "bonus_spell_amp",
          "requires": [
            "cooldown_1"
          ],
          "name": "Усиление заклинаний",
          "description": "+2% к усилению заклинаний.",
          "short": "+2%"
        },
        {
          "id": "aoe_bonus_1",
          "gameId": 56,
          "cost": 4,
          "value": 50.0,
          "type": "bonus_aoe",
          "requires": [
            "spell_amp_2"
          ],
          "name": "Область действия",
          "description": "+50 к области действия способностей.",
          "short": "+50"
        },
        {
          "id": "spell_amp_3",
          "gameId": 100,
          "cost": 2,
          "value": 2.0,
          "type": "bonus_spell_amp",
          "requires": [
            "aoe_bonus_1"
          ],
          "name": "Усиление заклинаний",
          "description": "+2% к усилению заклинаний.",
          "short": "+2%"
        },
        {
          "id": "spell_lifesteal_1",
          "gameId": 64,
          "cost": 6,
          "value": 8.0,
          "type": "bonus_spell_lifesteal",
          "requires": [
            "spell_amp_3"
          ],
          "name": "Вампиризм заклинаний",
          "description": "+8% вампиризма от заклинаний.",
          "short": "+8%"
        }
      ]
    },
    {
      "id": "attack_damage_1",
      "name": "Атака",
      "nodes": [
        {
          "id": "attack_damage_1",
          "gameId": 121,
          "cost": 1,
          "value": 4.0,
          "type": "bonus_attack_damage",
          "requires": [],
          "name": "Урон атаки",
          "description": "+4 к урону атаки.",
          "short": "+4"
        },
        {
          "id": "attack_speed_1",
          "gameId": 51,
          "cost": 1,
          "value": 5.0,
          "type": "bonus_attack_speed",
          "requires": [
            "attack_damage_1"
          ],
          "name": "Скорость атаки",
          "description": "+5 к скорости атаки.",
          "short": "+5"
        },
        {
          "id": "attack_damage_2",
          "gameId": 122,
          "cost": 1,
          "value": 3.0,
          "type": "bonus_attack_damage",
          "requires": [
            "attack_speed_1"
          ],
          "name": "Урон атаки",
          "description": "+3 к урону атаки.",
          "short": "+3"
        },
        {
          "id": "attack_range_1",
          "gameId": 54,
          "cost": 3,
          "value": 80.0,
          "type": "bonus_attack_range",
          "requires": [
            "attack_damage_2"
          ],
          "name": "Дальность атаки",
          "description": "+80 к дальности атаки. Для ближнего боя бонус вдвое меньше.",
          "short": "+80"
        },
        {
          "id": "attack_speed_2",
          "gameId": 52,
          "cost": 2,
          "value": 10.0,
          "type": "bonus_attack_speed",
          "requires": [
            "attack_range_1"
          ],
          "name": "Скорость атаки",
          "description": "+10 к скорости атаки.",
          "short": "+10"
        },
        {
          "id": "attack_damage_3",
          "gameId": 123,
          "cost": 2,
          "value": 8.0,
          "type": "bonus_attack_damage",
          "requires": [
            "attack_speed_2"
          ],
          "name": "Урон атаки",
          "description": "+8 к урону атаки.",
          "short": "+8"
        },
        {
          "id": "attack_speed_pct_1",
          "gameId": 96,
          "cost": 2,
          "value": 5.0,
          "type": "bonus_attack_speed_pct",
          "requires": [
            "attack_damage_3"
          ],
          "name": "Большая скорость атаки",
          "description": "+5% к скорости атаки.",
          "short": "+5%"
        },
        {
          "id": "lifesteal_1",
          "gameId": 62,
          "cost": 6,
          "value": 8.0,
          "type": "bonus_lifesteal",
          "requires": [
            "attack_speed_pct_1"
          ],
          "name": "Вампиризм",
          "description": "+8% вампиризма от атак.",
          "short": "+8%"
        }
      ]
    },
    {
      "id": "health_per_level_1",
      "name": "Ресурсы",
      "nodes": [
        {
          "id": "health_per_level_1",
          "gameId": 29,
          "cost": 1,
          "value": 3.0,
          "type": "max_health_per_level",
          "requires": [],
          "name": "Живучесть",
          "description": "+3 максимального здоровья за уровень.",
          "short": "+3 HP"
        },
        {
          "id": "mana_per_level_1",
          "gameId": 32,
          "cost": 1,
          "value": 3.0,
          "type": "max_mana_per_level",
          "requires": [
            "health_per_level_1"
          ],
          "name": "Энергия",
          "description": "+3 максимальной маны за уровень.",
          "short": "+3 MP"
        },
        {
          "id": "potion_recovery_1",
          "gameId": 34,
          "cost": 1,
          "value": 5.0,
          "type": "potion_effectiveness",
          "requires": [
            "mana_per_level_1"
          ],
          "name": "Сильные зелья",
          "description": "Эффективность зелий выше на 5%.",
          "short": "+5%"
        },
        {
          "id": "starting_life_1",
          "gameId": 41,
          "cost": 3,
          "value": 1.0,
          "type": "starting_life",
          "requires": [
            "potion_recovery_1"
          ],
          "name": "Запасная жизнь",
          "description": "+1 жизнь в начале забега.",
          "short": "+1"
        },
        {
          "id": "potion_recovery_2",
          "gameId": 35,
          "cost": 2,
          "value": 10.0,
          "type": "potion_effectiveness",
          "requires": [
            "starting_life_1"
          ],
          "name": "Сильные зелья",
          "description": "Эффективность зелий выше на 10%.",
          "short": "+10%"
        },
        {
          "id": "mana_per_level_2",
          "gameId": 33,
          "cost": 2,
          "value": 6.0,
          "type": "max_mana_per_level",
          "requires": [
            "potion_recovery_2"
          ],
          "name": "Энергия",
          "description": "+6 максимальной маны за уровень.",
          "short": "+6 MP"
        },
        {
          "id": "health_per_level_2",
          "gameId": 30,
          "cost": 2,
          "value": 6.0,
          "type": "max_health_per_level",
          "requires": [
            "mana_per_level_2"
          ],
          "name": "Живучесть",
          "description": "+6 максимального здоровья за уровень.",
          "short": "+6 HP"
        },
        {
          "id": "max_life_1",
          "gameId": 46,
          "cost": 6,
          "value": 1.0,
          "type": "max_life_starting_life",
          "requires": [
            "health_per_level_2"
          ],
          "name": "Дополнительная максимальная жизнь",
          "description": "+1 к максимуму жизней и столько же жизней в начале забега.",
          "short": "+1"
        }
      ]
    },
    {
      "id": "primary_stat_1",
      "name": "Сила",
      "nodes": [
        {
          "id": "primary_stat_1",
          "gameId": 48,
          "cost": 1,
          "value": 3.0,
          "type": "bonus_primary_stat",
          "requires": [],
          "name": "Основной атрибут",
          "description": "+3 к основному атрибуту. Универсальные герои получают треть этого значения ко всем атрибутам.",
          "short": "+3"
        },
        {
          "id": "primary_stat_2",
          "gameId": 49,
          "cost": 1,
          "value": 3.0,
          "type": "bonus_primary_stat",
          "requires": [
            "primary_stat_1"
          ],
          "name": "Основной атрибут",
          "description": "+3 к основному атрибуту. Универсальные герои получают треть этого значения ко всем атрибутам.",
          "short": "+3"
        },
        {
          "id": "all_stat_1",
          "gameId": 112,
          "cost": 1,
          "value": 2.0,
          "type": "bonus_all_stat",
          "requires": [
            "primary_stat_2"
          ],
          "name": "Все атрибуты",
          "description": "+2 ко всем атрибутам.",
          "short": "+2"
        },
        {
          "id": "starting_augment_1",
          "gameId": 19,
          "cost": 3,
          "value": 1.0,
          "type": "starting_enchantment_scroll",
          "requires": [
            "all_stat_1"
          ],
          "name": "Стартовая примочка",
          "description": "В начале забега герой получает случайную обычную примочку.",
          "short": "+1"
        },
        {
          "id": "primary_stat_3",
          "gameId": 93,
          "cost": 2,
          "value": 3.0,
          "type": "bonus_primary_stat",
          "requires": [
            "starting_augment_1"
          ],
          "name": "Основной атрибут",
          "description": "+3 к основному атрибуту. Универсальные герои получают треть этого значения ко всем атрибутам.",
          "short": "+3"
        },
        {
          "id": "starting_augment_2",
          "gameId": 20,
          "cost": 2,
          "value": 1.0,
          "type": "starting_enchantment_scroll_upgrade",
          "requires": [
            "primary_stat_3"
          ],
          "name": "Качество стартовой примочки",
          "description": "Стартовая примочка повышается на одну ступень редкости.",
          "short": "↑1"
        },
        {
          "id": "all_stat_2",
          "gameId": 129,
          "cost": 2,
          "value": 3.0,
          "type": "bonus_all_stat",
          "requires": [
            "starting_augment_2"
          ],
          "name": "Все атрибуты",
          "description": "+3 ко всем атрибутам.",
          "short": "+3"
        },
        {
          "id": "starting_augment_3",
          "gameId": 21,
          "cost": 6,
          "value": 1.0,
          "type": "starting_enchantment_scroll_upgrade",
          "requires": [
            "all_stat_2"
          ],
          "name": "Качество стартовой примочки",
          "description": "Стартовая примочка повышается на одну ступень редкости.",
          "short": "↑1"
        }
      ]
    }
  ]
};
if(typeof module==='object'&&module.exports)module.exports=data;else root.MIDWAY_EXCHANGE=data;
})(typeof globalThis!=='undefined'?globalThis:this);

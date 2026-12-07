"""Minimal regression fixtures for the observed EVENT_ID_DARK_CARNIVAL layout."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('game_schema', Path(__file__).with_name('read-game-schema.py'))
game_schema = importlib.util.module_from_spec(spec)
spec.loader.exec_module(game_schema)

# The references with value 1 are prerequisite counts, not action IDs.
FIXTURE = '''
"EVENT_ID_DARK_CARNIVAL" {
 "event_actions" {
  "dark_carnival_ach_play_the_mode_reward" {
   "action_id" "14400"
   "prerequisite_actions" { "dark_carnival_ach_play_the_mode_unlock" "1" }
  }
  "dark_carnival_ach_play_the_mode_unlock" { "action_id" "14300" "max_grants" "1" }
  "dark_carnival_ach_beat_a3_hero_axe" { "action_id" "14200" }
  "dark_carnival_hero_unlock_axe" { "action_id" "12012" }
 }
}
'''


class GameSchemaTests(unittest.TestCase):
    def test_explicit_ids_ignore_nested_prerequisite_counts(self):
        for encoding in ('utf-8', 'utf-16'):
            result = game_schema.action_map(FIXTURE.encode(encoding))
            self.assertEqual(result['actions']['dark_carnival_ach_play_the_mode_unlock'], 14300)
            self.assertEqual(result['actions']['dark_carnival_ach_beat_a3_hero_axe'], 14200)
            self.assertEqual(result['actions']['dark_carnival_hero_unlock_axe'], 12012)
            self.assertEqual(len(result['sha256']), 64)

    def test_unknown_or_ambiguous_layout_is_rejected(self):
        invalid = [FIXTURE.replace('event_actions', 'new_layout'),
                   FIXTURE.replace('EVENT_ID_DARK_CARNIVAL', 'EVENT_ID_OTHER'),
                   FIXTURE.replace('"action_id" "14200"', '"id" "14200"'),
                   FIXTURE.replace('"action_id" "14200"', '"action_id" "14200" "action_id" "14200"'),
                   FIXTURE.replace('"action_id" "14200"', '"action_id" "14300"'),
                   FIXTURE.replace('"action_id" "14200"', '"action_id" "4294967296"')]
        for text in invalid:
            with self.subTest(text=text), self.assertRaises(ValueError):
                game_schema.action_map(text.encode())


if __name__ == '__main__':
    unittest.main()

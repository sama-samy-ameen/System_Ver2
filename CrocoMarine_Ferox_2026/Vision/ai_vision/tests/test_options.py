import unittest

from ai_vision.config import load_config
from ai_vision.decoder import options as act


class OptionsTest(unittest.TestCase):
    def test_every_action_has_a_description(self):
        missing = set(act.ALL_ACTIONS) - set(act.ACTION_DESCRIPTIONS)
        self.assertEqual(missing, set())

    def test_choice_criteria(self):
        criteria = act.choice_criteria([act.RUN_OPENCV, act.PROPOSE_STOP])
        self.assertEqual(list(criteria), [act.RUN_OPENCV, act.PROPOSE_STOP])
        self.assertTrue(all(isinstance(v, str) and v for v in criteria.values()))

    def test_permitted_is_frozen_set(self):
        self.assertIsInstance(act.PERMITTED_ACTIONS, frozenset)
        self.assertEqual(set(act.PERMITTED_ACTIONS), set(act.ALL_ACTIONS))


if __name__ == "__main__":
    unittest.main()

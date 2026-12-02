import unittest

from ai_vision.decoder import options as act
from ai_vision.decoder.base import Decision, DecoderState, validate_decision
from ai_vision.decoder.mock import MockDecoder


class DecoderTest(unittest.TestCase):
    def test_needs_frame_first(self):
        state = DecoderState(text="", allowed_actions=list(act.PERMITTED_ACTIONS), frame_id=None)
        self.assertEqual(MockDecoder().decide(state).action, act.REQUEST_NEW_FRAME)

    def test_runs_opencv_without_detection(self):
        state = DecoderState(text="", allowed_actions=list(act.PERMITTED_ACTIONS),
                             frame_id=0, measurements={})
        self.assertEqual(MockDecoder().decide(state).action, act.RUN_OPENCV)

    def test_stops_when_parking_verified(self):
        state = DecoderState(text="", allowed_actions=list(act.PERMITTED_ACTIONS), frame_id=0,
                             measurements={"parking": {"success": True},
                                           "red_box_opencv": {"best": {}}})
        self.assertEqual(MockDecoder().decide(state).action, act.PROPOSE_STOP)

    def test_script_and_policy(self):
        scripted = MockDecoder(script=[Decision(action=act.RUN_OPENCV, confidence=0.8)])
        state = DecoderState(text="", allowed_actions=list(act.PERMITTED_ACTIONS), frame_id=0)
        self.assertEqual(scripted.decide(state).action, act.RUN_OPENCV)

    def test_validate_rejects_unknown_action(self):
        decision = validate_decision(Decision(action="DO_A_BARREL_ROLL", confidence=0.9),
                                     list(act.PERMITTED_ACTIONS))
        self.assertFalse(decision.valid)

    def test_validate_clamps_confidence(self):
        decision = validate_decision(Decision(action=act.RUN_OPENCV, confidence=5.0),
                                     list(act.PERMITTED_ACTIONS))
        self.assertEqual(decision.confidence, 1.0)


if __name__ == "__main__":
    unittest.main()

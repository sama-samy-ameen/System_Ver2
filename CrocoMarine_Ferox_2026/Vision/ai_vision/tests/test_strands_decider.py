import unittest

from ai_vision.config import load_config
from ai_vision.decoder import options as act
from ai_vision.decoder.base import DecoderState
from ai_vision.decoder.strands_decider import StrandsDeciderAdapter, _parse_choice


class StrandsDeciderTest(unittest.TestCase):
    def test_parse_real_answer_shape(self):
        answer = {
            "model": "strands-decider-2B",
            "answers": {"action": {"type": "choice", "choice": "RUN_OPENCV",
                                   "confidence": 0.72,
                                   "probabilities": {"RUN_OPENCV": 0.72, "PROPOSE_STOP": 0.28}}},
            "latency_ms": 12.3,
        }
        parsed = _parse_choice(answer, list(act.PERMITTED_ACTIONS))
        self.assertEqual(parsed["choice"], "RUN_OPENCV")
        self.assertAlmostEqual(parsed["confidence"], 0.72)

    def test_parse_distribution_shape(self):
        answer = {"scores": {"RUN_OPENCV": 3.0, "PROPOSE_STOP": 1.0}}
        parsed = _parse_choice(answer, list(act.PERMITTED_ACTIONS))
        self.assertEqual(parsed["choice"], "RUN_OPENCV")

    def test_decider_url_marks_loaded(self):
        cfg = load_config()
        cfg.model.decider_url = "http://127.0.0.1:8000"
        adapter = StrandsDeciderAdapter(cfg)
        self.assertTrue(adapter.loaded)
        self.assertIs(adapter.load(), adapter)  # load() is a no-op when loaded

    def test_http_request_shape_and_decision(self):
        cfg = load_config()
        cfg.model.decider_url = "http://127.0.0.1:8000"
        adapter = StrandsDeciderAdapter(cfg)
        captured = {}

        def fake_query(request):
            captured.update(request)
            return {"answers": {"action": {"type": "choice", "choice": "RUN_OPENCV",
                                           "confidence": 0.9}}}

        adapter._http_query = fake_query  # type: ignore[assignment]
        state = DecoderState(text="s", allowed_actions=list(act.PERMITTED_ACTIONS), frame_id=0)
        decision = adapter.decide(state)
        self.assertEqual(decision.action, act.RUN_OPENCV)

        question = captured["questions"]["action"]
        self.assertEqual(question["type"], "choice")
        self.assertIn("RUN_OPENCV", question["criteria"])
        self.assertNotIn("options", question)
        self.assertEqual(captured["state"], "s")

    def test_rejects_unknown_choice(self):
        with self.assertRaises(Exception):
            _parse_choice({"answers": {"action": {"choice": "TELEPORT"}}},
                          list(act.PERMITTED_ACTIONS))


if __name__ == "__main__":
    unittest.main()

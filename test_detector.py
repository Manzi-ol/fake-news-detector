import unittest

from app import app
from detector import analyze


FAKE = (
    "SHOCKING!!! You won't believe this MIRACLE cure that doctors HATE. "
    "Share before it's deleted! Click here now!!! The secret they don't want you to know!!!"
)

CREDIBLE = (
    "According to a study published in the Journal of Public Health, researchers at the "
    "University of Kigali found that walking 30 minutes a day improves heart health. "
    "The data from 1,200 adults was reported by the national broadcaster and the "
    "spokesperson said the official statement will be released on Friday."
)


class DetectorTests(unittest.TestCase):
    def test_clickbait_text_scores_high(self):
        result = analyze(FAKE)
        self.assertGreaterEqual(result["score"], 65)
        self.assertEqual(result["label"], "likely misleading")
        self.assertTrue(any(r["signal"] == "clickbait" for r in result["reasons"]))

    def test_sourced_text_scores_low(self):
        result = analyze(CREDIBLE)
        self.assertLess(result["score"], 35)
        self.assertEqual(result["label"], "likely credible")
        self.assertTrue(result["features"]["sourcing_hits"])

    def test_short_text_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze("Too short")

    def test_confidence_is_bounded(self):
        for text in (FAKE, CREDIBLE):
            confidence = analyze(text)["confidence"]
            self.assertGreaterEqual(confidence, 35)
            self.assertLessEqual(confidence, 95)

    def test_features_are_reported(self):
        features = analyze(FAKE)["features"]
        self.assertGreater(features["caps_ratio"], 0.1)
        self.assertGreaterEqual(features["exclamations"], 4)
        self.assertIn("shocking", features["clickbait_hits"])

    def test_vague_sourcing_is_flagged(self):
        result = analyze("Sources say the bridge is closed. Many believe it will reopen soon.")
        signals = [reason["signal"] for reason in result["reasons"]]
        self.assertIn("vague_sourcing", signals)


class DetectorApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_index_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Fake News Detector", response.data)

    def test_analyze_endpoint(self):
        response = self.client.post("/api/analyze", json={"text": CREDIBLE})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["label"], "likely credible")

    def test_analyze_rejects_short_text(self):
        response = self.client.post("/api/analyze", json={"text": "hi"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_ai_flag_without_key(self):
        response = self.client.post("/api/analyze", json={"text": CREDIBLE, "use_ai": True})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertFalse(data["ai_available"])
        self.assertIsNone(data["ai_review"])


if __name__ == "__main__":
    unittest.main()
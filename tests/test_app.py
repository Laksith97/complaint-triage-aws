"""Offline tests of PII protection, output validation, guardrails and failure handling."""

import io
import json
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app/src"))
import app  # noqa: E402

GOOD = {"sentiment": "negative", "urgency": "medium", "summary": "Customer was charged twice.",
        "recommendedAction": "Check the duplicate charge."}


class FakeAws:
    """Stands in for both runtime clients and records what reached each model."""

    def __init__(self, output=None, fail=(), block=None, score=0.36):
        self.output = json.dumps(GOOD) if output is None else output
        self.fail, self.block, self.score, self.sent = fail, block, score, []

    def apply_guardrail(self, source, content, **_):
        if "guardrail" in self.fail:
            raise TimeoutError
        if source == self.block:
            return {"action": "GUARDRAIL_INTERVENED", "outputs": [{"text": "blocked"}],
                    "assessments": [{"contentPolicy": {"filters": [{"action": "BLOCKED"}]}}]}
        return {"action": "NONE"}

    def invoke_endpoint(self, Body, **_):
        if "classifier" in self.fail:
            raise TimeoutError
        self.sent.append(json.loads(Body)["message"])
        insight = {"category": "billing", "score": self.score, "modelVersion": "v1"}
        return {"Body": io.BytesIO(json.dumps(insight).encode())}

    def converse(self, messages, **_):
        if "fm" in self.fail:
            raise TimeoutError
        self.sent.append(messages[0]["content"][0]["text"])
        return {"stopReason": "end_turn",
                "output": {"message": {"content": [{"text": self.output}]}}}


class TriageTest(unittest.TestCase):
    def setUp(self):
        os.environ.update(GUARDRAIL_ID="g", GUARDRAIL_VERSION="1", ENDPOINT_NAME="e",
                          BEDROCK_MODEL_ID="m", MIN_SCORE="0.30")

    def run_with(self, message="I was charged twice.", **kwargs):
        fake = FakeAws(**kwargs)
        app._clients.update({"bedrock-runtime": fake, "sagemaker-runtime": fake})
        return app.triage(message), fake

    def test_routed(self):
        result, _ = self.run_with()
        self.assertEqual((result["status"], result["queue"]), ("ROUTED", "billing"))

    def test_pii_never_reaches_models(self):
        secrets = ["nimal@example.com", "+94 77 123 4567", "901234567V", "4111 1111 1111 1111"]
        _, fake = self.run_with(" and ".join(secrets))
        self.assertEqual(len(fake.sent), 2)
        for text in fake.sent:
            for secret in secrets:
                self.assertNotIn(secret, text)

    def test_blocked_input_calls_no_model(self):
        result, fake = self.run_with(block="INPUT")
        self.assertEqual(result["reasons"], ["input_blocked"])
        self.assertEqual(fake.sent, [])

    def test_blocked_output_is_withheld(self):
        result, _ = self.run_with(block="OUTPUT")
        self.assertEqual(result["reasons"], ["output_blocked"])
        self.assertIsNone(result["analysis"])

    def test_invalid_outputs_are_rejected(self):
        for bad in ["not json", json.dumps({**GOOD, "urgency": "extreme"}),
                    json.dumps({**GOOD, "extra": 1}),
                    json.dumps({**GOOD, "summary": "Mail a@b.com"}),
                    json.dumps({**GOOD, "recommendedAction": "Visit http://x.test"})]:
            result, _ = self.run_with(output=bad)
            self.assertEqual(result["reasons"], ["invalid_model_output"], bad)

    def test_dependency_failures_fall_back_to_review(self):
        for dependency, reason in [("guardrail", "guardrail_unavailable"),
                                   ("classifier", "classifier_unavailable"),
                                   ("fm", "foundation_model_unavailable")]:
            result, fake = self.run_with(fail=(dependency,))
            self.assertEqual((result["status"], result["reasons"]), ("MANUAL_REVIEW", [reason]))
            if dependency == "guardrail":
                self.assertEqual(fake.sent, [])

    def test_low_confidence_goes_to_review(self):
        result, _ = self.run_with(score=0.26)
        self.assertEqual(result["reasons"], ["low_confidence"])

    def test_invalid_request(self):
        self.assertEqual(app.lambda_handler({"body": '{"message": ""}'}, None)["statusCode"], 400)


if __name__ == "__main__":
    unittest.main()

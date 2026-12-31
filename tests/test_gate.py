"""Local proof that a model below the release criteria is rejected."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dataset import split_complaints  # noqa: E402
from gate import THRESHOLDS, passes  # noqa: E402


def evaluate(directory):
    archive = directory / "model.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for name in ("complaint_classifier.joblib", "model-version.txt"):
            tar.add(directory / name, arcname=name)
    report = directory / "evaluation.json"
    subprocess.run([sys.executable, str(ROOT / "src/evaluate.py"), "--model", str(archive),
                    "--data", str(ROOT / "data/complaints.csv"), "--report", str(report)],
                   check=True, stdout=subprocess.DEVNULL)
    return json.loads(report.read_text())


def show(name, report):
    metrics = report["multiclass_classification_metrics"]
    values = {key: round(metrics[key]["value"], 3) for key in THRESHOLDS}
    print(f"\n{name}: {values} minimum={THRESHOLDS} -> {'PASS' if passes(report) else 'REJECTED'}")


class ReleaseGateTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def test_workshop_model_passes(self):
        env = {**os.environ, "WORKSHOP_MODEL_DIR": str(self.directory),
               "WORKSHOP_MODEL_VERSION": "local-good"}
        subprocess.run([sys.executable, str(ROOT / "src/train.py")], env=env, check=True,
                       stdout=subprocess.DEVNULL)
        report = evaluate(self.directory)
        show("good model", report)
        self.assertTrue(passes(report))

    def test_model_trained_on_wrong_labels_is_rejected(self):
        texts, _, labels, _ = split_complaints(ROOT / "data/complaints.csv")
        names = sorted(set(labels))
        wrong = [names[(names.index(label) + 1) % len(names)] for label in labels]
        model = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
                          ("classifier", LogisticRegression(max_iter=1000))]).fit(texts, wrong)
        joblib.dump(model, self.directory / "complaint_classifier.joblib")
        (self.directory / "model-version.txt").write_text("local-bad\n")
        report = evaluate(self.directory)
        show("bad model", report)
        self.assertFalse(passes(report))

    def test_pipeline_fails_instead_of_registering(self):
        arguments = ["b", "s3://b/d.csv", "t", "s", "r", "g", "v", "a", "b", "c"]
        output = subprocess.run(
            [sys.executable, str(ROOT / "scripts/pipeline-definition.py"), *arguments],
            check=True, capture_output=True, text=True).stdout
        gate = json.loads(output)["Steps"][-1]["Arguments"]
        self.assertEqual(len(gate["Conditions"]), len(THRESHOLDS))
        self.assertEqual(gate["IfSteps"][0]["Type"], "RegisterModel")
        self.assertEqual(gate["ElseSteps"][0]["Type"], "Fail")


if __name__ == "__main__":
    unittest.main()

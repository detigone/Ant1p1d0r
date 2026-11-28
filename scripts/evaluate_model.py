from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from ant1p1d0r.moderation.classifier import OnnxTextClassifier


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate a local ONNX classifier against a labeled JSONL dataset."
    )
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--labels", default="non-toxic,insult,obscenity,threat,dangerous")
    parser.add_argument("--threshold", type=float, default=0.72)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--output-mode", choices=("auto", "probabilities", "multiclass", "multilabel"),
                        default="multilabel")
    args = parser.parse_args()

    if not 0 < args.threshold < 1:
        parser.error("--threshold must be between 0 and 1")
    if not args.dataset.is_file():
        parser.error(f"Dataset not found: {args.dataset}")

    classifier = OnnxTextClassifier(
        args.model, args.tokenizer, args.labels.split(","),
        threshold=0.0, max_length=args.max_length, output_mode=args.output_mode,
    )
    labels = classifier.labels
    counts = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    total = 0

    with args.dataset.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                sample = json.loads(line)
                text = sample["text"]
                expected = set(sample["labels"])
                if not isinstance(text, str) or not isinstance(sample["labels"], list):
                    raise TypeError("text must be a string and labels must be an array")
                unknown = expected - set(labels)
                if unknown:
                    raise ValueError(f"unknown labels: {sorted(unknown)}")
            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
                raise SystemExit(f"Invalid dataset line {line_number}: {error}") from error

            scores = classifier.predict_scores(text)
            predicted = {label for label, score in scores.items() if score >= args.threshold}
            for label in labels:
                actual = label in expected
                detected = label in predicted
                if actual and detected:
                    counts[label]["tp"] += 1
                elif detected:
                    counts[label]["fp"] += 1
                elif actual:
                    counts[label]["fn"] += 1
            total += 1

    if not total:
        raise SystemExit("Dataset contains no labeled examples")

    report = {"samples": total, "threshold": args.threshold, "labels": {}}
    for label in labels:
        values = counts[label]
        precision = values["tp"] / (values["tp"] + values["fp"]) if values["tp"] + values["fp"] else 0
        recall = values["tp"] / (values["tp"] + values["fn"]) if values["tp"] + values["fn"] else 0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
        report["labels"][label] = {
            **values, "precision": round(precision, 4),
            "recall": round(recall, 4), "f1": round(f1, 4),
        }

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

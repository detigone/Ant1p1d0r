from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect an offline ONNX text classifier bundle.")
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--tokenizer", required=True, type=Path)
    parser.add_argument("--max-length", type=int, default=256)
    args = parser.parse_args()

    if not args.model.is_file():
        parser.error(f"Model file does not exist: {args.model}")
    if not args.tokenizer.is_file():
        parser.error(f"Tokenizer file does not exist: {args.tokenizer}")

    try:
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
    except ImportError as error:
        raise SystemExit(
            "Install the optional runtime first: python -m pip install -e '.[local-model]'"
        ) from error

    tokenizer = Tokenizer.from_file(str(args.tokenizer))
    session = ort.InferenceSession(str(args.model), providers=["CPUExecutionProvider"])
    input_names = {item.name for item in session.get_inputs()}
    required = {"input_ids", "attention_mask"}
    missing = required - input_names
    if missing:
        raise SystemExit(f"Incompatible model; missing inputs: {sorted(missing)}")

    encoded = tokenizer.encode("A neutral model validation sentence.")
    ids = encoded.ids[:args.max_length]
    mask = [1] * len(ids)
    pad_id = tokenizer.token_to_id("[PAD]")
    if pad_id is None:
        pad_id = 0
    padding = args.max_length - len(ids)
    ids += [pad_id] * padding
    mask += [0] * padding
    inputs = {
        "input_ids": np.asarray([ids], dtype=np.int64),
        "attention_mask": np.asarray([mask], dtype=np.int64),
    }
    if "token_type_ids" in input_names:
        inputs["token_type_ids"] = np.zeros((1, args.max_length), dtype=np.int64)

    outputs = session.run(None, {key: value for key, value in inputs.items()
                                 if key in input_names})
    report = {
        "provider": "CPUExecutionProvider",
        "inputs": [{"name": item.name, "shape": item.shape, "type": item.type}
                   for item in session.get_inputs()],
        "outputs": [{"name": item.name, "shape": list(np.asarray(value).shape),
                     "dtype": str(np.asarray(value).dtype)} for item, value
                    in zip(session.get_outputs(), outputs, strict=False)],
        "tokenizer_vocab_size": tokenizer.get_vocab_size(),
        "max_length": args.max_length,
        "smoke_test": "passed",
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

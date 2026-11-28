# Local ONNX classifier

Ant1p1d0r can run a neural text classifier entirely on the machine hosting the bot. It does not send message content to an inference provider.

## Bundle contract

The configured model must:

- Be an ONNX text-classification graph.
- Accept `input_ids` and `attention_mask` as rank-2 integer tensors.
- Optionally accept `token_type_ids`.
- Return one classification tensor as the first output.
- Use the exact label order configured in `MODEL_LABELS`.
- Have a tokenizer exported as Hugging Face Tokenizers `tokenizer.json`.

The current adapter targets fixed-length inputs and pads with the tokenizer's `[PAD]` token (or ID 0 if absent).

## Install and validate

```powershell
python -m pip install -e ".[local-model]"
python scripts/inspect_model.py --model models/moderation.onnx --tokenizer models/tokenizer.json --max-length 256
```

The inspection script runs a real CPU inference pass and reports tensor names and shapes. Do not configure a model until this smoke test succeeds.

## Configure

```dotenv
LOCAL_MODEL_PATH=models/moderation.onnx
LOCAL_TOKENIZER_PATH=models/tokenizer.json
MODEL_LABELS=spam,toxicity,advertisement
MODEL_THRESHOLD=0.72
MODEL_MAX_LENGTH=256
MODEL_OUTPUT_MODE=auto
```

Label order is model-specific. It must match the model's training/export metadata, not an assumed order.

## Output modes

- `auto`: preserve normalized probability vectors; otherwise apply softmax.
- `probabilities`: use output values as probabilities without transformation.
- `multiclass`: apply softmax to logits.
- `multilabel`: apply independent sigmoid functions to logits.

Use `multilabel` only when the model was trained with independent labels. Softmax is not suitable for multilabel classification.

## Model selection checklist

Evaluate candidate models on representative, consented server messages before production. Check Russian slang, misspellings, quoted speech, sarcasm, neutral disagreement, and adversarial obfuscation. Record precision and recall per label, false-positive rate, latency, memory use, and license. Never infer a moderation violation from a person's identity or protected characteristics.

The built-in lexical classifier remains active as a deterministic fallback if the ONNX model is missing or inference fails.

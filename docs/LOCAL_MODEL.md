# Local ONNX classifier

Ant1p1d0r runs inference on the machine hosting the bot. Message content is not sent to an inference provider and no paid AI API is required.

## Recommended starter model: Russian RuBERT-tiny

The default configuration targets [onnx-community/rubert-tiny-toxicity-ONNX](https://huggingface.co/onnx-community/rubert-tiny-toxicity-ONNX), an MIT-licensed ONNX export of a model fine-tuned for short, informal Russian social-media text. It predicts five multilabel scores in this order:

1. `non-toxic`
2. `insult`
3. `obscenity`
4. `threat`
5. `dangerous`

The int8 ONNX weights are approximately 12 MB; the tokenizer is approximately 706 KB. The model card reports per-label ROC-AUC values on its development set, but those are not a guarantee of performance on this Discord server. The model is a Russian-language starter, not a universal multilingual classifier.

## Download and validate

```powershell
python -m pip install -e ".[local-model]"
python scripts/download_model.py
python scripts/inspect_model.py --model models/rubert-tiny-toxicity-int8.onnx --tokenizer models/tokenizer.json --max-length 256
```

The downloader retrieves the model and tokenizer from Hugging Face. Model binaries are not committed to this repository. Check the upstream model card and license before redistribution.

## Configure

The supplied `.env.example` contains the matching defaults:

```dotenv
LOCAL_MODEL_PATH=models/rubert-tiny-toxicity-int8.onnx
LOCAL_TOKENIZER_PATH=models/tokenizer.json
MODEL_LABELS=non-toxic,insult,obscenity,threat,dangerous
MODEL_THRESHOLD=0.72
MODEL_MAX_LENGTH=256
MODEL_OUTPUT_MODE=multilabel
```

The label order must match the model output. `multilabel` applies an independent sigmoid to each logit. Do not use softmax for this model.

## Evaluate against server data

Prepare a UTF-8 JSONL file where each line contains the message text and all expected labels. Example:

```json
{"text":"Нейтральное сообщение","labels":["non-toxic"]}
{"text":"Оскорбительное сообщение","labels":["insult","obscenity"]}
```

Use a dataset that the server owner is authorized to process. Remove usernames, IDs, invite tokens, and other personal data before evaluation.

```powershell
python scripts/evaluate_model.py --model models/rubert-tiny-toxicity-int8.onnx --tokenizer models/tokenizer.json --dataset data/evaluation.jsonl --threshold 0.72 --output-mode multilabel
```

The evaluator reports precision, recall and F1 per label. Compare multiple thresholds and prioritize false-positive control. Keep the bot in review mode while calibrating.

## Bundle contract

The configured model must:

- Be an ONNX text-classification graph.
- Accept `input_ids` and `attention_mask` as rank-2 integer tensors.
- Optionally accept `token_type_ids`.
- Return one classification tensor as the first output.
- Have a Hugging Face Tokenizers `tokenizer.json`.

The adapter pads with the tokenizer's `[PAD]` token (or ID 0 if absent). The inspection script runs a CPU inference pass and reports input/output names and shapes.

## Evaluation before enforcement

Start in `MODERATION_MODE=review`. Test with consented, representative server messages, including quoted insults, friendly banter, slang, misspellings, sarcasm, neutral disagreement, and adversarial obfuscation. Record precision, recall, false-positive rate, latency, and memory use. Tune thresholds per category if the model is later extended to support per-label thresholds.

The built-in lexical classifier remains active as a deterministic fallback if model files are absent or inference fails. Neural signals are advisory and do not independently trigger automatic deletion.

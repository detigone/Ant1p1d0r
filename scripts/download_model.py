from __future__ import annotations

import argparse
import shutil
import urllib.request
from pathlib import Path


MODEL_REPO = "onnx-community/rubert-tiny-toxicity-ONNX"
FILES = {
    "onnx/model_int8.onnx": "rubert-tiny-toxicity-int8.onnx",
    "tokenizer.json": "tokenizer.json",
}


def download_file(source: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    request = urllib.request.Request(
        source,
        headers={"User-Agent": "Ant1p1d0r-model-setup/0.1"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            with temporary.open("wb") as output:
                shutil.copyfileobj(response, output)
        if temporary.stat().st_size == 0:
            raise RuntimeError(f"Downloaded empty file: {destination.name}")
        temporary.replace(destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Download the MIT-licensed Russian RuBERT-tiny ONNX moderation model."
    )
    parser.add_argument("--output", type=Path, default=Path("models"))
    args = parser.parse_args()

    for remote_path, local_name in FILES.items():
        url = f"https://huggingface.co/{MODEL_REPO}/resolve/main/{remote_path}?download=true"
        destination = args.output / local_name
        print(f"Downloading {remote_path}...")
        download_file(url, destination)
        print(f"Saved {destination} ({destination.stat().st_size:,} bytes)")

    print("Model bundle downloaded. Run scripts/inspect_model.py before enabling it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env bash
# One-time: install the free offline Piper engine and the Jordanian Arabic voice, then record the audio pack.
# Free and open source; after this, everything runs offline. Re-run any time: finished clips are skipped.
set -euo pipefail
cd "$(dirname "$0")/.."
VOICE=ar_JO-kareem-medium
BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium"
mkdir -p data/voices
echo "== 1/3 Installing the Piper speech engine (free, open source)"
python3 -m pip install --quiet "piper-tts>=1.2"
echo "== 2/3 Downloading the Arabic (Jordan) voice, about 63 MB, once"
[ -f "data/voices/${VOICE}.onnx" ] || curl -fL --progress-bar -o "data/voices/${VOICE}.onnx" "${BASE}/${VOICE}.onnx"
[ -f "data/voices/${VOICE}.onnx.json" ] || curl -fsSL -o "data/voices/${VOICE}.onnx.json" "${BASE}/${VOICE}.onnx.json"
curl -fsSL -o "data/voices/${VOICE}.MODEL_CARD.txt" "${BASE}/MODEL_CARD" || true
echo "== 3/3 Recording the audio pack (letters, texts and vocabulary first; about 9,000 clips)"
python3 scripts/build_arabic_audio.py --only letters,texts,vocab
python3 scripts/build_arabic_audio.py
echo "All set. Refresh the Arabic page in the browser and tap Read-to-Me."

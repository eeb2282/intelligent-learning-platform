"""Record the Arabic audio pack for Read-to-Me with a free, offline voice that follows harakat.

    python3 scripts/build_arabic_audio.py                 # everything (about 9,000 clips), resumable
    python3 scripts/build_arabic_audio.py --only letters,texts,vocab
    python3 scripts/build_arabic_audio.py --limit 50      # quick trial
    python3 scripts/build_arabic_audio.py --dry-run       # count only

Needs, once (scripts/setup_arabic_voice.sh does both):
  * the open-source Piper engine:  pip install piper-tts
  * the Jordanian Arabic voice "ar_JO-kareem-medium" in data/voices/

Clips go to data/audio/ar/ (not committed). On macOS they are compressed to AAC (.m4a) with the built-in
`afconvert`; elsewhere they stay .wav. Re-running skips clips that already exist, so it can be stopped and
resumed at any time. Nothing is sent anywhere: synthesis runs on this computer.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from domain.arabic import audio  # noqa: E402

DEFAULT_MODEL = ROOT / "data" / "voices" / "ar_JO-kareem-medium.onnx"


def load_voice(model):
    try:
        from piper import PiperVoice
    except ImportError:
        sys.exit("Piper is not installed. Run: bash scripts/setup_arabic_voice.sh")
    if not Path(model).exists():
        sys.exit(f"Voice model not found at {model}. Run: bash scripts/setup_arabic_voice.sh")
    return PiperVoice.load(str(model))


def synthesize(voice, text, wav_path, length_scale):
    """Write one WAV clip; supports piper-tts 1.2 and 1.3+ APIs."""
    with wave.open(str(wav_path), "wb") as wf:
        if hasattr(voice, "synthesize_wav"):  # piper-tts >= 1.3
            try:
                from piper import SynthesisConfig
                voice.synthesize_wav(text, wf, syn_config=SynthesisConfig(length_scale=length_scale))
            except ImportError:
                voice.synthesize_wav(text, wf)
        else:  # piper-tts 1.2
            voice.synthesize(text, wf, length_scale=length_scale)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=str(DEFAULT_MODEL))
    ap.add_argument("--only", default="", help="comma list of groups: letters,texts,vocab,grammar,words")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--length-scale", type=float, default=1.1, help=">1 speaks a little slower (clearer for children)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    plan = audio.clip_plan()
    if args.only:
        groups = set(args.only.split(","))
        plan = [p for p in plan if p[2] in groups]
    todo = [p for p in plan if audio.path_for(p[0]) is None]
    if args.limit:
        todo = todo[:args.limit]
    print(f"{len(plan)} clips planned, {len(plan) - len([p for p in plan if audio.path_for(p[0]) is None])} already recorded, "
          f"{len(todo)} to record now.")
    if args.dry_run or not todo:
        return 0

    voice = load_voice(args.model)
    afconvert = shutil.which("afconvert")
    started, done = time.time(), 0
    with tempfile.TemporaryDirectory() as tmp:
        for k, text, _group in todo:
            folder = audio.AUDIO_DIR / k[:2]
            folder.mkdir(parents=True, exist_ok=True)
            wav = Path(tmp) / f"{k}.wav"
            try:
                synthesize(voice, text, wav, args.length_scale)
                if afconvert:
                    out = folder / f"{k}.m4a"
                    subprocess.run([afconvert, "-f", "m4af", "-d", "aac", "-b", "64000", str(wav), str(out)],
                                   check=True, capture_output=True)
                else:
                    shutil.move(str(wav), folder / f"{k}.wav")
            except Exception as exc:  # noqa: BLE001 - keep going; report at the end
                print(f"  skipped ({type(exc).__name__}): {text[:40]}")
                continue
            done += 1
            if done % 200 == 0 or done == len(todo):
                rate = done / max(time.time() - started, 0.1)
                print(f"  {done}/{len(todo)} recorded ({rate:.1f}/s, about {int((len(todo) - done) / max(rate, 0.01) / 60)} min left)")
    print("Done. Read-to-Me now plays these recordings first and uses the device voice only for anything missing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

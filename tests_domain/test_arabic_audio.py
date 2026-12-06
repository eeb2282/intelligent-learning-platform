"""Arabic audio pack: keys and chunking must match what the browser requests (static/js/arabic.js)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

import domain  # noqa: F401
from domain.arabic import audio

ROOT = Path(__file__).resolve().parents[1]


class AudioKeyTests(unittest.TestCase):
    def test_key_ignores_spacing_and_punctuation_but_not_harakat(self):
        a = audio.key("ذَهَبَ سَمِيرٌ إِلَى السُّوقِ.")
        self.assertEqual(a, audio.key("  ذَهَبَ  سَمِيرٌ إِلَى السُّوقِ ،"))
        self.assertEqual(a, audio.key("«ذَهَبَ سَمِيرٌ» إِلَى السُّوقِ؟"))
        self.assertNotEqual(audio.key("كَتَبَ"), audio.key("كُتِبَ"))
        self.assertEqual(audio.key("..."), "")

    def test_path_for_rejects_anything_but_a_hex_key(self):
        self.assertIsNone(audio.path_for("../../etc/passwd"))
        self.assertIsNone(audio.path_for("a" * 39))

    def test_plan_covers_every_text_sentence_and_letter(self):
        from domain import arabic
        keys = {k for k, _t, _g in audio.clip_plan()}
        for t in arabic.TEXTS:
            for s in t["sentences"]:
                for c in audio.chunks(s):
                    self.assertIn(audio.key(c), keys, c)
        for x in arabic.LETTERS:
            for h in x["harakat"]:
                self.assertIn(audio.key(h), keys)

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_python_chunking_matches_the_browser(self):
        texts = [t for _g, t in audio.learner_strings()][:3000]
        js = ("const H=require(%s);const t=JSON.parse(require('fs').readFileSync(0,'utf8'));"
              "process.stdout.write(JSON.stringify(t.map(x=>H.splitSentences(x))));") % json.dumps(str(ROOT / "static/js/arabic.js"))
        out = subprocess.run(["node", "-e", js], input=json.dumps(texts), capture_output=True, text=True, check=True)
        browser = json.loads(out.stdout)
        mismatches = [(t, b, audio.chunks(t)) for t, b in zip(texts, browser)
                      if [audio.key(c) for c in b] != [audio.key(c) for c in audio.chunks(t)]]
        self.assertEqual(mismatches[:3], [])

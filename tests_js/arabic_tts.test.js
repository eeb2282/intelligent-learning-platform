// Pure Read-to-Me helpers in static/js/arabic.js. Run: node tests_js/arabic_tts.test.js
const H = require("../static/js/arabic.js");
const assert = require("assert");
const fs = require("fs");
const path = require("path");
let n = 0; function t(name, fn) { try { fn(); n++; } catch (e) { console.error("FAIL:", name); throw e; } }

const V = (name, lang, localService, extra) => Object.assign({ name, lang, localService, voiceURI: name }, extra || {});
const windowsVoices = [
  V("Microsoft David - English (United States)", "en-US", true),
  V("Microsoft Hamed Online (Natural) - Arabic (Saudi Arabia)", "ar-SA", false),
  V("Microsoft Hoda - Arabic (Egypt)", "ar-EG", true),
  V("Microsoft Naayf - Arabic (Saudi Arabia)", "ar-SA", true),
];

t("only Arabic voices are ranked", () => {
  const r = H.rankVoices(windowsVoices);
  assert.strictEqual(r.length, 3);
  assert(r.every(v => v.lang.startsWith("ar")));
  assert.deepStrictEqual(H.rankVoices([V("Samantha", "en-US", true)]), []);
  assert.deepStrictEqual(H.rankVoices(null), []);
});
t("local Saudi voice first, local beats online", () => {
  const r = H.rankVoices(windowsVoices).map(v => v.name);
  assert(r[0].includes("Naayf"));
  assert(r.indexOf("Microsoft Hoda - Arabic (Egypt)") < r.findIndex(x => x.includes("Hamed")));
});
t("ar-SA > ar-JO > other Arabic, all else equal", () => {
  const r = H.rankVoices([V("X", "ar-EG", true), V("Y", "ar-JO", true), V("Z", "ar-SA", true)]).map(v => v.lang);
  assert.deepStrictEqual(r, ["ar-SA", "ar-JO", "ar-EG"]);
});
t("Apple MSA voice (ar-001) and Android underscore tags are understood", () => {
  assert(H.isArabicVoice(V("Majed", "ar-001", true)));
  assert(H.isArabicVoice(V("ar", "ar_SA", true)));
  assert(!H.isArabicVoice(V("Arthur", "en-GB", true)));
  assert(H.scoreVoice(V("Majed", "ar-001", true)) > H.scoreVoice(V("Generic", "ar-001", true)));
});
t("pickVoice honours a saved choice, else the best one", () => {
  assert(H.pickVoice(windowsVoices, "Microsoft Hoda - Arabic (Egypt)").name.includes("Hoda"));
  assert(H.pickVoice(windowsVoices, "gone").name.includes("Naayf"));
  assert(H.pickVoice(windowsVoices, "Microsoft David - English (United States)").name.includes("Naayf"));
  assert.strictEqual(H.pickVoice([V("Samantha", "en-US", true)], ""), null);
});
t("network voices are identified honestly", () => {
  assert(H.isNetworkVoice(windowsVoices[1]));
  assert(!H.isNetworkVoice(windowsVoices[3]));
  assert(/online/.test(H.describeVoice(windowsVoices[1])));
  assert(/on this device/.test(H.describeVoice(windowsVoices[3])));
});

t("normalisation keeps every haraka including shadda and sukun", () => {
  for (const w of ["عَلَّمَ", "قَلْبٌ", "كُتُبٌ", "الشَّمْسُ", "كِتَابًا", "كِتَابٍ", "هٰذَا"]) assert.strictEqual(H.normalizeForSpeech(w), w);
});
t("normalisation removes tatweel, quotes, emoji and invisible marks", () => {
  assert.strictEqual(H.normalizeForSpeech("كـتـاب"), "كتاب");
  assert.strictEqual(H.normalizeForSpeech("«يَلْعَبُ»"), "يَلْعَبُ");
  assert.strictEqual(H.normalizeForSpeech("قِطَّةٌ 🔊"), "قِطَّةٌ");
  assert.strictEqual(H.normalizeForSpeech("‏بَابٌ‎"), "بَابٌ");
  assert.strictEqual(H.normalizeForSpeech(null), "");
});
t("Arabic punctuation spacing", () => {
  assert.strictEqual(H.normalizeForSpeech("نَعَمْ ، شُكْرًا ؟"), "نَعَمْ، شُكْرًا؟");
  assert.strictEqual(H.normalizeForSpeech("قَالَ:مَرْحَبًا"), "قَالَ: مَرْحَبًا");
  assert.strictEqual(H.normalizeForSpeech("أَوَّلًا،ثَانِيًا"), "أَوَّلًا، ثَانِيًا");
  assert.strictEqual(H.normalizeForSpeech("مَا هَذَا?"), "مَا هَذَا؟");
  assert.strictEqual(H.normalizeForSpeech("ذَهَبَ   الْوَلَدُ"), "ذَهَبَ الْوَلَدُ");
});
t("a fill-in blank becomes one pause, not doubled punctuation", () => {
  assert.strictEqual(H.normalizeForSpeech("ذَهَبَ ___ إِلَى السُّوقِ."), "ذَهَبَ، إِلَى السُّوقِ.");
  assert.strictEqual(H.normalizeForSpeech("هَذَا ___؟"), "هَذَا؟");
});
t("stripHarakat is display-only and removes vowels", () => {
  assert.strictEqual(H.stripHarakat("كَتَبَ"), "كتب");
  assert.strictEqual(H.stripHarakat("عَلَّمَ"), "علم");
});

t("sentence splitting on Arabic and Latin terminators", () => {
  const s = H.splitSentences("عِنْدَ سَلْمَى قِطَّةٌ. لَوْنُهَا أَبْيَضُ! هَلْ تُحِبُّهَا؟ نَعَمْ؛ كَثِيرًا");
  assert.deepStrictEqual(s, ["عِنْدَ سَلْمَى قِطَّةٌ.", "لَوْنُهَا أَبْيَضُ!", "هَلْ تُحِبُّهَا؟", "نَعَمْ؛", "كَثِيرًا"]);
  assert.deepStrictEqual(H.splitSentences(""), []);
  assert.deepStrictEqual(H.splitSentences("..."), []);
});
t("long sentences are cut at a comma or space, never losing text", () => {
  const part = "ذَهَبَ الْوَلَدُ الصَّغِيرُ إِلَى الْمَدْرَسَةِ مَعَ أَخِيهِ";
  const long = [part, part, part, part].join("، ") + ".";
  const chunks = H.splitSentences(long, 80);
  assert(chunks.length > 1);
  chunks.forEach(c => assert(c.length <= 80, c.length));
  const squash = x => x.replace(/[\s،.]/g, "");
  assert.strictEqual(squash(chunks.join("")), squash(long));
  const noComma = H.splitSentences(Array(30).fill("كَلِمَةٌ").join(" "), 50);
  noComma.forEach(c => assert(c.length <= 50));
  assert.strictEqual(noComma.join(" ").split(" ").length, 30);
});

t("word offsets map boundary charIndex to words", () => {
  const text = "عِنْدَ سَلْمَى قِطَّةٌ.";
  const words = ["عِنْدَ", "سَلْمَى", "قِطَّةٌ"];
  const st = H.wordStarts(text, words);
  assert.deepStrictEqual(st, [0, text.indexOf("سَلْمَى"), text.indexOf("قِطَّةٌ")]);
  assert.strictEqual(H.wordIndexAt(st, 0), 0);
  assert.strictEqual(H.wordIndexAt(st, st[1] + 2), 1);
  assert.strictEqual(H.wordIndexAt(st, text.length), 2);
  assert.strictEqual(H.wordIndexAt([-1, -1], 3), -1);
  assert.deepStrictEqual(H.wordStarts("أ ب", ["ب", "ج"]), [2, -1]);
});
t("speed is clamped to 0.5–1.2", () => {
  assert.strictEqual(H.clampRate("2"), 1.2);
  assert.strictEqual(H.clampRate("0.1"), 0.5);
  assert.strictEqual(H.clampRate("abc"), 0.85);
  assert.strictEqual(H.clampRate("0.75"), 0.75);
});
t("platform detection for voice-install help", () => {
  assert.strictEqual(H.detectPlatform("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)"), "apple");
  assert.strictEqual(H.detectPlatform("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari"), "apple"); // Mac and iPadOS
  assert.strictEqual(H.detectPlatform("Mozilla/5.0 (Windows NT 10.0; Win64; x64) Edg/120"), "windows");
  assert.strictEqual(H.detectPlatform("Mozilla/5.0 (Linux; Android 14)"), "android");
});
t("no microphone or speech-input APIs in arabic.js", () => {
  const src = fs.readFileSync(path.join(__dirname, "../static/js/arabic.js"), "utf8");
  for (const bad of ["getUserMedia", "SpeechRecognition", "MediaRecorder", "AudioContext", "fetch(", "XMLHttpRequest"]) assert(!src.includes(bad), bad);
});

console.log(`arabic_tts: ${n} tests passed`);

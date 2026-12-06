/* Arabic Academy client code (Charter §13).

   Read-to-Me is OUTPUT AUDIO ONLY. It uses the browser's built-in speechSynthesis, free and
   offline where the device has a local Arabic voice. Nothing is ever recorded or listened to.

   - Always speaks the fully vowelled text from data-say / data-sentence attributes, even when the
     diacritics toggle hides harakat on screen.
   - Picks the best local Modern Standard Arabic voice; the parent/child can choose another one.
   - If the chosen voice is an online voice, the page says that the text being read is sent to
     the device maker's speech service.
   - Word highlighting happens only when the browser reports real word-boundary events;
     otherwise the current sentence is highlighted and the page says so.

   The pure helpers at the top have no DOM access and are tested under node
   (tests_js/arabic_tts.test.js). */
(function (root) {
  "use strict";

  /* ------------------------------------------------------------------ pure helpers */
  var HARAKAT_RE = /[ً-ْٰ]/g;            // tanween, short vowels, shadda, sukun, dagger alif
  var TATWEEL_RE = /ـ/g;
  var INVISIBLE_RE = /[​-‏‪-‮⁦-⁩؜﻿]/g;
  var QUOTES_RE = /[«»"“”„]/g;  // « » " “ ” „
  var SYMBOL_RE = /[←-⇿⌀-⏿①-➿⬀-⯿️]|[\uD83C-\uDBFF][\uDC00-\uDFFF]/g;
  var BLANK_RE = /_{2,}|…|\.{3,}/g;                // a fill-in blank becomes a short pause
  var LETTER_RE = /[ء-ي0-9A-Za-z]/;

  function stripHarakat(text) { return String(text == null ? "" : text).replace(HARAKAT_RE, ""); }

  /* Text for the speech engine. Display text is never changed. Keeps every haraka, including
     shadda and sukun; removes tatweel, invisible marks, quotes and emoji; tidies Arabic
     punctuation spacing so the engine pauses naturally. */
  function normalizeForSpeech(text) {
    if (text == null) return "";
    var s = String(text);
    s = s.replace(INVISIBLE_RE, "").replace(TATWEEL_RE, "").replace(SYMBOL_RE, " ").replace(QUOTES_RE, " ");
    s = s.replace(BLANK_RE, " ، ");
    s = s.replace(/,/g, "،").replace(/;/g, "؛").replace(/\?/g, "؟");
    s = s.replace(/\s+/g, " ");
    s = s.replace(/ ([،؛؟!.:])/g, "$1");                 // no space before punctuation
    s = s.replace(/[،؛]+(?=[،؛؟!.:])/g, "");     // drop a pause right before other punctuation
    s = s.replace(/([،؛؟!:])(?=[^\s،؛؟!.:])/g, "$1 ");  // one space after
    s = s.replace(/\.(?=[^\s\d.])/g, ". ");
    s = s.replace(/^[\s،؛.:]+/, "").replace(/[\s،؛]+$/, "");
    return s.trim();
  }

  function cutLong(piece, maxLen, out) {
    while (piece.length > maxLen) {
      var cut = piece.lastIndexOf("،", maxLen);
      var keep = 1;
      if (cut < maxLen * 0.3) { cut = piece.lastIndexOf(" ", maxLen); keep = 0; }
      if (cut <= 0) { cut = maxLen; keep = 0; }
      out.push(piece.slice(0, cut + keep).trim());
      piece = piece.slice(cut + keep).trim();
    }
    if (piece) out.push(piece);
  }

  /* Split text into short chunks for the speech engine (one utterance each). Long utterances
     are cut off on iOS Safari and on some Chrome voices, so sentences longer than maxLen are
     split again at an Arabic comma, or else at a space. */
  function splitSentences(text, maxLen) {
    maxLen = maxLen || 160;
    var s = normalizeForSpeech(text);
    var out = [];
    if (!s) return out;
    var parts = s.match(/[^.!؟؛\n]+[.!؟؛]*|[.!؟؛]+/g) || [s];
    parts.forEach(function (p) { p = p.trim(); if (p) cutLong(p, maxLen, out); });
    return out.filter(function (c) { return LETTER_RE.test(c); });
  }

  function langOf(v) { return String((v && v.lang) || "").replace(/_/g, "-").toLowerCase(); }
  function isArabicVoice(v) { return /^ar(-|$)/.test(langOf(v)); }
  function isNetworkVoice(v) { return !!v && v.localService === false; }
  function voiceKey(v) { return v ? (v.voiceURI || v.name || "") : ""; }
  var GOOD_NAMES = /(majed|maged|naayf|hoda|hamed|zariyah)/i;
  var QUALITY = /(premium|enhanced|natural|neural)/i;

  /* Higher is better: Modern Standard / Saudi first, then Jordanian, then other Arabic;
     a voice on the device beats an online one; known good voices get a small bonus. */
  function scoreVoice(v) {
    if (!isArabicVoice(v)) return -1;
    var lang = langOf(v), sc = 0;
    if (lang === "ar-001" || lang === "ar-sa") sc += 40;
    else if (lang === "ar-jo") sc += 36;
    else if (lang === "ar") sc += 25;
    else sc += 20;
    if (v.localService === true) sc += 30;
    else if (v.localService !== false) sc += 15;  // unknown
    if (GOOD_NAMES.test(v.name || "")) sc += 15;
    if (QUALITY.test(v.name || "")) sc += 5;
    if (v["default"]) sc += 1;
    return sc;
  }

  function rankVoices(voices) {
    return Array.prototype.slice.call(voices || [])
      .map(function (v, i) { return { v: v, s: scoreVoice(v), i: i }; })
      .filter(function (x) { return x.s >= 0; })
      .sort(function (a, b) { return (b.s - a.s) || (a.i - b.i); })
      .map(function (x) { return x.v; });
  }

  /* The saved voice if it is still installed, else the best ranked Arabic voice, else null. */
  function pickVoice(voices, savedKey) {
    var ranked = rankVoices(voices);
    if (savedKey) {
      for (var i = 0; i < ranked.length; i++) {
        if (voiceKey(ranked[i]) === savedKey || ranked[i].name === savedKey) return ranked[i];
      }
    }
    return ranked[0] || null;
  }

  function describeVoice(v) {
    return (v.name || "Voice") + " (" + (v.lang || "ar") + ") · " + (isNetworkVoice(v) ? "online" : "on this device");
  }

  function clampRate(x, fallback) {
    var r = parseFloat(x);
    if (isNaN(r)) r = fallback == null ? 0.85 : fallback;
    return Math.round(Math.min(1.2, Math.max(0.5, r)) * 100) / 100;
  }

  /* Which "add a voice" instructions to show. iPadOS reports a Mac user agent. */
  function detectPlatform(ua) {
    ua = String(ua || "");
    if (/iPhone|iPad|iPod|Macintosh|Mac OS X/i.test(ua)) return "apple";
    if (/Windows/i.test(ua)) return "windows";
    if (/Android/i.test(ua)) return "android";
    if (/CrOS/i.test(ua)) return "chromeos";
    return "other";
  }

  /* Start offset of each word inside the spoken text (-1 if not found), searching in order. */
  function wordStarts(text, words) {
    var pos = 0;
    return words.map(function (w) {
      var at = w ? text.indexOf(w, pos) : -1;
      if (at >= 0) pos = at + w.length;
      return at;
    });
  }

  function wordIndexAt(starts, charIndex) {
    for (var k = starts.length - 1; k >= 0; k--) { if (starts[k] >= 0 && starts[k] <= charIndex) return k; }
    return -1;
  }

  var H = {
    stripHarakat: stripHarakat, normalizeForSpeech: normalizeForSpeech, splitSentences: splitSentences,
    isArabicVoice: isArabicVoice, isNetworkVoice: isNetworkVoice, voiceKey: voiceKey, scoreVoice: scoreVoice,
    rankVoices: rankVoices, pickVoice: pickVoice, describeVoice: describeVoice, clampRate: clampRate,
    detectPlatform: detectPlatform, wordStarts: wordStarts, wordIndexAt: wordIndexAt
  };

  if (typeof module === "object" && module && module.exports) { module.exports = H; return; }
  if (root) root.ILPArabicTTS = H;
  if (typeof document === "undefined") return;

  /* ------------------------------------------------------------------ browser */
  var synth = ("speechSynthesis" in window) ? window.speechSynthesis : null;
  var Utter = window.SpeechSynthesisUtterance || null;
  var KEY_VOICE = "ilp.ar.voice", KEY_RATE = "ilp.ar.rate";
  function load(k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }
  function save(k, v) { try { if (v == null || v === "") window.localStorage.removeItem(k); else window.localStorage.setItem(k, v); } catch (e) { /* private mode */ } }
  function $(sel) { return document.querySelector(sel); }
  function $all(sel, el) { return Array.prototype.slice.call((el || document).querySelectorAll(sel)); }

  var MSG = {
    unsupported: "Read-to-Me isn't available in this browser. Everything else on this page still works. Safari, Edge and Chrome support it.",
    noVoice: "This device has no Arabic voice yet, so Read-to-Me can't speak. The steps below add a free one. Everything else on this page still works.",
    tapAgain: "Tap a Read-to-Me button again to start the voice (the browser needs a tap first).",
    failed: "The voice stopped unexpectedly. Tap to try again, or choose another voice.",
    words: "Highlighting: word by word (this voice reports word timing).",
    sentence: "Highlighting: whole sentence (this voice doesn't report word timing, so words aren't highlighted)."
  };

  var els = {
    status: $("[data-tts-status]"), rate: $("[data-tts-rate]"), rateOut: $("[data-tts-rate-out]"),
    voice: $("[data-tts-voice]"), net: $("[data-tts-netnote]"), help: $("[data-tts-help]"), mode: $("[data-tts-mode]"),
    play: $("[data-tts-play]"), pause: $("[data-tts-pause]"), replay: $("[data-tts-replay]"), stop: $("[data-tts-stop]")
  };
  function status(msg) { if (els.status) { els.status.hidden = !msg; els.status.textContent = msg || ""; } }

  /* Recorded audio pack (scripts/build_arabic_audio.py): played first because device voices ignore harakat.
     A missing clip returns 404 and that piece falls back to the device voice. */
  var ttsBox = $("[data-tts]");
  var SAY_URL = ttsBox ? ttsBox.getAttribute("data-say-url") : null;
  var PACK = !!(ttsBox && ttsBox.getAttribute("data-audio-pack") === "1" && SAY_URL && typeof Audio !== "undefined");
  var player = PACK ? new Audio() : null;
  var missingClip = {};

  /* ---- voices */
  var voices = [], current = null, voicesLoaded = false;
  var boundarySeen = {};  // voiceKey -> true once real word boundaries arrive

  function renderPicker() {
    var sel = els.voice;
    if (!sel) return;
    var saved = load(KEY_VOICE) || "";
    while (sel.options.length > 1) sel.remove(1);
    voices.forEach(function (v) {
      var o = document.createElement("option");
      o.value = voiceKey(v); o.textContent = describeVoice(v);
      if (saved && o.value === saved) o.selected = true;
      sel.appendChild(o);
    });
    if (!saved || !voices.some(function (v) { return voiceKey(v) === saved; })) sel.selectedIndex = 0;
    sel.disabled = !voices.length;
  }

  function renderNotes() {
    if (els.net) els.net.hidden = !isNetworkVoice(current);
    var noVoice = !synth || !Utter || (voicesLoaded && !voices.length);
    if (els.help) {
      els.help.hidden = !noVoice;
      var plat = detectPlatform(navigator.userAgent);
      var blocks = $all("[data-platform]", els.help);
      var any = blocks.some(function (b) { return b.getAttribute("data-platform") === plat; });
      blocks.forEach(function (b) { b.hidden = any && b.getAttribute("data-platform") !== plat && b.getAttribute("data-platform") !== "all"; });
    }
    if (!synth || !Utter) status(MSG.unsupported);
    else if (voicesLoaded && !voices.length) status(MSG.noVoice);
    else if (els.status && (els.status.textContent === MSG.noVoice || els.status.textContent === MSG.unsupported)) status("");
  }

  function refreshVoices() {
    if (!synth) { renderNotes(); return; }
    var all = [];
    try { all = synth.getVoices() || []; } catch (e) { all = []; }
    if (all.length) voicesLoaded = true;
    voices = rankVoices(all);
    current = pickVoice(voices, load(KEY_VOICE));
    renderPicker(); renderNotes();
  }

  if (synth) {
    refreshVoices();
    if (synth.addEventListener) synth.addEventListener("voiceschanged", refreshVoices);
    else synth.onvoiceschanged = refreshVoices;
    // Some browsers never fire voiceschanged when there are no voices at all.
    window.setTimeout(function () { voicesLoaded = true; refreshVoices(); }, 2500);
  } else {
    renderNotes();
  }

  if (els.voice) els.voice.addEventListener("change", function () {
    save(KEY_VOICE, els.voice.value);
    if (reader && reader.state === "playing") pauseReader(); else halt();
    current = pickVoice(voices, els.voice.value);
    renderNotes();
    if (els.mode) els.mode.hidden = true;
  });

  /* ---- speed */
  function rate() { return clampRate(els.rate ? els.rate.value : null, 0.85); }
  function showRate() {
    if (!els.rate) return;
    var txt = rate().toFixed(2).replace(/0$/, "") + "×";
    if (els.rateOut) els.rateOut.textContent = txt;
    els.rate.setAttribute("aria-valuetext", txt);
  }
  if (els.rate) {
    var savedRate = load(KEY_RATE);
    if (savedRate) els.rate.value = String(clampRate(savedRate, parseFloat(els.rate.value)));
    showRate();
    els.rate.addEventListener("input", function () { showRate(); save(KEY_RATE, String(rate())); if (player) player.playbackRate = rate(); });
  }

  /* ---- speaking: one utterance per chunk, queued one after another */
  var gen = 0, watch = null, liveUtterance = null;
  function clearMarks() {
    $all(".w.speaking").forEach(function (w) { w.classList.remove("speaking"); });
    $all(".ar-sent.reading").forEach(function (s) { s.classList.remove("reading"); });
    $all(".is-speaking").forEach(function (s) { s.classList.remove("is-speaking"); });
  }
  function halt() {
    gen++;
    if (watch) { window.clearInterval(watch); watch = null; }
    liveUtterance = null;
    if (synth) { try { synth.cancel(); } catch (e) { /* ignore */ } }
    if (player) { player.onended = null; player.onerror = null; try { player.pause(); } catch (e) { /* ignore */ } }
    clearMarks();
  }
  function canSpeak() {
    if (PACK) return true;
    if (!synth || !Utter) { status(MSG.unsupported); renderNotes(); return false; }
    if (voicesLoaded && !voices.length) { status(MSG.noVoice); renderNotes(); return false; }
    return true;
  }

  /* hooks: onChunk(i), onBoundary(i, event), onDone(finished). Must be called from a tap
     handler the first time (iOS Safari only starts speech from a user gesture). */
  function speakQueue(chunks, hooks) {
    hooks = hooks || {};
    halt();
    if (!chunks.length || !canSpeak()) return false;
    var my = gen, i = 0;
    function done(finished) {
      if (my !== gen) return;
      if (watch) { window.clearInterval(watch); watch = null; }
      liveUtterance = null;
      if (hooks.onDone) hooks.onDone(finished);
    }
    function next() {
      if (my !== gen) return;
      if (i >= chunks.length) { done(true); return; }
      var idx = i++, ended = false, quiet = 0;
      function finish() { if (ended) return; ended = true; if (my === gen) next(); }
      if (player && !missingClip[chunks[idx]]) {
        var fellBack = false;
        var fallBack = function () {
          if (my !== gen || ended || fellBack) return;
          fellBack = true; missingClip[chunks[idx]] = true; speakWithVoice();
        };
        player.onended = function () { if (my === gen) finish(); };
        player.onerror = fallBack;
        player.src = SAY_URL + "?t=" + encodeURIComponent(chunks[idx]);
        player.playbackRate = rate();
        try { player.preservesPitch = true; player.webkitPreservesPitch = true; } catch (e) { /* older Safari */ }
        if (hooks.onChunk) hooks.onChunk(idx);
        var started = player.play();
        if (started && started.catch) started.catch(function (err) {
          if (my !== gen || ended) return;
          if (err && err.name === "NotAllowedError") { status(MSG.tapAgain); done(false); } else fallBack();
        });
        return;
      }
      if (hooks.onChunk) hooks.onChunk(idx);
      speakWithVoice();
      function speakWithVoice() {
      if (!synth || !Utter || (voicesLoaded && !voices.length)) { status(MSG.noVoice); renderNotes(); done(false); return; }
      var u = new Utter(chunks[idx]);
      if (current) { u.voice = current; u.lang = current.lang; } else { u.lang = "ar-SA"; }
      u.rate = rate(); u.pitch = 1; u.volume = 1;
      u.onend = finish;
      u.onerror = function (e) {
        if (ended) return; ended = true;
        if (my !== gen) return;
        var code = e && e.error;
        if (code === "interrupted" || code === "canceled") return;
        status(code === "not-allowed" ? MSG.tapAgain : MSG.failed);
        done(false);
      };
      u.onboundary = function (e) {
        if (my !== gen || (e.name && e.name !== "word")) return;
        boundarySeen[voiceKey(current)] = true;
        if (hooks.onBoundary) hooks.onBoundary(idx, e);
      };
      liveUtterance = u;  // keep a reference: Chrome can drop events of collected utterances
      try { if (synth.paused) synth.resume(); synth.speak(u); } catch (err) { status(MSG.failed); done(false); return; }
      // Watchdog: a few engines never fire onend; if the engine has gone quiet, move on.
      if (watch) window.clearInterval(watch);
      watch = window.setInterval(function () {
        if (my !== gen || ended) { return; }
        quiet = (!synth.speaking && !synth.pending) ? quiet + 1 : 0;
        if (quiet >= 5) finish();
      }, 400);
      }
    }
    next();
    return true;
  }

  function sayText(text, el) {
    var chunks = splitSentences(text);
    return speakQueue(chunks, {
      onChunk: function () { if (el) el.classList.add("is-speaking"); },
      onDone: function () { if (el) el.classList.remove("is-speaking"); }
    });
  }

  /* ---- passage reader (text pages): sentence highlight always, word highlight on real boundaries */
  var reader = null;
  var sentEls = $all(".ar-sent[data-sentence]");
  if (sentEls.length) {
    var segs = [];  // {sent, text, words, starts}
    sentEls.forEach(function (sEl, si) {
      var words = $all(".w[data-say]", sEl);
      var norm = words.map(function (w) { return normalizeForSpeech(w.getAttribute("data-say")); });
      var wp = 0;
      splitSentences(sEl.getAttribute("data-sentence")).forEach(function (chunk) {
        var mine = [], mineNorm = [], pos = 0;
        while (wp < words.length) {
          var at = chunk.indexOf(norm[wp], pos);
          if (at < 0) break;
          mine.push(words[wp]); mineNorm.push(norm[wp]); pos = at + norm[wp].length; wp++;
        }
        segs.push({ sent: si, el: sEl, text: chunk, words: mine, starts: wordStarts(chunk, mineNorm) });
      });
    });
    reader = { segs: segs, seg: 0, state: "idle" };
  }

  function setLabel(btn, which) {
    if (!btn) return;
    var span = btn.querySelector("[data-label]") || btn;
    var txt = btn.getAttribute("data-label-" + which);
    if (txt) span.textContent = txt;
  }
  function syncButtons() {
    if (!reader) return;
    if (els.pause) els.pause.disabled = reader.state !== "playing";
    if (els.replay) els.replay.disabled = reader.state === "idle" && reader.seg === 0 && !reader.started;
    setLabel(els.play, reader.state === "paused" ? "continue" : "play");
    if (els.play) els.play.setAttribute("aria-pressed", reader.state === "playing" ? "true" : "false");
  }
  function firstSegOf(sentIndex) {
    for (var k = 0; k < reader.segs.length; k++) if (reader.segs[k].sent === sentIndex) return k;
    return 0;
  }
  function showMode() {
    if (!els.mode) return;
    els.mode.hidden = false;
    els.mode.textContent = boundarySeen[voiceKey(current)] ? MSG.words : MSG.sentence;
  }
  /* Read segments from `from`; if `onlySentence` is set, stop after that sentence. */
  function readFrom(from, onlySentence) {
    var list = reader.segs.slice(from).filter(function (s) { return onlySentence == null || s.sent === onlySentence; });
    reader.started = true;
    var ok = speakQueue(list.map(function (s) { return s.text; }), {
      onChunk: function (i) {
        var s = list[i];
        reader.seg = from + i;
        $all(".w.speaking").forEach(function (w) { w.classList.remove("speaking"); });
        $all(".ar-sent.reading").forEach(function (x) { if (x !== s.el) x.classList.remove("reading"); });
        s.el.classList.add("reading");
        if (i > 0) showMode();
      },
      onBoundary: function (i, e) {
        var s = list[i], k = wordIndexAt(s.starts, e.charIndex || 0);
        $all(".w.speaking").forEach(function (w) { w.classList.remove("speaking"); });
        if (k >= 0 && s.words[k]) s.words[k].classList.add("speaking");
      },
      onDone: function (finished) {
        showMode();
        clearMarks();
        if (finished && onlySentence == null) { reader.state = "idle"; }  // Replay then repeats the last sentence
        else if (finished) {  // replayed one sentence: Continue goes on with the next one
          var nxt = firstSegOf(onlySentence + 1);
          if (onlySentence + 1 >= sentEls.length) { reader.state = "idle"; reader.seg = firstSegOf(onlySentence); }
          else { reader.state = "paused"; reader.seg = nxt; }
        }
        else { reader.state = "paused"; }
        syncButtons();
      }
    });
    reader.state = ok ? "playing" : "idle";
    syncButtons();
  }
  function pauseReader() {
    if (!reader || reader.state !== "playing") return;
    var seg = reader.seg;
    halt();
    reader.state = "paused"; reader.seg = firstSegOf(reader.segs[seg].sent);  // continue from the start of that sentence
    reader.segs[seg].el.classList.add("reading");
    syncButtons();
  }
  if (reader) {
    if (els.play) els.play.addEventListener("click", function () {
      readFrom(reader.state === "paused" ? reader.seg : 0, null);
    });
    if (els.pause) els.pause.addEventListener("click", pauseReader);
    if (els.replay) els.replay.addEventListener("click", function () {
      var sent = reader.segs[reader.seg] ? reader.segs[reader.seg].sent : 0;
      var wasPlaying = reader.state === "playing";
      if (wasPlaying) readFrom(firstSegOf(sent), null);   // replay this sentence and carry on
      else readFrom(firstSegOf(sent), sent);              // replay just this sentence
    });
    syncButtons();
  }
  if (els.stop) els.stop.addEventListener("click", function () {
    halt();
    if (reader) { reader.state = "idle"; reader.seg = 0; syncButtons(); }
  });

  /* ---- tap any word / button with data-say to hear it (fully vowelled) */
  var gloss = $("[data-gloss]");
  document.addEventListener("click", function (e) {
    var t = e.target && e.target.closest ? e.target : e.target && e.target.parentElement;
    if (!t || !t.closest) return;
    var seq = t.closest("[data-say-seq]");
    if (seq) {
      var group = seq.closest("[data-seq-group]") || document;
      var items = $all("[data-say]", group);
      speakQueue(items.map(function (b) { return normalizeForSpeech(b.getAttribute("data-say")); }), {
        onChunk: function (i) { items.forEach(function (b) { b.classList.remove("is-speaking"); }); items[i].classList.add("is-speaking"); },
        onDone: function () { items.forEach(function (b) { b.classList.remove("is-speaking"); }); }
      });
      return;
    }
    var b = t.closest("[data-say]");
    if (!b) return;
    if (reader && reader.state === "playing") pauseReader();
    var sentEl = b.closest(".ar-sent");
    if (reader && sentEl) {
      reader.seg = firstSegOf(sentEls.indexOf(sentEl)); reader.started = true;
      if (reader.state === "idle") reader.state = "paused";
      syncButtons();
    }
    sayText(b.getAttribute("data-say"), b);
    if (gloss && b.hasAttribute("data-def")) {
      gloss.hidden = false;
      gloss.querySelector(".gloss-def").textContent = b.getAttribute("data-say") + ": " + b.getAttribute("data-def");
      gloss.querySelector(".gloss-ex").textContent = b.getAttribute("data-ex") || "";
    } else if (gloss && sentEl) { gloss.hidden = true; }
  });

  /* Escape stops speech (keyboard users); speech never outlives the page. */
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" || !synth || !(synth.speaking || synth.pending)) return;
    if (reader && reader.state === "playing") pauseReader(); else halt();
  });
  function openFromHash() {
    var d = window.location.hash === "#voice-check" ? $("#voice-check") : null;
    if (d && !d.open) { d.open = true; d.scrollIntoView(); }
  }
  openFromHash();
  window.addEventListener("hashchange", openFromHash);
  window.addEventListener("pagehide", function () { if (synth) { try { synth.cancel(); } catch (e) { /* ignore */ } } });

  /* ---- harakat toggle (display only; spoken text always keeps harakat) */
  var toggle = $("[data-toggle-harakat]");
  function applyHarakat(show) {
    $all(".ar-text .w, .big-word, .vocab .w").forEach(function (w) {
      Array.prototype.forEach.call(w.childNodes, function (n) {   // text nodes only; icons stay as they are
        if (n.nodeType !== 3) return;
        if (n.ilpFull == null) n.ilpFull = n.nodeValue;
        n.nodeValue = show ? n.ilpFull : stripHarakat(n.ilpFull);
      });
    });
    if (toggle) toggle.setAttribute("aria-pressed", show ? "true" : "false");
  }
  var shown = !document.body.classList.contains("no-harakat");
  if (!shown) applyHarakat(false);
  if (toggle) toggle.addEventListener("click", function () { shown = !shown; applyHarakat(shown); });

  /* ---- word-order tiles */
  $all("[data-order]").forEach(function (box) {
    var tiles = box.querySelector("[data-tiles]"), line = box.querySelector("[data-line]"), seqIn = box.querySelector("[data-sequence]");
    function sync() { seqIn.value = $all(".tile", line).map(function (t) { return t.getAttribute("data-word"); }).join("|"); }
    box.addEventListener("click", function (e) {
      var t = e.target.closest(".tile"); if (!t || t.disabled) return;
      (t.parentNode === tiles ? line : tiles).appendChild(t); sync();
      sayText(t.getAttribute("data-word"), t);
    });
    var reset = box.querySelector("[data-reset]");
    if (reset) reset.addEventListener("click", function () { Array.prototype.slice.call(line.children).forEach(function (t) { tiles.appendChild(t); }); sync(); });
  });
})(typeof window !== "undefined" ? window : this);

/* Arabic Academy client code.
   Read-to-Me uses the browser's built-in speech synthesis (speechSynthesis), which runs on
   the device: no audio is downloaded and nothing is recorded. If the device has no Arabic voice,
   the feature says so honestly. Word highlighting only happens when the browser reports real
   word-boundary events; otherwise no highlighting is faked. */
(function () {
  "use strict";
  var HARAKAT = /[ً-ْٰ]/g;
  var synth = window.speechSynthesis;
  var voice = null;
  function pickVoice() {
    if (!synth) return null;
    var vs = synth.getVoices().filter(function (v) { return /^ar(-|_|$)/i.test(v.lang); });
    voice = vs.find(function (v) { return /SA|JO/i.test(v.lang); }) || vs[0] || null;
    return voice;
  }
  if (synth) { pickVoice(); if (typeof synth.onvoiceschanged !== "undefined") synth.onvoiceschanged = pickVoice; }
  var statusEl = document.querySelector("[data-tts-status]");
  function status(msg) { if (statusEl) { statusEl.hidden = !msg; statusEl.textContent = msg || ""; } }
  function rate() { var r = document.querySelector("[data-tts-rate]"); return r ? parseFloat(r.value) : 0.85; }
  function speak(text, onBoundary, onEnd) {
    if (!synth) { status("Read-to-Me is not supported by this browser."); return false; }
    if (!voice && !pickVoice()) { status("No Arabic voice is installed on this device, so Read-to-Me can't play. You can add an Arabic voice in your device's speech settings."); return false; }
    var u = new SpeechSynthesisUtterance(text);
    u.voice = voice; u.lang = voice.lang; u.rate = rate();
    if (onBoundary) u.onboundary = onBoundary;
    if (onEnd) u.onend = onEnd;
    synth.speak(u);
    status("");
    return true;
  }
  // Tap-to-hear words and glossary
  var gloss = document.querySelector("[data-gloss]");
  document.querySelectorAll("[data-say]").forEach(function (b) {
    b.addEventListener("click", function () {
      if (synth) synth.cancel();
      speak(b.getAttribute("data-say"));
      if (gloss && b.hasAttribute("data-def")) {
        gloss.hidden = false;
        gloss.querySelector(".gloss-def").textContent = b.getAttribute("data-say") + ": " + b.getAttribute("data-def");
        gloss.querySelector(".gloss-ex").textContent = b.getAttribute("data-ex") || "";
      } else if (gloss) { gloss.hidden = true; }
    });
  });
  // Read the whole text, sentence by sentence; highlight words only on real boundary events
  var play = document.querySelector("[data-tts-play]");
  var stop = document.querySelector("[data-tts-stop]");
  var sentences = Array.prototype.slice.call(document.querySelectorAll(".ar-sent"));
  function clearMarks() { document.querySelectorAll(".w.speaking").forEach(function (w) { w.classList.remove("speaking"); }); }
  function clearSentence() { document.querySelectorAll(".ar-sent.reading").forEach(function (x) { x.classList.remove("reading"); }); }
  if (play) play.addEventListener("click", function () {
    if (synth) synth.cancel();
    var i = 0;
    function next() {
      clearMarks(); clearSentence();
      if (i >= sentences.length) return;
      var s = sentences[i++];
      s.classList.add("reading");  // accurate: each sentence is spoken as its own utterance
      var words = Array.prototype.slice.call(s.querySelectorAll(".w"));
      var text = s.getAttribute("data-sentence");
      var starts = []; var pos = 0;
      words.forEach(function (w) { var t = w.getAttribute("data-say"); var at = text.indexOf(t, pos); starts.push(at); if (at >= 0) pos = at + t.length; });
      var ok = speak(text, function (e) {
        if (e.name && e.name !== "word") return;
        clearMarks();
        for (var k = starts.length - 1; k >= 0; k--) { if (starts[k] >= 0 && starts[k] <= e.charIndex) { words[k].classList.add("speaking"); break; } }
      }, next);
      if (!ok) i = sentences.length;
    }
    next();
  });
  if (stop) stop.addEventListener("click", function () { if (synth) synth.cancel(); clearMarks(); clearSentence(); });
  // Harakat toggle (display only; the vowelled text is always kept)
  var toggle = document.querySelector("[data-toggle-harakat]");
  function applyHarakat(show) {
    document.querySelectorAll(".ar-text .w, .big-word, .vocab .w").forEach(function (w) {
      if (!w.hasAttribute("data-full")) w.setAttribute("data-full", w.textContent);
      w.textContent = show ? w.getAttribute("data-full") : w.getAttribute("data-full").replace(HARAKAT, "");
    });
    if (toggle) toggle.setAttribute("aria-pressed", show ? "true" : "false");
  }
  var shown = !document.body.classList.contains("no-harakat");
  if (!shown) applyHarakat(false);
  if (toggle) toggle.addEventListener("click", function () { shown = !shown; applyHarakat(shown); });
  // Word-order tiles
  document.querySelectorAll("[data-order]").forEach(function (box) {
    var tiles = box.querySelector("[data-tiles]"), line = box.querySelector("[data-line]"), seq = box.querySelector("[data-sequence]");
    function sync() { seq.value = Array.prototype.map.call(line.querySelectorAll(".tile"), function (t) { return t.getAttribute("data-word"); }).join("|"); }
    box.addEventListener("click", function (e) {
      var t = e.target.closest(".tile"); if (!t || t.disabled) return;
      (t.parentNode === tiles ? line : tiles).appendChild(t); sync();
      speak(t.getAttribute("data-word"));
    });
    var reset = box.querySelector("[data-reset]");
    if (reset) reset.addEventListener("click", function () { Array.prototype.slice.call(line.children).forEach(function (t) { tiles.appendChild(t); }); sync(); });
  });
})();

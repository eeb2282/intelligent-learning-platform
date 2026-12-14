/*
 * ILP chess board: original flat SVG pieces, animated moves, drag-and-drop with
 * pointer events (mouse, pen, touch) plus click/tap-to-move and keyboard, legal
 * move dots, capture rings, last-move / check highlights, promotion picker, coach
 * arrows and marks, and optional synthesized sounds (Web Audio, no files).
 *
 * CSP-safe: no inline styles in markup. Piece positions are set through the CSSOM
 * (element.style.transform), highlights are CSS classes, arrows are SVG attributes.
 * Rules always come from ILPChess (chess-engine.js); this file never decides
 * legality on its own.
 */
(function () {
  "use strict";
  var C = window.ILPChess;
  if (!C) return;
  var FILES = "abcdefgh", SVGNS = "http://www.w3.org/2000/svg";
  var mq = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
  function reduced() { return !!(mq && mq.matches); }
  var ANIM_MS = 180;

  // ------------------------------------------------------------ piece art
  // Original simple shapes, viewBox 0 0 45 45. Classes: b = body, d = detail line,
  // df = detail fill (colours come from CSS, so one set serves both sides).
  var BASE = '<path class="b" d="M10.5 38.5h24v-2.4c0-1.4-1.1-2.6-2.5-2.6H13c-1.4 0-2.5 1.2-2.5 2.6z"/>';
  var ART = {
    p: '<path class="b" d="M15.5 33.5c0-6 2.8-9.8 4.8-12h4.4c2 2.2 4.8 6 4.8 12z"/>' +
       '<path class="b" d="M17.6 21.6h9.8c.8 0 1.3-.6 1-1.3-.4-1-1.4-1.8-2.6-1.8h-6.6c-1.2 0-2.2.8-2.6 1.8-.3.7.2 1.3 1 1.3z"/>' +
       '<circle class="b" cx="22.5" cy="13" r="5.4"/>' + BASE,
    r: '<path class="b" d="M14 33.5l1.5-16h14l1.5 16z"/>' +
       '<path class="b" d="M12 17.5v-8h4.5v3h3.8v-3h4.4v3h3.8v-3H33v8z"/>' +
       '<path class="d" d="M15.3 21h14.4M14.7 30h15.6"/>' + BASE,
    b: '<circle class="b" cx="22.5" cy="7.6" r="2.6"/>' +
       '<path class="b" d="M15.5 33.5h14V30h-14z"/>' +
       '<path class="b" d="M22.5 9.2c-5.5 4.5-8 10-7 15.3.7 3.5 3 5.5 7 5.5s6.3-2 7-5.5c1-5.3-1.5-10.8-7-15.3z"/>' +
       '<path class="d" d="M25.6 15.2l-5 6"/>' + BASE,
    n: '<path class="b" d="M15 33.5c0-5.5 3.5-8 5-11-2.5 1-5 2.5-7 4-2 1.3-4-.1-3.5-2.1.5-2.5 3-6 5-8.4 1.3-1.8 2-4 2.5-6l2 2 1.5-3.5 2 2.5c5.5.5 9.5 5 10 12 .3 4-.5 7.5-1.5 10.5z"/>' +
       '<path class="d" d="M24.2 12.7c4.2 2.4 6.3 7.3 6.3 13.3"/>' +
       '<circle class="df" cx="17.4" cy="16.2" r="1.25"/><circle class="df" cx="11.6" cy="24.2" r=".8"/>' + BASE,
    q: '<path class="b" d="M12 33.5L9 15.5l7 8.5.5-12.5 4.5 11.5 1.5-13.5 1.5 13.5 4.5-11.5.5 12.5 7-8.5-3 18z"/>' +
       '<circle class="b" cx="9" cy="13.6" r="2.3"/><circle class="b" cx="16.5" cy="9.6" r="2.3"/><circle class="b" cx="22.5" cy="7.6" r="2.3"/>' +
       '<circle class="b" cx="28.5" cy="9.6" r="2.3"/><circle class="b" cx="36" cy="13.6" r="2.3"/>' +
       '<path class="d" d="M12.9 29.5h19.2"/>' + BASE,
    k: '<path class="b" d="M21.3 5.8h2.4v3h3v2.4h-3v4.7h-2.4v-4.7h-3V8.8h3z"/>' +
       '<path class="b" d="M12.5 33.5c-3.5-4.5-4-10.5.5-12.5 3.5-1.5 7 .5 9.5 4 2.5-3.5 6-5.5 9.5-4 4.5 2 4 8 .5 12.5z"/>' +
       '<path class="b" d="M22.5 25c-2-3.5-2.5-7 0-9 2.5 2 2 5.5 0 9z"/>' +
       '<path class="d" d="M13 29.5h19"/>' + BASE
  };
  function pieceSvg(p) {
    var white = p === p.toUpperCase();
    return '<svg class="pc ' + (white ? "pc-w" : "pc-b") + '" viewBox="0 0 45 45" aria-hidden="true" focusable="false">' + ART[p.toLowerCase()] + "</svg>";
  }

  // ---------------------------------------------------------------- sound
  // Quiet synthesized clicks. Default on; the choice is remembered (localStorage may
  // be unavailable, e.g. private mode: then it simply isn't remembered).
  var Sound = {
    on: true, ctx: null, KEY: "ilp.chess.sound",
    load: function () { try { this.on = window.localStorage.getItem(this.KEY) !== "off"; } catch (e) { this.on = true; } return this.on; },
    set: function (on) { this.on = !!on; try { window.localStorage.setItem(this.KEY, on ? "on" : "off"); } catch (e) { /* not remembered */ } },
    ensure: function () {
      if (!this.ctx) {
        var AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return null;
        try { this.ctx = new AC(); } catch (e) { return null; }
      }
      if (this.ctx.state === "suspended" && this.ctx.resume) { try { this.ctx.resume(); } catch (e) { /* ignore */ } }
      return this.ctx;
    },
    tone: function (c, t, f1, f2, dur, type, vol) {
      var o = c.createOscillator(), g = c.createGain();
      o.type = type; o.frequency.setValueAtTime(f1, t);
      if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + dur);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(vol, t + 0.006);
      g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      o.connect(g); g.connect(c.destination);
      o.start(t); o.stop(t + dur + 0.02);
    },
    play: function (kind) {
      if (!this.on) return;
      var c = this.ensure();
      if (!c) return;
      try {
        var t = c.currentTime + 0.01;
        if (kind === "move") this.tone(c, t, 420, 210, 0.07, "triangle", 0.07);
        else if (kind === "capture") { this.tone(c, t, 320, 140, 0.11, "triangle", 0.09); this.tone(c, t + 0.035, 900, 500, 0.05, "sine", 0.03); }
        else if (kind === "check") { this.tone(c, t, 660, 0, 0.09, "sine", 0.05); this.tone(c, t + 0.1, 880, 0, 0.12, "sine", 0.05); }
        else if (kind === "end") { [523, 659, 784].forEach(function (f, i) { Sound.tone(c, t + i * 0.12, f, 0, 0.16, "sine", 0.05); }); }
        else if (kind === "soft") this.tone(c, t, 300, 0, 0.06, "sine", 0.03);
        else if (kind === "great") { [659, 988].forEach(function (f, i) { Sound.tone(c, t + i * 0.09, f, 0, 0.14, "sine", 0.05); }); }
        else if (kind === "win") { [523, 659, 784, 1047, 784, 1047].forEach(function (f, i) { Sound.tone(c, t + i * 0.11, f, 0, i > 3 ? 0.35 : 0.16, "triangle", 0.05); }); }
        else if (kind === "lose") { [392, 330, 262].forEach(function (f, i) { Sound.tone(c, t + i * 0.16, f, 0, 0.28, "sine", 0.04); }); }
        else if (kind === "brilliant") { [784, 988, 1175, 1568].forEach(function (f, i) { Sound.tone(c, t + i * 0.07, f, 0, 0.18, "triangle", 0.045); }); }
      } catch (e) { /* audio is optional */ }
    },
    // Pick the sound for a decorated move just made in `game` (after the move).
    forMove: function (m, game) {
      if (game && game.inCheck && game.inCheck()) return "check";
      return m && m.captured ? "capture" : "move";
    }
  };
  // iOS/Safari only allow audio after a gesture: unlock on the first touch or click.
  function unlockAudio() { if (Sound.on) Sound.ensure(); document.removeEventListener("pointerdown", unlockAudio, true); }
  document.addEventListener("pointerdown", unlockAudio, true);
  Sound.load();

  // ---------------------------------------------------------------- board
  // opts: {side: "w"|"b" (only this side may move), onMove({from,to,promotion})}
  function Board(el, game, opts) {
    this.el = el; this.game = game; this.opts = opts || {};
    this.flipped = false; this.sel = null; this.last = null; this.marks = {}; this.arrows = []; this.enabled = true; this.badge = null;
    this.uid = "b" + Math.random().toString(36).slice(2, 8);
    this.pieces = {}; this.sqEls = {}; this.built = null; this.drag = null; this.lastPtr = 0; this.promoBox = null;
    el.classList.add("cb");
    var self = this;
    el.addEventListener("pointerdown", function (e) { self.down(e); });
    el.addEventListener("pointermove", function (e) { self.dragMove(e); });
    el.addEventListener("pointerup", function (e) { self.up(e); });
    el.addEventListener("pointercancel", function () { self.cancelDrag(); });
    el.addEventListener("lostpointercapture", function () { if (self.drag) self.cancelDrag(); });
    el.addEventListener("contextmenu", function (e) { if (e.target.closest(".sq")) e.preventDefault(); });
    // Keyboard activation (Enter/Space on a square). Pointer taps are handled above.
    el.addEventListener("click", function (e) {
      if (Date.now() - self.lastPtr < 600) return;
      var b = e.target.closest(".sq"); if (b) self.tap(b.getAttribute("data-sq"));
    });
    el.addEventListener("keydown", function (e) {
      var b = e.target.closest(".sq"); if (!b) return;
      if (e.key === "Escape") { self.sel = null; self.render(); return; }
      var s = b.getAttribute("data-sq"), f = FILES.indexOf(s[0]), r = parseInt(s[1], 10);
      var d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key];
      if (!d) return;
      e.preventDefault();
      if (self.flipped) d = [-d[0], -d[1]];
      var nf = Math.min(7, Math.max(0, f + d[0])), nr = Math.min(8, Math.max(1, r + d[1]));
      var t = self.sqEls[FILES[nf] + nr]; if (t) t.focus();
    });
    this.render();
  }

  Board.prototype.colRow = function (s) {
    var f = FILES.indexOf(s[0]), r = parseInt(s[1], 10);
    return [this.flipped ? 7 - f : f, this.flipped ? r - 1 : 8 - r];
  };
  Board.prototype.center = function (s) { var cr = this.colRow(s); return [cr[0] + 0.5, cr[1] + 0.5]; };
  Board.prototype.place = function (pel, s) {
    var cr = this.colRow(s);
    pel.style.transform = "translate(" + (cr[0] * 100) + "%," + (cr[1] * 100) + "%)";
  };

  // Builds the 64 square buttons and the piece layer (again only when flipped changes).
  Board.prototype.build = function () {
    var el = this.el;
    el.innerHTML = "";
    this.sqEls = {}; this.pieces = {};
    for (var row = 0; row < 8; row++) {
      for (var col = 0; col < 8; col++) {
        var r = this.flipped ? row + 1 : 8 - row, f = this.flipped ? 7 - col : col, s = FILES[f] + r;
        var b = document.createElement("button");
        b.type = "button"; b.setAttribute("data-sq", s);
        b.setAttribute("data-base", "sq " + ((f + r) % 2 === 0 ? "dark" : "light"));
        if (col === 0) { var c1 = document.createElement("span"); c1.className = "coord"; c1.setAttribute("aria-hidden", "true"); c1.textContent = r; b.appendChild(c1); }
        if (row === 7) { var c2 = document.createElement("span"); c2.className = "coord coord-file"; c2.setAttribute("aria-hidden", "true"); c2.textContent = FILES[f]; b.appendChild(c2); }
        el.appendChild(b);
        this.sqEls[s] = b;
      }
    }
    this.layer = document.createElement("div");
    this.layer.className = "pc-layer"; this.layer.setAttribute("aria-hidden", "true");
    el.appendChild(this.layer);
    this.built = this.flipped;
    el.classList.toggle("flipped", this.flipped);
  };

  // Moves piece elements from the previous position to the current one: unchanged
  // pieces stay, moved pieces glide (castling moves both king and rook), captured
  // pieces fade, new pieces (promotion, take-back) fade in.
  Board.prototype.syncPieces = function (instant) {
    var g = this.game, want = {}, s, self = this;
    for (var r = 1; r <= 8; r++) for (var f = 0; f < 8; f++) { s = FILES[f] + r; var p = g.get(s); if (p) want[s] = p; }
    var old = this.pieces, next = {}, free = [], need = [];
    Object.keys(old).forEach(function (q) { if (want[q] === old[q].p) next[q] = old[q]; else free.push({ sq: q, e: old[q] }); });
    Object.keys(want).forEach(function (q) { if (!next[q]) need.push(q); });
    function take(i, to) { var e = free[i].e; free.splice(i, 1); next[to] = e; e.moved = true; }
    // 1. The last move's piece goes where it went (and becomes the promoted piece).
    var lm = this.last;
    if (lm && need.indexOf(lm.to) >= 0) {
      for (var i = 0; i < free.length; i++) {
        var fp = free[i].e.p, wp = want[lm.to];
        if (free[i].sq === lm.from && (fp === wp || (fp.toLowerCase() === "p" && (fp === "P") === (wp === wp.toUpperCase())))) {
          take(i, lm.to); need.splice(need.indexOf(lm.to), 1); break;
        }
      }
    }
    // 2. Others: nearest element showing the same piece.
    need.slice().forEach(function (q) {
      var best = -1, bd = 99, a = self.colRow(q);
      free.forEach(function (x, k) {
        if (x.e.p !== want[q]) return;
        var b = self.colRow(x.sq), d = Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]);
        if (d < bd) { bd = d; best = k; }
      });
      if (best >= 0) { take(best, q); need.splice(need.indexOf(q), 1); }
    });
    var anim = !instant && !reduced();
    // 3. Fade out what is left over (captures).
    free.forEach(function (x) {
      var e = x.e.el;
      if (!anim) { e.remove(); return; }
      e.classList.add("gone");
      setTimeout(function () { e.remove(); }, ANIM_MS + 60);
    });
    // 4. Create pieces that have no element yet.
    need.forEach(function (q) {
      var e = document.createElement("div");
      e.className = "piece" + (anim ? " enter" : "");
      self.place(e, q);
      self.layer.appendChild(e);
      next[q] = { el: e, p: null };
      if (anim) requestAnimationFrame(function () { requestAnimationFrame(function () { e.classList.remove("enter"); }); });
    });
    Object.keys(next).forEach(function (q) {
      var x = next[q];
      if (x.p !== want[q]) { x.el.innerHTML = pieceSvg(want[q]); x.p = want[q]; }
      x.el.setAttribute("data-sq", q);
      if (x.moved) {
        x.moved = false;
        x.el.classList.toggle("moving", anim);
        if (anim) setTimeout(function () { x.el.classList.remove("moving"); }, ANIM_MS + 40);
      }
      if (!x.el.classList.contains("dragging")) self.place(x.el, q);
    });
    this.pieces = next;
  };

  Board.prototype.render = function (instant) {
    var g = this.game, checkSq = null, self = this;
    if (this.built !== this.flipped) { this.build(); instant = true; }
    if (g.inCheck()) {
      for (var i = 0; i < 64; i++) { var s0 = FILES[i % 8] + (8 - Math.floor(i / 8)); var p0 = g.get(s0); if (p0 && p0.toLowerCase() === "k" && (p0 === "K") === (g.turn === "w")) checkSq = s0; }
    }
    var targets = {};
    if (this.sel) g.moves({ square: this.sel, verbose: false }).forEach(function (m) { targets[C.name(m.to)] = m.captured ? "cap" : "dot"; });
    Object.keys(this.sqEls).forEach(function (sq) {
      var b = self.sqEls[sq], piece = g.get(sq), cls = [b.getAttribute("data-base")];
      if (sq === self.sel) cls.push("sel");
      if (self.last && (sq === self.last.from || sq === self.last.to)) cls.push("last");
      if (targets[sq]) cls.push("target", "t-" + targets[sq]);
      if (sq === checkSq) cls.push("check");
      if (self.marks[sq]) cls.push(self.marks[sq]);
      if (self.drag && self.drag.on && self.drag.over === sq && targets[sq]) cls.push("drop");
      var name = cls.join(" ");
      if (b.className !== name) b.className = name;
      var label = sq + (piece ? " " + (piece === piece.toUpperCase() ? "white " : "black ") + C.NAMES[piece.toLowerCase()] : " empty") +
                  (targets[sq] ? ", can move here" : "") + (sq === self.sel ? ", selected" : "");
      if (b.getAttribute("aria-label") !== label) b.setAttribute("aria-label", label);
    });
    this.el.classList.toggle("locked", !this.enabled);
    if (this.layer) { if (instant) this.layer.classList.add("instant"); }
    this.syncPieces(instant);
    if (instant && this.layer) { void this.layer.offsetWidth; this.layer.classList.remove("instant"); }
    this.drawArrows();
    this.drawBadge();
  };

  // End-of-game marks: the losing king tips over, the winning king glows. Cleared by clearEnd().
  Board.prototype.endMarks = function (loserSq, winnerSq) {
    var lo = loserSq && this.pieces[loserSq], wi = winnerSq && this.pieces[winnerSq];
    if (lo) lo.el.classList.add("toppled");
    if (wi) wi.el.classList.add("crowned");
  };
  Board.prototype.clearEnd = function () {
    var self = this;
    Object.keys(this.pieces).forEach(function (q) { self.pieces[q].el.classList.remove("toppled", "crowned"); });
  };

  // Live-review badge on a square's corner: {sq, key, sym, text} or null.
  Board.prototype.drawBadge = function () {
    var b = this.badge, el = this.badgeEl;
    if (!b) { if (el) el.hidden = true; return; }
    if (!el || el.parentNode !== this.el) {
      el = this.badgeEl = document.createElement("span");
      el.setAttribute("aria-hidden", "true");
      this.el.appendChild(el);
    }
    var cr = this.colRow(b.sq);
    el.className = "mv-badge rv-" + b.key + (b.fresh ? " fresh" : "");
    el.textContent = b.sym;
    el.title = b.text;
    el.style.left = ((cr[0] + 1) * 12.5) + "%";
    el.style.top = (cr[1] * 12.5) + "%";
    el.hidden = false;
    b.fresh = false;
  };

  Board.prototype.drawArrows = function () {
    var old = this.el.querySelector(".board-arrows");
    if (old) old.remove();
    if (!this.arrows.length) return;
    var svg = document.createElementNS(SVGNS, "svg");
    svg.setAttribute("class", "board-arrows"); svg.setAttribute("viewBox", "0 0 8 8"); svg.setAttribute("aria-hidden", "true");
    var defs = document.createElementNS(SVGNS, "defs"), self = this;
    ["good", "danger"].forEach(function (k) {
      var mk = document.createElementNS(SVGNS, "marker");
      mk.setAttribute("id", self.uid + "-" + k); mk.setAttribute("viewBox", "0 0 10 10"); mk.setAttribute("refX", "5"); mk.setAttribute("refY", "5");
      mk.setAttribute("markerWidth", "3"); mk.setAttribute("markerHeight", "3"); mk.setAttribute("orient", "auto-start-reverse");
      var path = document.createElementNS(SVGNS, "path");
      path.setAttribute("d", "M0,0 L10,5 L0,10 z"); path.setAttribute("class", "arrow-head arrow-" + k);
      mk.appendChild(path); defs.appendChild(mk);
    });
    svg.appendChild(defs);
    this.arrows.forEach(function (a) {
      var p = self.center(a.from), q = self.center(a.to);
      var dx = q[0] - p[0], dy = q[1] - p[1], len = Math.sqrt(dx * dx + dy * dy) || 1;
      var line = document.createElementNS(SVGNS, "line");
      line.setAttribute("x1", p[0].toFixed(2)); line.setAttribute("y1", p[1].toFixed(2));
      line.setAttribute("x2", (q[0] - dx / len * 0.3).toFixed(2)); line.setAttribute("y2", (q[1] - dy / len * 0.3).toFixed(2));
      line.setAttribute("class", "arrow arrow-" + (a.kind || "good"));
      line.setAttribute("marker-end", "url(#" + self.uid + "-" + (a.kind || "good") + ")");
      svg.appendChild(line);
    });
    this.el.appendChild(svg);
  };
  Board.prototype.clearCoach = function () { this.marks = {}; this.arrows = []; };

  // ---------------------------------------------------------- interaction
  Board.prototype.sqAt = function (x, y) {
    var r = this.el.getBoundingClientRect();
    var col = Math.floor((x - r.left) / r.width * 8), row = Math.floor((y - r.top) / r.height * 8);
    if (col < 0 || col > 7 || row < 0 || row > 7) return null;
    return FILES[this.flipped ? 7 - col : col] + (this.flipped ? row + 1 : 8 - row);
  };
  Board.prototype.isMine = function (sq) {
    var g = this.game, p = g.get(sq);
    return !!p && (p === p.toUpperCase()) === (g.turn === "w") && (!this.opts.side || this.opts.side === g.turn);
  };
  Board.prototype.movesTo = function (from, to) {
    return this.game.moves({ square: from, verbose: false }).filter(function (m) { return C.name(m.to) === to; });
  };
  Board.prototype.commit = function (from, to) {
    var cand = this.movesTo(from, to), self = this;
    this.sel = null;
    if (!cand.length) { this.render(); return; }
    if (cand.length > 1) { this.render(); this.promote(from, to, function (pr) { self.opts.onMove({ from: from, to: to, promotion: pr }); }); return; }
    this.opts.onMove({ from: from, to: to });
  };
  // Tap / click / keyboard: select, then choose a target square.
  Board.prototype.tap = function (sq) {
    if (!this.enabled || this.promoBox) return;
    if (this.sel && this.sel !== sq && this.movesTo(this.sel, sq).length) { this.commit(this.sel, sq); return; }
    this.sel = this.isMine(sq) && this.sel !== sq ? sq : null;
    this.render();
  };
  Board.prototype.down = function (e) {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    this.lastPtr = Date.now();
    if (!this.enabled || this.promoBox || this.drag) return;
    var sq = this.sqAt(e.clientX, e.clientY);
    if (!sq) return;
    e.preventDefault();
    if (this.sel && this.sel !== sq && this.movesTo(this.sel, sq).length) { this.commit(this.sel, sq); return; }
    if (!this.isMine(sq)) { if (this.sel) { this.sel = null; this.render(); } return; }
    var was = this.sel === sq;
    this.sel = sq;
    this.render();
    this.drag = { from: sq, x0: e.clientX, y0: e.clientY, id: e.pointerId, was: was, on: false, over: sq };
    try { this.el.setPointerCapture(e.pointerId); } catch (err) { /* older browsers */ }
  };
  Board.prototype.dragMove = function (e) {
    var d = this.drag;
    if (!d || e.pointerId !== d.id) return;
    var x = e.clientX, y = e.clientY;
    if (!d.on) {
      if (Math.abs(x - d.x0) + Math.abs(y - d.y0) < 6) return;
      var pc = this.pieces[d.from];
      if (!pc) return;
      d.on = true; d.el = pc.el;
      d.el.classList.add("dragging");
    }
    e.preventDefault();
    var r = this.el.getBoundingClientRect(), size = r.width / 8;
    d.el.style.transform = "translate(" + (x - r.left - size / 2).toFixed(1) + "px," + (y - r.top - size / 2).toFixed(1) + "px) scale(1.12)";
    var over = this.sqAt(x, y);
    if (over !== d.over) { d.over = over; this.render(); }
  };
  Board.prototype.up = function (e) {
    var d = this.drag;
    if (!d || e.pointerId !== d.id) return;
    this.drag = null; this.lastPtr = Date.now();
    if (d.on) {
      d.el.classList.remove("dragging");
      var sq = this.sqAt(e.clientX, e.clientY);
      if (sq && sq !== d.from && this.movesTo(d.from, sq).length) { this.commit(d.from, sq); return; }
      this.render(); // back to its square (selection kept, so a tap can still finish the move)
      return;
    }
    if (d.was) { this.sel = null; this.render(); } // tapping the selected piece again deselects it
  };
  Board.prototype.cancelDrag = function () {
    var d = this.drag;
    this.drag = null;
    if (d && d.el) d.el.classList.remove("dragging");
    if (d) this.render();
  };

  // Promotion picker over the board: queen, rook, bishop, knight (or cancel).
  Board.prototype.promote = function (from, to, cb) {
    var self = this, white = this.game.turn === "w";
    var box = document.createElement("div");
    box.className = "promo-pick";
    box.setAttribute("role", "dialog"); box.setAttribute("aria-label", "Choose a piece for your pawn");
    var title = document.createElement("p"); title.textContent = "Your pawn becomes:"; box.appendChild(title);
    var row = document.createElement("div"); row.className = "promo-row"; box.appendChild(row);
    function close() { box.remove(); self.promoBox = null; self.render(); }
    ["q", "r", "b", "n"].forEach(function (p) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "promo-btn";
      b.setAttribute("aria-label", C.NAMES[p]);
      b.innerHTML = pieceSvg(white ? p.toUpperCase() : p) + '<span class="small"></span>';
      b.querySelector("span").textContent = C.NAMES[p];
      b.addEventListener("click", function () { box.remove(); self.promoBox = null; cb(p); });
      row.appendChild(b);
    });
    var cancel = document.createElement("button");
    cancel.type = "button"; cancel.className = "btn small ghost"; cancel.textContent = "Cancel";
    cancel.addEventListener("click", close);
    box.appendChild(cancel);
    box.addEventListener("keydown", function (e) { if (e.key === "Escape") close(); });
    box.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
    this.el.appendChild(box);
    this.promoBox = box;
    row.querySelector("button").focus();
  };

  window.ILPBoard = { Board: Board, Sound: Sound, pieceSvg: pieceSvg, ART: ART, reduced: reduced };
})();

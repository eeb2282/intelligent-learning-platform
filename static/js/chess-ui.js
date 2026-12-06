/* Chess board UI for games and puzzles. Uses ILPChess (chess-engine.js) for all rules
   and ILPCoach (chess-coach.js) for explanations. The coach and bot commentary appear
   in a non-interactive side feed (Charter §14). Heavy thinking runs in a Web Worker
   (chess-worker.js) with a synchronous fallback, so the page stays responsive.
   No inline styles (CSP): highlights are CSS classes, arrows are SVG attributes. */
(function () {
  "use strict";
  var C = window.ILPChess, K = window.ILPCoach;
  if (!C) return;
  var GLYPH = { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" };
  var VS = "︎"; // text presentation (avoid emoji pawns on some phones)
  var FILES = "abcdefgh";
  var SVGNS = "http://www.w3.org/2000/svg";

  function csrf() { var m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/); return m ? decodeURIComponent(m[1]) : ""; }
  function post(url, body) {
    return fetch(url, { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
                        body: JSON.stringify(body) }).then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
  }
  function pick(list) { return list[Math.floor(Math.random() * list.length)]; }

  // ------------------------------------------------------------ engine bridge
  // Runs engine commands in a worker; falls back to the main thread if workers are
  // unavailable, fail to load, error, or exceed their time budget.
  function Bridge(url) {
    this.seq = 0; this.pending = {}; this.w = null;
    if (url && window.Worker) {
      try {
        this.w = new Worker(url);
        var self = this;
        this.w.onmessage = function (e) {
          var d = e.data, p = self.pending[d.id];
          if (!p) return;
          delete self.pending[d.id]; clearTimeout(p.timer);
          if (d.ok) p.resolve(d.result); else p.resolve(self.local(p.msg));
        };
        this.w.onerror = function () { self.fail(); };
      } catch (e) { this.w = null; }
    }
  }
  Bridge.prototype.local = function (msg) {
    var g = new C.Game(msg.fen || C.START);
    (msg.moves || []).forEach(function (u) { g.move(u); });
    if (msg.cmd === "bot") {
      var bot = C.BOTS.find(function (b) { return b.id === msg.bot; }) || C.BOTS[0];
      var m = C.chooseBotMove(g, bot); return m ? m.uci : null;
    }
    if (!K) return null;
    if (msg.cmd === "assess") return K.assess(g, msg.uci, msg.opts || {});
    if (msg.cmd === "review") return K.review(msg.fen || C.START, msg.moves || [], msg.color, msg.opts || {});
    return null;
  };
  Bridge.prototype.fail = function () {
    if (this.w) { try { this.w.terminate(); } catch (e) { /* ignore */ } }
    this.w = null;
    var pend = this.pending, self = this;
    this.pending = {};
    Object.keys(pend).forEach(function (id) {
      clearTimeout(pend[id].timer);
      var r; try { r = self.local(pend[id].msg); } catch (e) { r = null; }
      pend[id].resolve(r);
    });
  };
  Bridge.prototype.run = function (msg, timeoutMs) {
    var self = this;
    return new Promise(function (resolve) {
      if (!self.w) {
        setTimeout(function () { var r; try { r = self.local(msg); } catch (e) { r = null; } resolve(r); }, 30);
        return;
      }
      var id = ++self.seq;
      msg.id = id;
      self.pending[id] = { resolve: resolve, msg: msg, timer: setTimeout(function () { self.fail(); }, timeoutMs || 8000) };
      self.w.postMessage(msg);
    });
  };

  // -------------------------------------------------------------------- board
  function Board(el, game, opts) {
    this.el = el; this.game = game; this.opts = opts || {};
    this.flipped = false; this.sel = null; this.last = null; this.marks = {}; this.arrows = []; this.enabled = true;
    this.uid = "b" + Math.random().toString(36).slice(2, 8);
    var self = this;
    el.addEventListener("click", function (e) { var b = e.target.closest(".sq"); if (b) self.click(b.getAttribute("data-sq")); });
    el.addEventListener("keydown", function (e) {
      var b = e.target.closest(".sq"); if (!b) return;
      var s = b.getAttribute("data-sq"), f = FILES.indexOf(s[0]), r = parseInt(s[1], 10);
      var d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key];
      if (!d) return;
      e.preventDefault();
      if (self.flipped) d = [-d[0], -d[1]];
      var nf = Math.min(7, Math.max(0, f + d[0])), nr = Math.min(8, Math.max(1, r + d[1]));
      var t = el.querySelector('[data-sq="' + FILES[nf] + nr + '"]'); if (t) t.focus();
    });
    this.render();
  }
  Board.prototype.center = function (s) {
    var f = FILES.indexOf(s[0]), r = parseInt(s[1], 10);
    var col = this.flipped ? 7 - f : f, row = this.flipped ? r - 1 : 8 - r;
    return [col + 0.5, row + 0.5];
  };
  Board.prototype.drawArrows = function () {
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
  Board.prototype.render = function () {
    var g = this.game, html = "", checkSq = null;
    if (g.inCheck()) {
      for (var i = 0; i < 64; i++) { var s = FILES[i % 8] + (8 - Math.floor(i / 8)); var p = g.get(s); if (p && p.toLowerCase() === "k" && (p === "K") === (g.turn === "w")) checkSq = s; }
    }
    var targets = {};
    if (this.sel) g.moves({ square: this.sel, verbose: false }).forEach(function (m) { targets[C.name(m.to)] = true; });
    for (var row = 0; row < 8; row++) {
      for (var col = 0; col < 8; col++) {
        var r = this.flipped ? row + 1 : 8 - row, f = this.flipped ? 7 - col : col;
        var sq = FILES[f] + r, piece = g.get(sq);
        var cls = ["sq", (f + r) % 2 === 0 ? "dark" : "light"];
        if (sq === this.sel) cls.push("sel");
        if (this.last && (sq === this.last.from || sq === this.last.to)) cls.push("last");
        if (targets[sq]) cls.push("target");
        if (sq === checkSq) cls.push("check");
        if (this.marks[sq]) cls.push(this.marks[sq]);
        var label = sq + (piece ? " " + (piece === piece.toUpperCase() ? "white " : "black ") + C.NAMES[piece.toLowerCase()] : " empty");
        var inner = piece ? '<span class="' + (piece === piece.toUpperCase() ? "pc-w" : "pc-b") + '" aria-hidden="true">' + GLYPH[piece.toLowerCase()] + VS + "</span>" : "";
        if (col === 0) inner += '<span class="coord" aria-hidden="true">' + r + "</span>";
        if (row === 7) inner += '<span class="coord coord-file" aria-hidden="true">' + FILES[f] + "</span>";
        html += '<button type="button" class="' + cls.join(" ") + '" data-sq="' + sq + '" aria-label="' + label + '">' + inner + "</button>";
      }
    }
    this.el.innerHTML = html;
    this.drawArrows();
  };
  Board.prototype.clearCoach = function () { this.marks = {}; this.arrows = []; };
  Board.prototype.click = function (sq) {
    if (!this.enabled) return;
    var g = this.game, piece = g.get(sq);
    var mine = piece && ((piece === piece.toUpperCase()) === (g.turn === "w")) && (!this.opts.side || this.opts.side === g.turn);
    if (this.sel) {
      var cand = g.moves({ square: this.sel, verbose: false }).filter(function (m) { return C.name(m.to) === sq; });
      if (cand.length) {
        var self = this, from = this.sel;
        this.sel = null;
        if (cand.length > 1) return this.promote(function (pr) { self.opts.onMove({ from: from, to: sq, promotion: pr }); });
        return this.opts.onMove({ from: from, to: sq });
      }
    }
    this.sel = mine ? sq : null;
    this.render();
    var b = this.el.querySelector('[data-sq="' + sq + '"]'); if (b) b.focus();
  };
  Board.prototype.promote = function (cb) {
    var box = document.querySelector("[data-promo]"), row = box.querySelector(".row");
    row.innerHTML = "";
    ["q", "r", "b", "n"].forEach(function (p) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "btn"; b.textContent = GLYPH[p] + VS + " " + C.NAMES[p];
      b.addEventListener("click", function () { box.hidden = true; cb(p); });
      row.appendChild(b);
    });
    box.hidden = false;
    this.render();
  };

  function Feed(el) { this.el = el; }
  Feed.prototype.add = function (text, kind) {
    var li = document.createElement("li");
    li.className = "k-" + (kind || "info"); li.textContent = text;
    this.el.appendChild(li); this.el.scrollTop = this.el.scrollHeight;
    return li;
  };

  // Puts a coach note on the board: green arrow for the better move, red rings on danger squares.
  function markNote(board, note) {
    board.clearCoach();
    (note.danger || []).forEach(function (s) { board.marks[s] = "danger-sq"; });
    (note.good || []).forEach(function (s) { if (!board.marks[s]) board.marks[s] = "coach-sq"; });
    if (note.arrow) board.arrows = [{ from: note.arrow.from, to: note.arrow.to, kind: "good" }];
  }

  // ------------------------------------------------------------------ games
  var playBox = document.querySelector("[data-chess-play]");
  if (playBox) {
    var mode = playBox.getAttribute("data-mode");
    var coachOn = mode !== "assessment" && playBox.getAttribute("data-coach") === "1" && !!K;
    var bridge = new Bridge(playBox.getAttribute("data-worker-url"));
    var feed = new Feed(playBox.querySelector("[data-feed]"));
    var movesEl = playBox.querySelector("[data-moves]");
    var retryBox = playBox.querySelector("[data-retry]");
    var reviewBox = playBox.querySelector("[data-review]");
    var game = new C.Game(), bot = C.BOTS[0], side = "w", board = null, over = false, mistakes = 0, takebacks = 0;
    var epoch = 0, busy = false, paused = false, commentator = K ? new K.Commentator({ gap: 2 }) : null;
    var gameId = null, saveBody = null;
    var botsEl = playBox.querySelector("[data-bots]");
    C.BOTS.forEach(function (b, i) {
      var el = document.createElement("button");
      el.type = "button"; el.className = "bot" + (i === 0 ? " on" : "");
      el.innerHTML = '<div class="av"></div><strong></strong><div class="small"></div><div class="small muted"></div>';
      el.querySelector(".av").textContent = b.avatar;
      el.querySelector("strong").textContent = b.name; el.querySelector(".small").textContent = b.blurb;
      el.querySelector(".muted").textContent = "Level " + b.level;
      el.addEventListener("click", function () { bot = b; botsEl.querySelectorAll(".bot").forEach(function (x) { x.classList.remove("on"); }); el.classList.add("on"); });
      botsEl.appendChild(el);
    });
    function quip(kind) { var q = bot.quips[kind]; if (q && q.length) feed.add(bot.avatar + " " + pick(q), "bot"); }
    function ucis() { return game.history.map(function (u) { return u.uci; }); }
    function renderMoves() {
      movesEl.innerHTML = "";
      var h = game.history;
      for (var i = 0; i < h.length; i += 2) {
        var li = document.createElement("li");
        li.textContent = h[i].san + (h[i + 1] ? "  " + h[i + 1].san : "");
        movesEl.appendChild(li);
      }
    }
    function showRetry(on) { if (retryBox) retryBox.hidden = !on; paused = on; }

    function finish(st, resigned) {
      over = true; board.enabled = false; busy = false; showRetry(false);
      var result = resigned ? (side === "w" ? "0-1" : "1-0") : st.result;
      var reason = resigned ? "resignation" : st.reason;
      var youWin = (result === "1-0" && side === "w") || (result === "0-1" && side === "b");
      feed.add("Game over: " + result + " (" + reason + ")", "info");
      quip(result === "1/2-1/2" ? "draw" : youWin ? "lose" : "win");
      saveBody = { id: gameId, bot: bot.id, mode: mode, coached: coachOn, color: side, result: result, reason: reason,
                   moves: game.history.map(function (u) { return u.san; }), mistakes: mistakes, takebacks: takebacks };
      post(playBox.getAttribute("data-save-url"), saveBody)
        .then(function () { feed.add("Game saved to your record.", "info"); })
        .catch(function () { feed.add("Couldn't save the game (connection problem). Your play still counts as practice.", "warning"); })
        .then(function () { if (K && game.history.length >= 2) runReview(epoch); });
    }

    // Post-game review: the three most important moments, with the engine's better move.
    function runReview(myEpoch) {
      if (!reviewBox) return;
      reviewBox.hidden = false;
      var list = reviewBox.querySelector("[data-review-list]"), status = reviewBox.querySelector("[data-review-status]");
      list.innerHTML = ""; status.textContent = "Looking back at your game…";
      var finalGame = game, moves = ucis();
      bridge.run({ cmd: "review", moves: moves, color: side, opts: { depth: 3, ms: 250, totalMs: 15000 } }, 40000).then(function (rv) {
        if (myEpoch !== epoch) return;
        if (!rv) { status.textContent = "The review isn't available right now."; return; }
        status.textContent = rv.moments.length ? "Key moments:" : "No big mistakes found. Well played!";
        rv.moments.forEach(function (mo) {
          var li = document.createElement("li");
          li.className = "k-" + (mo.cls === "blunder" ? "mistake" : mo.cls === "mistake" ? "warning" : "good");
          var head = document.createElement("strong");
          head.textContent = "Move " + mo.moveNo + ": " + mo.san + " ";
          li.appendChild(head);
          li.appendChild(document.createTextNode(mo.text));
          var btn = document.createElement("button");
          btn.type = "button"; btn.className = "btn small"; btn.textContent = "Show on board";
          btn.addEventListener("click", function () {
            var pos = new C.Game(mo.fen);
            board.game = pos; board.last = null; board.enabled = false;
            var played = pos.findMove(mo.san);
            markNote(board, mo);
            if (played) board.arrows.push({ from: played.from, to: played.to, kind: "danger" });
            if (mo.cls !== "blunder" && mo.cls !== "mistake" && played) board.arrows = [{ from: played.from, to: played.to, kind: "good" }];
            board.render();
            backBtn.hidden = false;
          });
          li.appendChild(document.createTextNode(" "));
          li.appendChild(btn);
          list.appendChild(li);
        });
        var backBtn = reviewBox.querySelector("[data-review-back]");
        backBtn.onclick = function () { board.game = finalGame; board.clearCoach(); board.render(); backBtn.hidden = true; };
        // Record recurring error types on the server (idempotent, same game id).
        if (rv.errors.length && saveBody) {
          post(playBox.getAttribute("data-save-url"), Object.assign({}, saveBody, { errors: rv.errors.slice(0, 60) })).catch(function () { /* best effort */ });
        }
      });
    }

    function afterMove(m, byLearner) {
      board.last = { from: m.from, to: m.to };
      board.render(); renderMoves();
      var st = game.status();
      if (m.captured) quip(byLearner ? "lose_piece" : "capture");
      if (st.over) { finish(st); return true; }
      if (st.check && !byLearner) quip("check");
      return false;
    }

    function botTurn() {
      if (over || game.turn === side) return;
      var myEpoch = epoch, t0 = Date.now();
      busy = true; board.enabled = false;
      bridge.run({ cmd: "bot", moves: ucis(), bot: bot.id }, (bot.ms || 1000) * 3 + 4000).then(function (uci) {
        if (myEpoch !== epoch || over) return;
        setTimeout(function () {
          if (myEpoch !== epoch || over) return;
          var made = uci ? game.move(uci) : null;
          if (!made) { var m = C.chooseBotMove(game, bot); made = m ? game.move(m.uci) : null; } // never trust, always validate
          busy = false;
          if (!made) return;
          board.clearCoach();
          if (!afterMove(made, false)) board.enabled = true;
        }, Math.max(0, 350 - (Date.now() - t0)));
      });
    }

    function learnerMove(mv) {
      if (over || busy || paused || game.turn !== side) return;
      var made = game.move(mv);
      if (!made) { board.render(); return; }
      board.clearCoach();
      if (afterMove(made, true)) return;
      if (!coachOn) { botTurn(); return; }
      var myEpoch = epoch;
      busy = true; board.enabled = false;
      var hist = ucis();
      bridge.run({ cmd: "assess", moves: hist.slice(0, -1), uci: made.uci, opts: { depth: 3, ms: 600 } }, 6000).then(function (as) {
        if (myEpoch !== epoch || over) return;
        busy = false;
        var note = as ? commentator.next(as) : null;
        if (note) {
          feed.add("🧑‍🏫 " + note.text, note.kind);
          markNote(board, note);
          board.render();
          if (as.cls === "blunder" || as.cls === "mistake") mistakes++;
          if (as.cls === "blunder") { showRetry(true); return; } // wait: take back or keep going
        }
        botTurn();
      });
    }

    function takeBack() {
      if (!board || over || game.history.length === 0) return;
      epoch++; busy = false; showRetry(false);
      if (game.turn === side) { if (game.history.length < 2) return; game.undo(); game.undo(); }
      else game.undo();
      takebacks++;
      board.game = game; board.last = null; board.clearCoach(); board.enabled = true; board.render(); renderMoves();
      feed.add("Move taken back. Have another think!", "idea");
    }

    playBox.querySelector("[data-start]").addEventListener("click", function () {
      side = playBox.querySelector("[data-color]").value;
      playBox.querySelector("[data-setup]").hidden = true;
      playBox.querySelector("[data-opponent]").textContent = bot.avatar + " " + bot.name;
      epoch++;
      game = new C.Game(); over = false; mistakes = 0; takebacks = 0; busy = false; showRetry(false);
      if (commentator) commentator.reset();
      gameId = "g" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
      board = new Board(playBox.querySelector("[data-board]"), game, { side: side, onMove: learnerMove });
      board.flipped = side === "b"; board.render();
      quip("start");
      if (mode === "assessment") feed.add("Test game: the coach stays quiet. Show what you can do!", "info");
      else if (coachOn) feed.add("🧑‍🏫 I'll speak up only at important moments.", "idea");
      if (game.turn !== side) botTurn();
    });
    playBox.querySelector("[data-flip]").addEventListener("click", function () { if (board) { board.flipped = !board.flipped; board.render(); } });
    var undo = playBox.querySelector("[data-undo]");
    if (undo && mode !== "assessment") undo.addEventListener("click", takeBack);
    var retryUndo = playBox.querySelector("[data-retry-undo]"), retryGo = playBox.querySelector("[data-retry-go]");
    if (retryUndo && mode !== "assessment") retryUndo.addEventListener("click", takeBack);
    if (retryGo) retryGo.addEventListener("click", function () { if (!paused) return; showRetry(false); board.clearCoach(); board.render(); botTurn(); });
    playBox.querySelector("[data-resign]").addEventListener("click", function () { if (board && !over) { epoch++; finish(null, true); } });
  }

  // ---------------------------------------------------------------- puzzles
  var puzBox = document.querySelector("[data-chess-puzzle]");
  if (puzBox) {
    var data = JSON.parse(document.getElementById("puzzle-data").textContent);
    var pfeed = new Feed(puzBox.querySelector("[data-feed]"));
    var pgame, tries = 0, usedHint = false, done = false;
    try { pgame = new C.Game(data.fen); } catch (e) { pgame = null; }
    if (!pgame || pgame.illegal) {
      pfeed.add("This puzzle position needs fixing by the content team. Please try another puzzle.", "warning");
      puzBox.querySelector("[data-next]").hidden = false;
      return;
    }
    var review = puzBox.getAttribute("data-review") === "1";
    var pboard = new Board(puzBox.querySelector("[data-board]"), pgame, { side: pgame.turn, onMove: onMove });
    pboard.flipped = pgame.turn === "b"; pboard.render();
    function onMove(mv) {
      if (done) return;
      var made = pgame.move(mv);
      if (!made) { pboard.render(); return; }
      pboard.last = { from: made.from, to: made.to }; pboard.render(); pboard.enabled = false;
      post(puzBox.getAttribute("data-check-url"), { move: made.uci, hint: usedHint, review: review, try: tries })
        .then(function (r) {
          tries++;
          if (r.correct) {
            pfeed.add("✅ " + made.san + ": correct! " + (r.explain || ""), "good");
            done = true; puzBox.querySelector("[data-next]").hidden = false;
          } else if (r.final) {
            pfeed.add("The answer was " + r.solution.join(" or ") + ". " + (r.explain || ""), "idea");
            done = true; puzBox.querySelector("[data-next]").hidden = false;
          } else {
            pfeed.add("🔎 " + made.san + " isn't it. Try again!", "mistake");
            setTimeout(function () { pgame.undo(); pboard.last = null; pboard.enabled = true; pboard.render(); }, 700);
          }
        })
        .catch(function () { pfeed.add("Connection problem: your answer wasn't checked. Please try again.", "warning"); pgame.undo(); pboard.enabled = true; pboard.render(); });
    }
    var hintBtn = puzBox.querySelector("[data-hint]");
    if (hintBtn) hintBtn.addEventListener("click", function () { if (!done && data.hint) { usedHint = true; pfeed.add("💡 " + data.hint, "idea"); } });
    puzBox.querySelector("[data-reset]").addEventListener("click", function () {
      if (done) return;
      pgame = new C.Game(data.fen); pboard.game = pgame; pboard.last = null; pboard.sel = null; pboard.enabled = true; pboard.render();
    });
  }
})();

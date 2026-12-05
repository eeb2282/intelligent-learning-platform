/* Chess board UI for games and puzzles. Uses ILPChess (chess-engine.js) for all rules.
   The coach and bot commentary appear in a non-interactive side feed (Charter §14). */
(function () {
  "use strict";
  var C = window.ILPChess;
  if (!C) return;
  var GLYPH = { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" };
  var VS = "︎"; // text presentation (avoid emoji pawns on some phones)
  var FILES = "abcdefgh";

  function csrf() { var m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/); return m ? decodeURIComponent(m[1]) : ""; }
  function post(url, body) {
    return fetch(url, { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
                        body: JSON.stringify(body) }).then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
  }
  function pick(list) { return list[Math.floor(Math.random() * list.length)]; }

  function Board(el, game, opts) {
    this.el = el; this.game = game; this.opts = opts || {};
    this.flipped = false; this.sel = null; this.last = null; this.marks = {}; this.enabled = true;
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
  Board.prototype.render = function () {
    var g = this.game, html = "", checkSq = null;
    if (g.inCheck()) {
      for (var i = 0; i < 64; i++) { var s = FILES[i % 8] + (8 - Math.floor(i / 8)); var p = g.get(s); if (p && p.toLowerCase() === "k" && (p === "K") === (g.turn === "w")) checkSq = s; }
    }
    var targets = {};
    if (this.sel) g.moves({ square: this.sel }).forEach(function (m) { targets[m.to] = true; });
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
  };
  Board.prototype.click = function (sq) {
    if (!this.enabled) return;
    var g = this.game, piece = g.get(sq);
    var mine = piece && ((piece === piece.toUpperCase()) === (g.turn === "w")) && (!this.opts.side || this.opts.side === g.turn);
    if (this.sel) {
      var cand = g.moves({ square: this.sel }).filter(function (m) { return m.to === sq; });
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
    var self = this;
    ["q", "r", "b", "n"].forEach(function (p) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "btn"; b.textContent = GLYPH[p] + VS + " " + C.NAMES[p];
      b.addEventListener("click", function () { box.hidden = true; cb(p); });
      row.appendChild(b);
    });
    box.hidden = false;
    self.render();
  };

  function Feed(el) { this.el = el; }
  Feed.prototype.add = function (text, kind) {
    var li = document.createElement("li");
    li.className = "k-" + (kind || "info"); li.textContent = text;
    this.el.appendChild(li); this.el.scrollTop = this.el.scrollHeight;
  };

  // ------------------------------------------------------------------ games
  var playBox = document.querySelector("[data-chess-play]");
  if (playBox) {
    var mode = playBox.getAttribute("data-mode"), coachOn = playBox.getAttribute("data-coach") === "1";
    var feed = new Feed(playBox.querySelector("[data-feed]"));
    var movesEl = playBox.querySelector("[data-moves]");
    var game = new C.Game(), bot = C.BOTS[0], side = "w", board = null, over = false, mistakes = 0;
    var gameId = "g" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
    var botsEl = playBox.querySelector("[data-bots]");
    C.BOTS.forEach(function (b, i) {
      var el = document.createElement("button");
      el.type = "button"; el.className = "bot" + (i === 0 ? " on" : "");
      el.innerHTML = '<div class="av">' + b.avatar + "</div><strong></strong><div class='small'></div><div class='small muted'>Level " + b.level + "</div>";
      el.querySelector("strong").textContent = b.name; el.querySelector(".small").textContent = b.blurb;
      el.addEventListener("click", function () { bot = b; botsEl.querySelectorAll(".bot").forEach(function (x) { x.classList.remove("on"); }); el.classList.add("on"); });
      botsEl.appendChild(el);
    });
    function quip(kind) { feed.add(bot.avatar + " " + pick(bot.quips[kind]), "bot"); }
    function renderMoves() {
      movesEl.innerHTML = "";
      var h = game.history;
      for (var i = 0; i < h.length; i += 2) {
        var li = document.createElement("li");
        li.textContent = h[i].san + (h[i + 1] ? "  " + h[i + 1].san : "");
        movesEl.appendChild(li);
      }
    }
    function finish(st, resigned) {
      over = true; board.enabled = false;
      var result = resigned ? (side === "w" ? "0-1" : "1-0") : st.result;
      var reason = resigned ? "resignation" : st.reason;
      var youWin = (result === "1-0" && side === "w") || (result === "0-1" && side === "b");
      feed.add("Game over: " + result + " (" + reason + ")", "info");
      quip(result === "1/2-1/2" ? "draw" : youWin ? "lose" : "win");
      post(playBox.getAttribute("data-save-url"), { id: gameId, bot: bot.id, mode: mode, coached: coachOn, color: side, result: result,
                                                     reason: reason, moves: game.history.map(function (u) { return u.san; }), mistakes: mistakes })
        .then(function () { feed.add("Game saved to your record.", "info"); })
        .catch(function () { feed.add("Couldn't save the game (connection problem). Your play still counts as practice.", "warning"); });
    }
    function afterMove(m, byLearner) {
      board.last = { from: m.from, to: m.to }; board.marks = {};
      board.render(); renderMoves();
      var st = game.status();
      if (m.captured) quip(byLearner ? "lose_piece" : "capture");
      if (st.over) return finish(st);
      if (st.check && !byLearner) quip("check");
      if (game.turn !== side) setTimeout(botMove, 350);
    }
    function botMove() {
      if (over) return;
      board.enabled = false;
      setTimeout(function () {
        var m = C.chooseBotMove(game, bot);
        if (!m) return;
        var made = game.move(m.uci);
        board.enabled = true;
        afterMove(made, false);
      }, 50);
    }
    function learnerMove(mv) {
      if (over || game.turn !== side) return;
      var before = game.clone();
      var made = game.move(mv);
      if (!made) { board.render(); return; }
      if (coachOn) {
        var notes = C.coachMove(before, made, { depth: 2, ms: 500 });
        notes.forEach(function (n) {
          feed.add("🧑‍🏫 " + n.text, n.kind);
          if (n.kind === "mistake" || n.kind === "missed") mistakes++;
          n.squares.forEach(function (s) { board.marks[s] = n.kind === "good" ? "coach-sq" : "hint-sq"; });
        });
      }
      var marks = board.marks;
      afterMove(made, true);
      board.marks = marks; board.render();
    }
    playBox.querySelector("[data-start]").addEventListener("click", function () {
      side = playBox.querySelector("[data-color]").value;
      playBox.querySelector("[data-setup]").hidden = true;
      playBox.querySelector("[data-opponent]").textContent = bot.avatar + " " + bot.name;
      game = new C.Game(); over = false; mistakes = 0;
      board = new Board(playBox.querySelector("[data-board]"), game, { side: side, onMove: learnerMove });
      board.flipped = side === "b"; board.render();
      quip("start");
      if (mode === "assessment") feed.add("Test game: the coach stays quiet. Show what you can do!", "info");
      if (game.turn !== side) botMove();
    });
    var flip = playBox.querySelector("[data-flip]");
    flip.addEventListener("click", function () { if (board) { board.flipped = !board.flipped; board.render(); } });
    var undo = playBox.querySelector("[data-undo]");
    if (undo) undo.addEventListener("click", function () {
      if (!board || over) return;
      game.undo(); if (game.turn !== side) game.undo();
      board.last = null; board.marks = {}; board.render(); renderMoves();
      feed.add("Move taken back. Have another think!", "idea");
    });
    playBox.querySelector("[data-resign]").addEventListener("click", function () { if (board && !over) finish(null, true); });
  }

  // ---------------------------------------------------------------- puzzles
  var puzBox = document.querySelector("[data-chess-puzzle]");
  if (puzBox) {
    var data = JSON.parse(document.getElementById("puzzle-data").textContent);
    var pfeed = new Feed(puzBox.querySelector("[data-feed]"));
    var pgame = new C.Game(data.fen), tries = 0, usedHint = false, done = false;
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

/* Chess pages: games against the opponent roster, and puzzles. Uses ILPChess
   (chess-engine.js) for all rules, ILPBoard (chess-board.js) for the animated
   board, ILPOpponents (chess-opponents.js) for characters and replay helpers, and
   ILPCoach (chess-coach.js) for explanations. Coach and opponent remarks appear in
   a non-interactive side panel (Charter §14). Thinking runs in a Web Worker
   (chess-play-worker.js) with fallbacks, so the page stays responsive.
   No inline styles (CSP): highlights are CSS classes, positions use the CSSOM. */
(function () {
  "use strict";
  var C = window.ILPChess, K = window.ILPCoach, B = window.ILPBoard, O = window.ILPOpponents;
  if (!C || !B) return;
  var Sound = B.Sound;

  function csrf() { var m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/); return m ? decodeURIComponent(m[1]) : ""; }
  function post(url, body) {
    return fetch(url, { method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
                        body: JSON.stringify(body) }).then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
  }
  function pick(list) { return list[Math.floor(Math.random() * list.length)]; }
  function store(key, val) {
    try { if (val === undefined) return window.localStorage.getItem(key); window.localStorage.setItem(key, val); } catch (e) { /* not remembered */ }
    return null;
  }

  // ------------------------------------------------------------ engine bridge
  // Runs engine commands in a worker. If the worker can't load, errors or exceeds its
  // time budget, it tries the fallback worker, then the main thread.
  function Bridge(url, fallbackUrl) {
    this.seq = 0; this.pending = {}; this.w = null; this.fallbackUrl = fallbackUrl;
    this.start(url);
  }
  Bridge.prototype.start = function (url) {
    if (!url || !window.Worker) return;
    var self = this;
    try {
      this.w = new Worker(url);
      this.w.onmessage = function (e) {
        var d = e.data, p = self.pending[d.id];
        if (!p) return;
        delete self.pending[d.id]; clearTimeout(p.timer);
        if (d.ok) p.resolve(d.result);
        else { var r; try { r = self.local(p.msg); } catch (err) { r = null; } p.resolve(r); }
      };
      this.w.onerror = function () { self.fail(); };
    } catch (e) { this.w = null; }
  };
  Bridge.prototype.local = function (msg) {
    var g = new C.Game(msg.fen || C.START);
    (msg.moves || []).forEach(function (u) { g.move(u); });
    if (msg.cmd === "opp" && O) { var opp = O.byId(msg.opp); return opp ? O.chooseMove(C, g, opp) : null; }
    if (msg.cmd === "eval") {
      var res = C.analyse(g, { depth: 2, ms: 150 }), s = res.moves.length ? res.moves[0].score : 0;
      return { cp: (g.turn === "w" ? 1 : -1) * s, mate: 0 };
    }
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
    var next = this.fallbackUrl; this.fallbackUrl = null;
    if (next) this.start(next);
    Object.keys(pend).forEach(function (id) {
      clearTimeout(pend[id].timer);
      if (self.w) { self.run(pend[id].msg, pend[id].ms).then(pend[id].resolve); return; }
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
      self.pending[id] = { resolve: resolve, msg: msg, ms: timeoutMs, timer: setTimeout(function () { self.fail(); }, timeoutMs || 8000) };
      self.w.postMessage(msg);
    });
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

  function soundToggle(btn) {
    if (!btn) return;
    function show() {
      btn.setAttribute("aria-pressed", Sound.on ? "true" : "false");
      btn.textContent = Sound.on ? "🔊 Sound on" : "🔇 Sound off";
    }
    show();
    btn.addEventListener("click", function () { Sound.set(!Sound.on); show(); if (Sound.on) Sound.play("soft"); });
  }

  // ------------------------------------------------------------------ games
  var playBox = document.querySelector("[data-chess-play]");
  if (playBox && O && O.byId(playBox.getAttribute("data-opponent") || "")) initPlay(playBox);

  function initPlay(box) {
    var opp = O.byId(box.getAttribute("data-opponent"));
    var mode = box.getAttribute("data-mode");
    // The coach is available in practice games (parent setting) but every game starts with it off;
    // the learner can switch it on or off at any time. A game counts as coached if it was ever on.
    var coachAllowed = mode !== "assessment" && box.getAttribute("data-coach") === "1" && !!K;
    var coachOn = false, coachUsed = false;
    var side = box.getAttribute("data-color") === "b" ? "b" : "w", botSide = side === "w" ? "b" : "w";
    var bridge = new Bridge(box.getAttribute("data-play-worker-url"), box.getAttribute("data-worker-url"));
    var q = function (sel) { return box.querySelector(sel); };
    var feed = new Feed(q("[data-feed]"));
    var movesEl = q("[data-moves]"), retryBox = q("[data-retry]"), reviewBox = q("[data-review]");
    var bubble = q("[data-bubble]"), thinkingEl = q("[data-thinking]"), resultBox = q("[data-result]");
    var replayBar = q("[data-replay]"), boardCol = q(".board-col");
    var game = new C.Game(), over = false, mistakes = 0, takebacks = 0, epoch = 0, busy = false, paused = false;
    var commentator = K ? new K.Commentator({ gap: 2 }) : null;
    var gameId = "g" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8), saveBody = null;
    var viewPly = null, lastQuip = -99, lastOffer = -99;
    var reviewOn = false, reviews = {}; // live review: ply (1-based) -> label
    var board = new B.Board(q("[data-board]"), game, { side: side, onMove: learnerMove });
    board.flipped = side === "b";
    board.render(true);

    function ucis() { return game.history.map(function (u) { return u.uci; }); }
    function sans() { return game.history.map(function (u) { return u.san; }); }
    function live() { return viewPly === null; }
    function canMove() { return !over && !busy && !paused && live() && game.turn === side; }

    // Opponent remarks: short, in the speech bubble, and not after every move.
    function say(kind, chance) {
      var lines = opp.quips[kind];
      if (!lines || !lines.length) return;
      var ply = game.history.length;
      if (chance !== undefined && (ply - lastQuip < 4 || Math.random() > chance)) return;
      lastQuip = ply;
      bubble.textContent = pick(lines);
      bubble.classList.remove("pop"); void bubble.offsetWidth; bubble.classList.add("pop");
    }
    function thinking(on) { if (thinkingEl) thinkingEl.hidden = !on; box.classList.toggle("bot-thinking", on); }

    // ----------------------------------------------------------- side panel
    function renderMoves() {
      var rows = O.moveRows(sans(), "w"), cur = live() ? game.history.length : viewPly;
      movesEl.innerHTML = "";
      rows.forEach(function (row) {
        var li = document.createElement("li");
        var no = document.createElement("span"); no.className = "mv-no"; no.textContent = row.no + "."; li.appendChild(no);
        [row.white, row.black].forEach(function (c) {
          if (!c) { var gap = document.createElement("span"); gap.className = "mv-gap"; li.appendChild(gap); return; }
          var b = document.createElement("button");
          var rv = reviews[c.ply];
          b.type = "button"; b.className = "mv" + (c.ply === cur ? " cur" : "") + (rv ? " rv rv-" + rv.key : ""); b.textContent = c.san;
          if (rv) { var tag = document.createElement("span"); tag.className = "mv-tag"; tag.setAttribute("aria-hidden", "true"); tag.textContent = rv.sym; b.appendChild(tag); }
          b.setAttribute("data-ply", c.ply);
          b.setAttribute("aria-label", "Show the position after move " + row.no + (c === row.black ? " for Black" : " for White") + ": " + c.san + (rv ? ", " + rv.text : ""));
          li.appendChild(b);
        });
        movesEl.appendChild(li);
      });
      var curEl = movesEl.querySelector(".mv.cur");
      if (live()) movesEl.scrollTop = movesEl.scrollHeight;
      else if (curEl && curEl.scrollIntoView) curEl.scrollIntoView({ block: "nearest" });
    }
    function renderMaterial() {
      var ms = O.materialSummary(board.game);
      [["me", side], ["opp", botSide]].forEach(function (pair) {
        var el = q('[data-caps="' + pair[0] + '"]'), c = pair[1];
        if (!el) return;
        var taken = ms.capturedBy[c], html = "";
        taken.forEach(function (t) { html += '<span class="cap-pc">' + B.pieceSvg(c === "w" ? t : t.toUpperCase()) + "</span>"; });
        var lead = c === "w" ? ms.diff : -ms.diff;
        el.innerHTML = html + (lead > 0 ? '<span class="cap-diff">+' + lead + "</span>" : "");
        el.setAttribute("aria-label", taken.length ? "Captured: " + taken.map(function (t) { return C.NAMES[t]; }).join(", ") + (lead > 0 ? ", ahead by " + lead : "") : "No captures yet");
      });
    }

    // Read-only replay of earlier positions (clicking a move, or the arrows).
    function showPly(ply) {
      var n = game.history.length;
      if (ply === null || ply >= n) { goLive(); return; }
      ply = Math.max(0, ply);
      var u = ucis(), pos = O.positionAt(C, u, ply);
      if (!pos) return;
      viewPly = ply;
      board.clearEnd(); board.game = pos; board.sel = null; board.clearCoach();
      board.last = ply > 0 ? { from: u[ply - 1].slice(0, 2), to: u[ply - 1].slice(2, 4) } : null;
      board.enabled = false; setBadge(ply); board.render();
      replayBar.hidden = false;
      replayBar.querySelector("[data-replay-text]").textContent = ply === 0 ? "Looking at the starting position." :
        "Looking at move " + Math.ceil(ply / 2) + (ply % 2 ? "" : " (Black)") + ": " + game.history[ply - 1].san + ".";
      renderMoves(); renderMaterial();
    }
    function goLive() {
      viewPly = null;
      board.game = game; board.sel = null;
      var h = game.history[game.history.length - 1];
      board.last = h ? { from: h.uci.slice(0, 2), to: h.uci.slice(2, 4) } : null;
      board.enabled = canMove(); setBadge(game.history.length); board.render();
      replayBar.hidden = true;
      renderMoves(); renderMaterial();
    }

    // ------------------------------------------------------------ live review
    // Optional: labels every move (yours and the opponent's) as it happens: book, brilliant, great, best,
    // excellent, good, inaccuracy, mistake or blunder. Labels come from the same engine check as the coach.
    var reviewBtn = q("[data-review-toggle]"), reviewNow = q("[data-review-now]");
    function setBadge(ply) {
      var rv = reviewOn && ply > 0 ? reviews[ply] : null, u = game.history[ply - 1];
      board.badge = rv && u ? { sq: u.uci.slice(2, 4), key: rv.key, sym: rv.sym, text: rv.text, fresh: rv.fresh } : null;
      if (rv) rv.fresh = false;
    }
    function reviewLine(ply) {
      var rv = reviews[ply], u = game.history[ply - 1];
      if (!reviewNow) return;
      if (!reviewOn || !rv || !u) { reviewNow.hidden = true; return; }
      var who = (ply % 2 === 1) === (side === "w") ? "You" : opp.name;
      reviewNow.className = "review-now rv-" + rv.key;
      reviewNow.textContent = "";
      var sym = document.createElement("span"); sym.className = "rv-sym"; sym.setAttribute("aria-hidden", "true"); sym.textContent = rv.sym;
      var txt = document.createElement("span");
      txt.textContent = who + " played " + u.san + ": " + rv.text + (rv.detail ? (rv.key === "book" ? " (" + rv.detail + ")." : ". " + rv.detail + ".") : ".");
      reviewNow.appendChild(sym); reviewNow.appendChild(txt);
      reviewNow.hidden = false;
    }
    function record(ply, as) {
      var u = game.history[ply - 1];
      if (!u) return;
      var hist = game.history.slice(0, ply).map(function (h) { return h.uci; });
      var rv = O.reviewLabel(as, O.bookName(hist));
      if (!rv) return;
      rv.fresh = true;
      reviews[ply] = rv;
      if (!reviewOn) return;
      if (live() && ply === game.history.length) { setBadge(ply); board.render(); reviewLine(ply); }
      renderMoves();
    }
    // Opponent moves are checked in the background, so the learner never waits for them.
    function reviewBotMove(ply) {
      var u = game.history[ply - 1], myEpoch = epoch;
      if (!reviewOn || !u || reviews[ply]) return;
      var hist = game.history.slice(0, ply).map(function (h) { return h.uci; });
      if (O.bookName(hist)) { record(ply, null); return; }
      bridge.run({ cmd: "assess", moves: hist.slice(0, -1), uci: u.uci, opts: { depth: 3, ms: 500 } }, 6000).then(function (as) {
        if (myEpoch !== epoch || !as) return;
        var now = game.history[ply - 1];
        if (now && now.uci === u.uci) record(ply, as);
      });
    }
    function setReview(on) {
      reviewOn = !!on && mode !== "assessment";
      try { localStorage.setItem("ilp.chess.review", reviewOn ? "1" : "0"); } catch (e) { /* private mode: not remembered */ }
      if (reviewBtn) {
        reviewBtn.setAttribute("aria-pressed", reviewOn ? "true" : "false");
        reviewBtn.textContent = reviewOn ? "🔍 Live review on" : "🔍 Live review off";
      }
      box.classList.toggle("reviewing", reviewOn);
      setBadge(live() ? game.history.length : viewPly);
      board.render(); renderMoves(); reviewLine(game.history.length);
    }
    if (reviewBtn) {
      reviewBtn.addEventListener("click", function () {
        setReview(!reviewOn);
        if (reviewOn) feed.add("🔍 Live review on: every move from now on gets a label, yours and " + opp.name + "'s. The labels come from this site's quick engine, so in tricky positions they can be a little harsh.", "info");
      });
      var savedReview = null;
      try { savedReview = localStorage.getItem("ilp.chess.review"); } catch (e) { /* ignore */ }
      if (savedReview === "1") setReview(true);
    }
    movesEl.addEventListener("click", function (e) {
      var b = e.target.closest(".mv"); if (b) showPly(parseInt(b.getAttribute("data-ply"), 10));
    });
    box.querySelectorAll("[data-nav]").forEach(function (b) {
      b.addEventListener("click", function () {
        var n = game.history.length, cur = live() ? n : viewPly, k = b.getAttribute("data-nav");
        showPly(k === "first" ? 0 : k === "prev" ? cur - 1 : k === "next" ? cur + 1 : null);
      });
    });
    var liveBtn = q("[data-live]");
    if (liveBtn) liveBtn.addEventListener("click", goLive);
    document.addEventListener("keydown", function (e) {
      if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest(".board, input, select, textarea, .promo-pick")) return;
      var n = game.history.length, cur = live() ? n : viewPly;
      if (e.key === "ArrowLeft" && cur > 0) { showPly(cur - 1); e.preventDefault(); }
      else if (e.key === "ArrowRight" && !live()) { showPly(cur + 1); e.preventDefault(); }
    });

    // ---------------------------------------------------------------- clocks
    // Off by default (children play untimed). When on: simple countdown, no increment.
    var clockMin = parseInt(box.getAttribute("data-clock") || "0", 10) || 0;
    var times = { w: clockMin * 60000, b: clockMin * 60000 }, tickAt = 0, ticker = null;
    var clockEls = { me: q("[data-clock-me]"), opp: q("[data-clock-opp]") };
    function fmt(ms) { var s = Math.max(0, Math.ceil(ms / 1000)); return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2); }
    function drawClocks() {
      if (!clockMin) return;
      [["me", side], ["opp", botSide]].forEach(function (p) {
        var el = clockEls[p[0]]; if (!el) return;
        el.hidden = false; el.textContent = fmt(times[p[1]]);
        el.classList.toggle("running", !over && game.turn === p[1]);
        el.classList.toggle("low", times[p[1]] < 30000);
      });
    }
    function tick() {
      var now = Date.now(), dt = now - tickAt; tickAt = now;
      if (over || paused || !game.history.length) return; // clocks start after the first move
      times[game.turn] -= dt;
      if (times[game.turn] <= 0) {
        times[game.turn] = 0; drawClocks();
        var loser = game.turn;
        if (game.history.length) { epoch++; finish({ result: loser === "w" ? "0-1" : "1-0", reason: "time" }); }
        return;
      }
      drawClocks();
    }
    if (clockMin) { tickAt = Date.now(); ticker = setInterval(tick, 250); drawClocks(); }

    // ------------------------------------------------------------ eval bar
    var evalBar = q("[data-evalbar]"), evalFill = q("[data-eval-fill]"), evalBtn = q("[data-eval-toggle]");
    var evalOn = !!evalBar && mode !== "assessment" && store("ilp.chess.evalbar") === "on";
    function showEval(r) {
      if (!evalOn || !r) return;
      var cp = Math.max(-2000, Math.min(2000, r.cp)), white = 50 + 50 * (2 / (1 + Math.exp(-cp / 300)) - 1);
      evalFill.style.height = white.toFixed(1) + "%";
      var txt = r.mate ? "Mate in " + Math.abs(r.mate) + " for " + (r.mate > 0 ? "White" : "Black") :
                (Math.abs(cp) < 30 ? "About equal" : (cp > 0 ? "White" : "Black") + " is better by about " + (Math.abs(cp) / 100).toFixed(1));
      evalBar.setAttribute("title", txt); evalBar.setAttribute("aria-label", "Evaluation: " + txt);
    }
    function refreshEval() {
      if (!evalOn) return;
      var my = epoch;
      bridge.run({ cmd: "eval", moves: ucis() }, 5000).then(function (r) { if (my === epoch) showEval(r); });
    }
    function setEval(on) {
      evalOn = on && !!evalBar;
      if (evalBar) { evalBar.hidden = !evalOn; evalBar.classList.toggle("flip", board.flipped); }
      if (evalBtn) { evalBtn.setAttribute("aria-pressed", evalOn ? "true" : "false"); evalBtn.textContent = evalOn ? "📊 Hide eval bar" : "📊 Eval bar"; }
      if (evalOn) refreshEval();
    }
    if (evalBtn) evalBtn.addEventListener("click", function () { setEval(!evalOn); store("ilp.chess.evalbar", evalOn ? "on" : "off"); });
    setEval(evalOn);

    // ----------------------------------------------------------- game flow
    function showRetry(on) { if (retryBox) retryBox.hidden = !on; paused = on; }

    function finish(st, resigned) {
      over = true; board.enabled = false; busy = false; showRetry(false); thinking(false);
      if (ticker) { clearInterval(ticker); ticker = null; drawClocks(); }
      var result = resigned ? (side === "w" ? "0-1" : "1-0") : st.result;
      var reason = resigned ? "resignation" : st.reason;
      var youWin = (result === "1-0" && side === "w") || (result === "0-1" && side === "b");
      var draw = result === "1/2-1/2";
      feed.add("Game over: " + result + " (" + reason + ")", "info");
      say(draw ? "draw" : youWin ? "lose" : "win");
      if (!live()) goLive();
      endShow(resigned ? "resign" : reason === "checkmate" ? "mate" : draw ? "draw" : "other", youWin, resigned ? side : game.turn, reason);
      if (resultBox) {
        resultBox.hidden = false;
        resultBox.classList.toggle("won", youWin);
        q("[data-result-title]").textContent = draw ? "It's a draw!" : youWin ? "You won!" : opp.name + " won this time";
        q("[data-result-line]").textContent = "“" + bubble.textContent + "” (" + reason + ")";
      }
      saveBody = { id: gameId, bot: opp.id, mode: mode, coached: coachUsed, color: side, result: result, reason: reason,
                   moves: sans(), mistakes: mistakes, takebacks: takebacks };
      post(box.getAttribute("data-save-url"), saveBody)
        .then(function (r) {
          feed.add("Game saved to your record.", "info");
          var un = q("[data-unlock]");
          if (r && r.unlocked && un) { un.hidden = false; un.textContent = "New opponent unlocked: " + r.unlocked.name + " (Level " + r.unlocked.level + ")!"; }
        })
        .catch(function () { feed.add("Couldn't save the game (connection problem). Your play still counts as practice.", "warning"); })
        .then(function () { if (K && game.history.length >= 2) runReview(epoch); });
    }

    // End-of-game moment on the board: checkmate (the beaten king tips over; confetti when you win),
    // resignation (your king lies down, a white flag) and draws (a handshake). Never blocks the board.
    function kingSq(color) {
      var k = color === "w" ? "K" : "k";
      for (var r = 1; r <= 8; r++) for (var f = 0; f < 8; f++) { var s = "abcdefgh"[f] + r; if (game.get(s) === k) return s; }
      return null;
    }
    function endShow(kind, youWin, loser, reason) {
      Sound.play(youWin ? "win" : kind === "draw" ? "end" : "lose");
      var host = q("[data-board]");
      if (!host) return;
      var winner = loser === "w" ? "b" : "w";
      if (kind === "mate" || kind === "resign") setTimeout(function () { if (live()) board.endMarks(kingSq(loser), kingSq(winner)); }, 260);
      var old = host.querySelector(".endshow");
      if (old) old.remove();
      var texts = {
        mate: youWin ? ["♚", "Checkmate!", "You won! Brilliant finish."] : ["♚", "Checkmate", "Good fight. Want a rematch?"],
        resign: ["🏳️", "You resigned", opp.name + " wins this one. Shake it off and try again!"],
        draw: ["🤝", "It's a draw", reason === "stalemate" ? "Stalemate: no legal moves, but no check." : "Nobody could break through."],
        other: [youWin ? "🏆" : "⏱️", youWin ? "You won!" : opp.name + " won", reason === "time" ? "Out of time." : ""]
      }[kind];
      var el = document.createElement("div");
      el.className = "endshow endshow-" + kind + (youWin ? " endshow-win" : "");
      el.setAttribute("aria-hidden", "true");
      if (youWin) {
        var conf = document.createElement("div");
        conf.className = "confetti";
        for (var i = 0; i < 36; i++) conf.appendChild(document.createElement("span"));
        el.appendChild(conf);
      }
      var card = document.createElement("div"); card.className = "endshow-card";
      var ic = document.createElement("span"); ic.className = "endshow-icon"; ic.textContent = texts[0];
      var h = document.createElement("strong"); h.className = "endshow-title"; h.textContent = texts[1];
      var sub = document.createElement("span"); sub.className = "endshow-sub"; sub.textContent = texts[2];
      card.appendChild(ic); card.appendChild(h); if (texts[2]) card.appendChild(sub);
      el.appendChild(card);
      host.appendChild(el);
      setTimeout(function () { el.classList.add("out"); }, 3200);
      setTimeout(function () { el.remove(); }, 3800);
    }

    // Post-game review: the three most important moments, with the engine's better move.
    function runReview(myEpoch) {
      if (!reviewBox) return;
      reviewBox.hidden = false;
      var list = reviewBox.querySelector("[data-review-list]"), status = reviewBox.querySelector("[data-review-status]");
      var backBtn = reviewBox.querySelector("[data-review-back]");
      list.innerHTML = ""; status.textContent = "Looking back at your game…";
      bridge.run({ cmd: "review", moves: ucis(), color: side, opts: { depth: 3, ms: 250, totalMs: 15000 } }, 40000).then(function (rv) {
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
            viewPly = -1; replayBar.hidden = true;
            board.game = pos; board.last = null; board.enabled = false;
            var played = pos.findMove(mo.san);
            markNote(board, mo);
            if (played) board.arrows.push({ from: played.from, to: played.to, kind: "danger" });
            if (mo.cls !== "blunder" && mo.cls !== "mistake" && played) board.arrows = [{ from: played.from, to: played.to, kind: "good" }];
            board.render(); renderMaterial();
            backBtn.hidden = false;
          });
          li.appendChild(document.createTextNode(" "));
          li.appendChild(btn);
          list.appendChild(li);
        });
        backBtn.onclick = function () { board.clearCoach(); goLive(); backBtn.hidden = true; };
        // Record recurring error types on the server (idempotent, same game id).
        if (rv.errors.length && saveBody) {
          post(box.getAttribute("data-save-url"), Object.assign({}, saveBody, { errors: rv.errors.slice(0, 60) })).catch(function () { /* best effort */ });
        }
      });
    }

    function afterMove(m, byLearner) {
      Sound.play(Sound.forMove(m, game));
      if (live()) { board.last = { from: m.from, to: m.to }; setBadge(game.history.length); board.render(); }
      renderMoves(); renderMaterial(); drawClocks();
      var st = game.status();
      if (st.over) { finish(st); return true; }
      if (m.captured) say(byLearner ? "lose_piece" : "capture", 0.45);
      if (st.check && !byLearner) say("check", 0.8);
      return false;
    }

    function botTurn() {
      if (over || game.turn === side) return;
      var myEpoch = epoch, t0 = Date.now(), s = opp.strength;
      busy = true; board.enabled = false; thinking(true);
      if (game.history.length > 6) say("think", 0.12);
      bridge.run({ cmd: "opp", moves: ucis(), opp: opp.id }, s.ms * 3 + 4000).then(function (r) {
        if (myEpoch !== epoch || over) return;
        // A short, natural pause (book moves are instant).
        setTimeout(function () {
          if (myEpoch !== epoch || over) return;
          var made = r && r.uci ? game.move(r.uci) : null;
          if (!made) { var m = O.chooseMove(C, game, opp); made = m ? game.move(m.uci) : null; } // never trust, always validate
          busy = false; thinking(false);
          if (!made) return;
          if (live()) board.clearCoach();
          if (!afterMove(made, false)) { board.enabled = canMove(); if (live()) board.render(); refreshEval(); reviewBotMove(game.history.length); }
        }, Math.max(0, 450 + Math.random() * 250 - (Date.now() - t0)));
      });
    }

    function learnerMove(mv) {
      if (!canMove()) { board.render(); return; }
      var made = game.move(mv);
      if (!made) { board.render(); return; }
      board.clearCoach();
      if (afterMove(made, true)) return;
      // Practice games: every move is checked (for great/brilliant celebrations); the coach only talks when on.
      if (mode === "assessment") { botTurn(); return; }
      var myEpoch = epoch;
      busy = true; board.enabled = false;
      var hist = ucis();
      bridge.run({ cmd: "assess", moves: hist.slice(0, -1), uci: made.uci, opts: { depth: 3, ms: 600 } }, 6000).then(function (as) {
        if (myEpoch !== epoch || over) return;
        busy = false;
        if (as) record(hist.length, as);
        if (as && as.highlight && live()) celebrate(as.highlight, as.played.san);
        var note = as && coachOn ? commentator.next(as) : null; // coach off (or switched off while thinking): stay quiet
        if (note) {
          feed.add("🧑‍🏫 " + note.text, note.kind);
          if (live()) { markNote(board, note); board.render(); }
          if (as.cls === "blunder" || as.cls === "mistake") mistakes++;
          if (as.cls === "blunder") { showRetry(true); return; } // wait: take back or keep going
        }
        botTurn();
      });
    }

    // A short burst in the middle of the board for a great or brilliant move (never in test games).
    function celebrate(kind, san) {
      var host = q("[data-board]");
      if (!host) return;
      var old = host.querySelector(".celebrate");
      if (old) old.remove();
      var el = document.createElement("div");
      el.className = "celebrate celebrate-" + kind;
      el.setAttribute("aria-hidden", "true");
      var burst = document.createElement("div");
      burst.className = "celebrate-burst";
      for (var i = 0; i < 12; i++) burst.appendChild(document.createElement("span"));
      var badge = document.createElement("div");
      badge.className = "celebrate-badge";
      var sym = document.createElement("span");
      sym.className = "celebrate-sym";
      sym.textContent = kind === "brilliant" ? "!!" : "!";
      var word = document.createElement("span");
      word.className = "celebrate-word";
      word.textContent = kind === "brilliant" ? "Brilliant!" : "Great move!";
      badge.appendChild(sym); badge.appendChild(word);
      el.appendChild(burst); el.appendChild(badge);
      host.appendChild(el);
      setTimeout(function () { el.remove(); }, 1700);
      Sound.play(kind === "brilliant" ? "brilliant" : "great");
      feed.add(kind === "brilliant" ? "✨ Brilliant! " + san + " gives up material, and it works."
                                    : "⭐ Great move! " + san + " was the only really good move here.", "good");
    }

    function takeBack() {
      if (over || game.history.length === 0) return;
      if (game.turn === side && game.history.length < 2) return;
      epoch++; busy = false; thinking(false); showRetry(false);
      if (game.turn === side) { game.undo(); game.undo(); } else game.undo();
      takebacks++;
      Object.keys(reviews).forEach(function (k) { if (+k > game.history.length) delete reviews[k]; });
      reviewLine(game.history.length);
      board.clearCoach();
      goLive();
      feed.add("Move taken back. Have another think!", "idea");
      refreshEval();
      if (game.turn !== side) botTurn(); // e.g. Black took back to before the opponent's first move
    }

    function offerDraw() {
      if (over) return;
      var n = game.history.length;
      if (n < 2) { feed.add("Play a few moves first, then you can offer a draw.", "info"); return; }
      if (n - lastOffer < 6) { feed.add("Let's play a few more moves before offering again.", "info"); return; }
      lastOffer = n;
      var e = game.evaluate(), botCp = game.turn === botSide ? e : -e;
      if (botCp <= -150 || (n >= 20 && botCp <= 40)) {
        epoch++; say("draw_yes");
        finish({ result: "1/2-1/2", reason: "agreement" });
      } else { say("draw_no"); feed.add(opp.name + " would like to keep playing.", "info"); }
    }

    // ------------------------------------------------------------- controls
    var flipBtn = q("[data-flip]");
    if (flipBtn) flipBtn.addEventListener("click", function () {
      board.flipped = !board.flipped; board.render();
      boardCol.classList.toggle("flipped", board.flipped !== (side === "b")); // your strip stays nearest your pieces
      if (evalBar) evalBar.classList.toggle("flip", board.flipped);
    });
    var undo = q("[data-undo]");
    if (undo && mode !== "assessment") undo.addEventListener("click", takeBack);
    var retryUndo = q("[data-retry-undo]"), retryGo = q("[data-retry-go]");
    if (retryUndo && mode !== "assessment") retryUndo.addEventListener("click", takeBack);
    if (retryGo) retryGo.addEventListener("click", function () { if (!paused) return; showRetry(false); board.clearCoach(); board.render(); botTurn(); });
    var drawBtn = q("[data-draw]");
    if (drawBtn) drawBtn.addEventListener("click", offerDraw);
    // Resign asks twice, so a mis-tap doesn't end the game.
    var resignBtn = q("[data-resign]"), resignTimer = null, resignText = resignBtn ? resignBtn.textContent : "";
    if (resignBtn) resignBtn.addEventListener("click", function () {
      if (over) return;
      if (!resignBtn.classList.contains("confirm")) {
        resignBtn.classList.add("confirm"); resignBtn.textContent = "Tap again to resign";
        resignTimer = setTimeout(function () { resignBtn.classList.remove("confirm"); resignBtn.textContent = resignText; }, 3500);
        return;
      }
      clearTimeout(resignTimer); resignBtn.classList.remove("confirm"); resignBtn.textContent = resignText;
      epoch++; finish(null, true);
    });
    soundToggle(q("[data-sound]"));

    // ------------------------------------------------------------ coach switch
    var coachBtn = q("[data-coach-toggle]");
    function setCoach(on) {
      coachOn = coachAllowed && on;
      if (coachOn) coachUsed = true;
      if (coachBtn) {
        coachBtn.setAttribute("aria-pressed", coachOn ? "true" : "false");
        coachBtn.textContent = coachOn ? "🧑‍🏫 Coach on" : "🧑‍🏫 Coach off";
      }
      if (!coachOn) board.clearCoach();
    }
    if (coachBtn) coachBtn.addEventListener("click", function () {
      if (over) return;
      setCoach(!coachOn);
      if (coachOn) { if (commentator) commentator.reset(); feed.add("🧑‍🏫 Coach on. I'll speak up only at important moments.", "idea"); }
      else feed.add("Coach off. You're on your own!", "info");
    });

    // ---------------------------------------------------------------- start
    if (commentator) commentator.reset();
    bubble.textContent = opp.greeting;
    renderMoves(); renderMaterial();
    if (mode === "assessment") feed.add("Test game: the coach stays quiet. Show what you can do!", "info");
    else if (coachAllowed) feed.add("The coach is off. Tap 🧑‍🏫 Coach if you want tips at important moments.", "info");
    setTimeout(function () { if (!game.history.length) say("start"); }, 1800);
    if (game.turn !== side) botTurn();
  }

  // ---------------------------------------------------------------- puzzles
  var puzBox = document.querySelector("[data-chess-puzzle]");
  if (puzBox) {
    var data = JSON.parse(document.getElementById("puzzle-data").textContent);
    var pfeed = new Feed(puzBox.querySelector("[data-feed]"));
    var pgame, tries = 0, usedHint = false, done = false;
    soundToggle(puzBox.querySelector("[data-sound]"));
    try { pgame = new C.Game(data.fen); } catch (e) { pgame = null; }
    if (!pgame || pgame.illegal) {
      pfeed.add("This puzzle position needs fixing by the content team. Please try another puzzle.", "warning");
      puzBox.querySelector("[data-next]").hidden = false;
      return;
    }
    var review = puzBox.getAttribute("data-review") === "1";
    var pboard = new B.Board(puzBox.querySelector("[data-board]"), pgame, { side: pgame.turn, onMove: onMove });
    pboard.flipped = pgame.turn === "b"; pboard.render(true);
    function onMove(mv) {
      if (done) return;
      var made = pgame.move(mv);
      if (!made) { pboard.render(); return; }
      Sound.play(Sound.forMove(made, pgame));
      pboard.last = { from: made.from, to: made.to }; pboard.enabled = false; pboard.render();
      post(puzBox.getAttribute("data-check-url"), { move: made.uci, hint: usedHint, review: review, try: tries })
        .then(function (r) {
          tries++;
          if (r.correct) {
            pfeed.add("✅ " + made.san + ": correct! " + (r.explain || ""), "good");
            Sound.play("end");
            done = true; puzBox.querySelector("[data-next]").hidden = false;
          } else if (r.final) {
            pfeed.add("The answer was " + r.solution.join(" or ") + ". " + (r.explain || ""), "idea");
            done = true; puzBox.querySelector("[data-next]").hidden = false;
          } else {
            pfeed.add("🔎 " + made.san + " isn't it. Try again!", "mistake");
            setTimeout(function () { pgame.undo(); pboard.last = null; pboard.enabled = true; pboard.render(); }, 700);
          }
        })
        .catch(function () { pfeed.add("Connection problem: your answer wasn't checked. Please try again.", "warning"); pgame.undo(); pboard.last = null; pboard.enabled = true; pboard.render(); });
    }
    var hintBtn = puzBox.querySelector("[data-hint]");
    if (hintBtn) hintBtn.addEventListener("click", function () { if (!done && data.hint) { usedHint = true; pfeed.add("💡 " + data.hint, "idea"); } });
    puzBox.querySelector("[data-reset]").addEventListener("click", function () {
      if (done) return;
      pgame = new C.Game(data.fen); pboard.game = pgame; pboard.last = null; pboard.sel = null; pboard.enabled = true; pboard.render();
    });
  }
})();

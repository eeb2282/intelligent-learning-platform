/*
 * ILP Chess coach: move assessment, grounded explanations, rate-limited
 * commentary and post-game review. Depends on ILPChess (chess-engine.js).
 *
 * Grounding rule (Charter §14): every sentence states a fact that was checked
 * with the rules engine or a search result:
 *  - "can be taken for free": the opponent's best reply captures that piece and
 *    the square has no defender after your move;
 *  - "checkmate": playing the named move gives checkmate (verified by the rules);
 *  - "wins / loses material": the material count changes by at least two pawns
 *    along the engine's principal variation;
 *  - "fork": after the reply, the moved piece attacks both named pieces.
 * Each explanation also carries machine-checkable `facts` (used by tests).
 * Coaching is for practice games only; the UI never calls it in a test game.
 */
(function (root) {
  "use strict";
  var C = root.ILPChess || (typeof require === "function" ? require("./chess-engine.js") : null);
  var VALUE = C.VALUE, NAMES = C.NAMES, MATE = C.MATE;
  var SIG = 200; // two pawns: threshold for "wins/loses material" and blunders

  function oppName(color) { return color === "w" ? "Black" : "White"; }
  function a(piece) { return /^[aeiou]/.test(NAMES[piece]) ? "an " + NAMES[piece] : "a " + NAMES[piece]; }
  function sideMat(game, color) { var m = game.material(); return color === "w" ? m : -m; }

  // Material change for `color` after playing a list of UCI moves (stops at an illegal one).
  function pvMaterial(game, pv, color) {
    var g = game.clone(), start = sideMat(g, color);
    for (var i = 0; i < pv.length; i++) if (!g.move(pv[i])) break;
    return sideMat(g, color) - start;
  }

  // Pieces of `color` (not kings) that are attacked and either undefended or
  // attacked by something cheaper. Pure rules facts (pins ignored).
  function hanging(game, color) {
    var out = [], other = color === "w" ? "b" : "w";
    for (var i = 0; i < 128; i++) {
      if (i & 0x88) { i += 7; continue; }
      var p = game.board[i];
      if (!p || (p === p.toUpperCase() ? "w" : "b") !== color || p.toLowerCase() === "k") continue;
      var att = game.attackers(i, other);
      if (!att.length) continue;
      var def = game.attackers(i, color);
      var cheapest = Math.min.apply(null, att.map(function (x) { return VALUE[x.piece.toLowerCase()] || 10000; }));
      if (!def.length || cheapest < VALUE[p.toLowerCase()]) out.push({ square: C.name(i), piece: p.toLowerCase() });
    }
    return out;
  }

  /*
   * Celebration label for a learner's best move, from the search only (never a guess):
   *  "brilliant": the best move puts a knight, bishop, rook or queen where it can be won (undefended, or attacked by a
   *               cheaper piece), worth at least two pawns more than anything it captures, and the search line still
   *               does not lose material (or it forces mate). A real sacrifice that works.
   *  "great":     the only good move: every other move is at least two pawns worse, alternatives were not already
   *               fine, and it is not a simple recapture, a reply to check, or a move in an already won position.
   * Returns null otherwise.
   */
  function highlight(before, after, list, bestE, playedE, mover, opp, playedMate, dPlayed) {
    var pm = playedE.move;
    if (pm.uci !== bestE.move.uci) return null;
    var t = pm.promotion ? "p" : pm.piece;
    if (t && t !== "p" && t !== "k" && bestE.score > -300) {
      var to = C.sq(pm.to), att = after.attackers(to, opp);
      if (att.length) {
        var def = after.attackers(to, mover);
        var cheapest = Math.min.apply(null, att.map(function (x) { return VALUE[x.piece.toLowerCase()] || 10000; }));
        var givenUp = VALUE[t] - (pm.captured ? VALUE[pm.captured] : 0);
        if ((!def.length || cheapest < VALUE[t]) && givenUp >= SIG && (dPlayed >= -50 || playedMate > 0)) return "brilliant";
      }
    }
    if (list.length < 2 || before.inCheck() || bestE.score >= 600 || bestE.score < -300) return null;
    var last = before.history && before.history[before.history.length - 1];
    if (pm.captured && last && last.captured && last.uci && last.uci.slice(2, 4) === pm.to) return null; // recapture
    if (pm.captured && !before.attackers(C.sq(pm.to), opp).length) return null; // taking a free piece is "nice", not "great"
    var second = list[1].score;
    if (bestE.score - second >= SIG && second < 100) return "great";
    return null;
  }

  function slim(m) { return m ? { san: m.san, uci: m.uci, from: m.from, to: m.to } : null; }

  /*
   * Assess the move `played` (UCI string or move object) in position `before`.
   * Returns {cls, loss, best, played, error, why, positive, critical}:
   *  cls: forced | best | good | mistake | blunder
   *  error: null or a recurring-error code (hanging_piece, missed_mate,
   *         allowed_mate, missed_win, allowed_fork, lost_material, stalemate)
   *  why: {text, arrow:{from,to}|null, danger:[squares], good:[squares], facts}
   */
  function assess(before, played, opts) {
    opts = opts || {};
    var uci = typeof played === "string" ? played : played.uci;
    var mover = before.turn, opp = mover === "w" ? "b" : "w";
    var res = C.analyse(before, { depth: opts.depth || 3, ms: opts.ms || 700, nodes: opts.nodes || 250000 });
    var list = res.moves;
    var bestE = list[0], playedE = list.find(function (x) { return x.move.uci === uci; });
    if (!bestE || !playedE) return null;
    var after = before.clone(); after.move(uci);
    var out = { cls: "good", loss: Math.max(0, bestE.score - playedE.score), best: slim(bestE.move), played: slim(playedE.move),
                bestScore: bestE.score, score: playedE.score, error: null, why: null, positive: false, critical: false, depth: res.depth };
    if (list.length === 1) { out.cls = "forced"; return out; }
    var bestMate = C.mateIn(bestE.score), playedMate = C.mateIn(playedE.score);
    var dBest = pvMaterial(before, bestE.pv, mover), dPlayed = pvMaterial(before, playedE.pv, mover);
    var reply = playedE.pv.length > 1 ? after.findMove(playedE.pv[1]) : null;
    var bestArrow = { from: bestE.move.from, to: bestE.move.to };
    var isBest = uci === bestE.move.uci || out.loss <= 10;
    var st = after.status();

    if (st.over && st.reason === "checkmate") { out.cls = "best"; out.positive = true; return out; }

    // 1. Stalemate when winning.
    if (st.over && st.reason === "stalemate" && bestE.score >= 300) {
      out.cls = "blunder"; out.error = "stalemate"; out.critical = true;
      out.why = { text: "Oh no, stalemate! " + oppName(mover) + "'s king has no safe move but is not in check, so it's a draw. " +
                  bestE.move.san + " kept the win.", arrow: bestArrow, danger: [], good: [bestE.move.to], facts: { type: "stalemate", better: bestE.move.uci } };
      return out;
    }
    // 2. Missed checkmate.
    if (bestMate > 0 && !(playedMate > 0)) {
      out.cls = "blunder"; out.error = "missed_mate"; out.critical = true;
      out.why = { text: bestMate === 1 ? "You missed " + bestE.move.san + ", checkmate!"
                                       : "You had a forced checkmate in " + bestMate + ", starting with " + bestE.move.san + ".",
                  arrow: bestArrow, danger: [], good: [bestE.move.to], facts: { type: "missed_mate", better: bestE.move.uci, mateIn: bestMate } };
      return out;
    }
    // 3. Allowed checkmate.
    if (playedMate < 0 && !(bestMate < 0)) {
      out.cls = "blunder"; out.error = "allowed_mate"; out.critical = true;
      var rs = reply ? reply.san : "";
      out.why = { text: (playedMate === -1 ? "Watch out: now " + oppName(mover) + " can play " + rs + ", checkmate."
                                           : "Watch out: this lets " + oppName(mover) + " force checkmate, starting with " + rs + ".") +
                  " " + bestE.move.san + " was safer.",
                  arrow: bestArrow, danger: reply ? [reply.from, reply.to] : [], good: [bestE.move.to],
                  facts: { type: "allowed_mate", reply: reply && reply.uci, mateIn: -playedMate, better: bestE.move.uci } };
      return out;
    }
    if (bestMate > 0 && playedMate > 0) { out.cls = playedMate <= bestMate + 1 ? "best" : "good"; return out; }

    var matLoss = dBest - dPlayed;
    if (isBest) out.cls = "best";
    else if (out.loss >= SIG && matLoss >= SIG) out.cls = "blunder";
    else if (out.loss >= 120) out.cls = "mistake";
    else out.cls = "good";
    if (out.cls === "best") out.highlight = highlight(before, after, list, bestE, playedE, mover, opp, playedMate, dPlayed);

    if (out.cls === "blunder" || out.cls === "mistake") {
      out.critical = out.cls === "blunder";
      if (dPlayed <= -SIG && reply) {
        // The opponent wins material after this move: name how.
        var capSq = reply.to, capPiece = reply.captured;
        if (reply.flags === "e") capSq = reply.to[0] + reply.from[1];
        var why = null;
        if (capPiece) {
          var defenders = after.attackers(C.sq(capSq), mover).length;
          var attacker = reply.piece;
          if (defenders === 0) {
            why = { code: "hanging_piece", text: "Your " + NAMES[capPiece] + " on " + capSq + " can be taken for free by the " + NAMES[attacker] + " on " + reply.from + ".",
                    facts: { type: "free_piece", square: capSq, piece: capPiece, attacker: reply.from, reply: reply.uci } };
          } else if (VALUE[attacker] < VALUE[capPiece]) {
            why = { code: "hanging_piece", text: "Your " + NAMES[capPiece] + " on " + capSq + " can be taken by the " + NAMES[attacker] + " on " + reply.from +
                    ", and " + a(attacker) + " is worth less than " + a(capPiece) + ".",
                    facts: { type: "cheaper_attacker", square: capSq, piece: capPiece, attacker: reply.from, reply: reply.uci } };
          }
        } else {
          var g2 = after.clone(); g2.move(reply.uci);
          var hit = [];
          for (var i = 0; i < 128; i++) {
            if (i & 0x88) { i += 7; continue; }
            var p = g2.board[i];
            if (!p || (p === p.toUpperCase() ? "w" : "b") !== mover) continue;
            var t = p.toLowerCase();
            if (t !== "k" && VALUE[t] <= VALUE[reply.piece] && g2.attackers(i, mover).length) continue;
            if (g2.attackers(i, opp).some(function (x) { return C.name(x.square) === reply.to; })) hit.push({ square: C.name(i), piece: t });
          }
          if (hit.length >= 2) {
            hit.sort(function (x, y) { return (y.piece === "k" ? 10000 : VALUE[y.piece]) - (x.piece === "k" ? 10000 : VALUE[x.piece]); });
            why = { code: "allowed_fork", text: oppName(mover) + " can play " + reply.san + ", attacking your " + NAMES[hit[0].piece] + " and your " +
                    NAMES[hit[1].piece] + " at the same time (a fork).",
                    facts: { type: "fork", reply: reply.uci, targets: [hit[0].square, hit[1].square] } };
          }
        }
        if (!why) why = { code: "lost_material", text: oppName(mover) + " can answer " + reply.san + " and win material.",
                          facts: { type: "loses_material", reply: reply.uci, material: dPlayed } };
        out.error = why.code;
        out.why = { text: why.text + " Better was " + bestE.move.san + ".", arrow: bestArrow, danger: [reply.from, capSq], good: [bestE.move.to],
                    facts: Object.assign(why.facts, { better: bestE.move.uci }) };
      } else if (dBest >= SIG && dPlayed < SIG) {
        var bm = bestE.move, free = bm.captured && before.attackers(C.sq(bm.to), opp).length === 0;
        out.error = "missed_win";
        out.why = { text: free ? "You could have taken the " + NAMES[bm.captured] + " on " + bm.to + " for free with " + bm.san + "."
                               : bm.san + " would have won material.",
                    arrow: bestArrow, danger: [], good: [bm.to], facts: { type: free ? "missed_free_piece" : "missed_material", better: bm.uci, material: dBest } };
      } else {
        // No concrete material reason: say only what the search shows.
        out.why = { text: bestE.move.san + " was stronger here.", arrow: bestArrow, danger: [], good: [bestE.move.to], minor: out.cls !== "blunder",
                    facts: { type: "stronger", better: bestE.move.uci } };
      }
      return out;
    }

    // Good or best moves: praise only concrete achievements.
    out.positive = true;
    var pm = playedE.move;
    if (dPlayed >= SIG && out.cls === "best") {
      var wasFree = pm.captured && before.attackers(C.sq(pm.to), opp).length === 0;
      out.why = { text: wasFree ? "Nice! You won a free " + NAMES[pm.captured] + "." : "Great find! " + pm.san + " wins material.",
                  arrow: null, danger: [], good: [pm.to], facts: { type: wasFree ? "won_free_piece" : "wins_material", material: dPlayed } };
      return out;
    }
    var hb = hanging(before, mover).filter(function (h) { return VALUE[h.piece] >= 300; });
    var ha = hanging(after, mover);
    for (var k = 0; k < hb.length; k++) {
      var h = hb[k];
      if (pm.from === h.square && !ha.some(function (x) { return x.square === pm.to; })) {
        out.why = { text: "Good: you moved your " + NAMES[h.piece] + " out of danger.", arrow: null, danger: [], good: [pm.to],
                    facts: { type: "escaped", from: h.square, to: pm.to } };
        return out;
      }
      if (pm.from !== h.square && after.get(h.square) && !ha.some(function (x) { return x.square === h.square; })) {
        var defends = after.attackers(C.sq(h.square), mover).some(function (x) { return C.name(x.square) === pm.to; });
        out.why = { text: defends ? "That move defends your " + NAMES[h.piece] + " on " + h.square + "."
                                  : "That move blocks the attack on your " + NAMES[h.piece] + " on " + h.square + ".",
                    arrow: null, danger: [], good: [h.square, pm.to], facts: { type: defends ? "defends" : "blocks", square: h.square } };
        return out;
      }
    }
    if (after.inCheck()) {
      out.why = { text: "Check! Your " + NAMES[pm.piece] + " attacks the king.", arrow: null, danger: [], good: [pm.to], minor: true, facts: { type: "check" } };
      return out;
    }
    if (pm.flags === "k" || pm.flags === "q") {
      out.why = { text: "Castling: your king is safer and your rook can join in.", arrow: null, danger: [], good: [pm.to], minor: true, facts: { type: "castle" } };
    }
    return out;
  }

  /*
   * Rate limiting: at most one short comment per move; blunders always get one;
   * mistakes and praise only after `gap` quiet moves; minor notes need 2*gap.
   */
  function Commentator(opts) { opts = opts || {}; this.gap = opts.gap === undefined ? 2 : opts.gap; this.quiet = 99; }
  Commentator.prototype.next = function (as) {
    this.quiet++;
    if (!as || !as.why) return null;
    var need = as.critical ? 0 : as.why.minor ? 2 * this.gap : this.gap;
    if (this.quiet <= need) return null;
    this.quiet = 0;
    return { kind: as.cls === "blunder" ? "mistake" : as.cls === "mistake" ? "warning" : "good", text: as.why.text, arrow: as.why.arrow,
             danger: as.why.danger, good: as.why.good, retry: as.cls === "blunder" || as.cls === "mistake" };
  };
  Commentator.prototype.reset = function () { this.quiet = 99; };

  /*
   * Post-game review. ucis: the game's moves from startFen; color: the learner's side.
   * Returns {moments: up to 3 (by importance, shown in game order), errors: [{ply, code, san}], assessed}.
   * opts.ms: budget per move; opts.totalMs: overall budget (later moves are skipped).
   */
  function review(startFen, ucis, color, opts) {
    opts = opts || {};
    var g = new C.Game(startFen), rows = [], t0 = Date.now(), total = opts.totalMs || 20000;
    for (var ply = 0; ply < ucis.length; ply++) {
      if (g.turn === color && Date.now() - t0 < total) {
        var as = assess(g, ucis[ply], { depth: opts.depth || 3, ms: opts.ms || 300, nodes: opts.nodes || 120000 });
        if (as) rows.push({ ply: ply, moveNo: g.full, fen: g.fen(), as: as });
      }
      if (!g.move(ucis[ply])) break;
    }
    function weight(r) {
      var x = r.as;
      if (x.error === "missed_mate" || x.error === "allowed_mate" || x.error === "stalemate") return 100000;
      if (x.cls !== "blunder" && x.cls !== "mistake") return 0;
      var w = x.loss;
      if ((x.bestScore > 800 && x.score > 500) || x.bestScore < -800) w = w / 4; // game already decided
      return w;
    }
    var bad = rows.filter(function (r) { return weight(r) > 0 && r.as.why; }).sort(function (p, q) { return weight(q) - weight(p); });
    var picked = bad.slice(0, 3);
    if (picked.length < 3) {
      var good = rows.filter(function (r) { return r.as.positive && r.as.why && !r.as.why.minor; });
      picked = picked.concat(good.slice(0, 3 - picked.length));
    }
    picked.sort(function (p, q) { return p.ply - q.ply; });
    var moments = picked.map(function (r) {
      var x = r.as;
      return { ply: r.ply, moveNo: r.moveNo, fen: r.fen, san: x.played.san, cls: x.cls, text: x.why.text,
               better: x.positive ? null : x.best, arrow: x.why.arrow, danger: x.why.danger, good: x.why.good };
    });
    var errors = rows.filter(function (r) { return r.as.error; }).map(function (r) { return { ply: r.ply, code: r.as.error, san: r.as.played.san }; });
    return { moments: moments, errors: errors, assessed: rows.length };
  }

  var api = { assess: assess, review: review, Commentator: Commentator, hanging: hanging, pvMaterial: pvMaterial };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.ILPCoach = api;
})(typeof self !== "undefined" ? self : this);

/*
 * ILP chess worker: runs bot moves, coaching and game review off the main
 * thread so the board never freezes. Same-origin static file (CSP script-src 'self').
 * Messages in:  {id, cmd: "bot"|"assess"|"review", fen, moves: [uci...], bot, uci, color, opts}
 * Messages out: {id, ok: true, result} or {id, ok: false, error}
 */
/* global importScripts, ILPChess, ILPCoach */
(function () {
  "use strict";
  var v = (self.location && self.location.search) || "";
  importScripts("chess-engine.js" + v, "chess-coach.js" + v);

  function replay(fen, moves) {
    var g = new ILPChess.Game(fen || ILPChess.START);
    (moves || []).forEach(function (u) { if (!g.move(u)) throw new Error("illegal move in history: " + u); });
    return g;
  }

  self.onmessage = function (e) {
    var d = e.data || {}, result;
    try {
      if (d.cmd === "bot") {
        var bot = ILPChess.BOTS.find(function (b) { return b.id === d.bot; }) || ILPChess.BOTS[0];
        var m = ILPChess.chooseBotMove(replay(d.fen, d.moves), bot);
        result = m ? m.uci : null;
      } else if (d.cmd === "assess") {
        result = ILPCoach.assess(replay(d.fen, d.moves), d.uci, d.opts || {});
      } else if (d.cmd === "review") {
        result = ILPCoach.review(d.fen || ILPChess.START, d.moves || [], d.color, d.opts || {});
      } else throw new Error("unknown command");
      self.postMessage({ id: d.id, ok: true, result: result });
    } catch (err) {
      self.postMessage({ id: d.id, ok: false, error: String(err && err.message || err) });
    }
  };
})();

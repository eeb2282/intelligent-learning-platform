/*
 * ILP game-page worker. Loads the standard chess worker (bot / assess / review
 * commands, unchanged) and adds two commands for the opponent roster:
 *   {id, cmd: "opp",  moves: [uci...], opp: "<roster id>"} -> {uci, book}
 *   {id, cmd: "eval", moves: [uci...]}                     -> {cp (White's view), mate}
 * Same-origin static file (CSP script-src 'self'); history is replayed and
 * validated, never trusted.
 */
/* global importScripts, ILPChess, ILPOpponents */
(function () {
  "use strict";
  var v = (self.location && self.location.search) || "";
  importScripts("chess-worker.js" + v, "chess-opponents.js" + v);
  var base = self.onmessage;

  function replay(moves) {
    var g = new ILPChess.Game();
    (moves || []).forEach(function (u) { if (!g.move(u)) throw new Error("illegal move in history: " + u); });
    return g;
  }

  self.onmessage = function (e) {
    var d = e.data || {};
    if (d.cmd !== "opp" && d.cmd !== "eval") return base.call(self, e);
    try {
      var g = replay(d.moves), result;
      if (d.cmd === "opp") {
        var opp = ILPOpponents.byId(d.opp);
        if (!opp) throw new Error("unknown opponent");
        result = ILPOpponents.chooseMove(ILPChess, g, opp);
      } else {
        var st = g.status();
        if (st.over) result = { cp: st.result === "1-0" ? 10000 : st.result === "0-1" ? -10000 : 0, mate: 0, over: true };
        else {
          var res = ILPChess.analyse(g, { depth: 3, ms: 250, nodes: 60000 });
          var s = res.moves.length ? res.moves[0].score : 0;
          var sign = g.turn === "w" ? 1 : -1;
          result = { cp: sign * s, mate: sign * ILPChess.mateIn(s) };
        }
      }
      self.postMessage({ id: d.id, ok: true, result: result });
    } catch (err) {
      self.postMessage({ id: d.id, ok: false, error: String(err && err.message || err) });
    }
  };
})();

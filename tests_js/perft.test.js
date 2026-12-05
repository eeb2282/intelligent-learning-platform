const C = require("../static/js/chess-engine.js");
const assert = require("assert");
// Standard perft reference counts (chessprogramming.org perft results).
const cases = [
  [C.START, [20, 400, 8902, 197281]],
  ["r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", [48, 2039, 97862]],      // Kiwipete
  ["8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", [14, 191, 2812, 43238]],                              // position 3
  ["r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", [6, 264, 9467]],             // position 4
  ["rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", [44, 1486, 62379]],                  // position 5
];
let t = Date.now();
for (const [fen, counts] of cases) {
  const g = new C.Game(fen);
  counts.forEach((n, i) => {
    const got = g.perft(i + 1);
    assert.strictEqual(got, n, `perft ${i + 1} of ${fen}: got ${got}, want ${n}`);
  });
  assert.strictEqual(g.fen().split(" ").slice(0, 4).join(" "), fen.split(" ").slice(0, 4).join(" "), "board restored after perft");
}
console.log("perft OK in", Date.now() - t, "ms");

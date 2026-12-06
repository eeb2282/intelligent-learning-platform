// Extended perft suite: standard positions 2-6 (chessprogramming.org "Perft Results") and
// edge-case positions (Martin Sedlak test suite): en passant pins, castling into/through
// check, castling giving check, promotions (incl. under-promotion and out of check),
// discovered check, stalemate and checkmate at the leaves.
const C = require("../static/js/chess-engine.js");
const assert = require("assert");
const cases = [
["r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10",3,89890],
["r2q1rk1/pP1p2pp/Q4n2/bbp1p3/Np6/1B3NBn/pPPP1PPP/R3K2R b KQ - 0 1",3,9467],
["8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",5,674624],
["r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",4,4085603],
["3k4/3p4/8/K1P4r/8/8/8/8 b - - 0 1",6,1134888],
["8/8/4k3/8/2p5/8/B2P2K1/8 w - - 0 1",6,1015133],
["8/8/1k6/2b5/2pP4/8/5K2/8 b - d3 0 1",6,1440467],
["5k2/8/8/8/8/8/8/4K2R w K - 0 1",6,661072],
["3k4/8/8/8/8/8/8/R3K3 w Q - 0 1",6,803711],
["r3k2r/1b4bq/8/8/8/8/7B/R3K2R w KQkq - 0 1",4,1274206],
["r3k2r/8/3Q4/8/8/5q2/8/R3K2R b KQkq - 0 1",4,1720476],
["2K2r2/4P3/8/8/8/8/8/3k4 w - - 0 1",6,3821001],
["8/8/1P2K3/8/2n5/1q6/8/5k2 b - - 0 1",5,1004658],
["4k3/1P6/8/8/8/8/K7/8 w - - 0 1",6,217342],
["8/P1k5/K7/8/8/8/8/8 w - - 0 1",6,92683],
["K1k5/8/P7/8/8/8/8/8 w - - 0 1",6,2217],
["8/k1P5/8/1K6/8/8/8/8 w - - 0 1",7,567584],
["8/8/2k5/5q2/5n2/8/5K2/8 b - - 0 1",4,23527],
];
const t0 = Date.now();
for (const [fen, depth, want] of cases) {
  const g = new C.Game(fen);
  const before = g.fen(), h = g.hash();
  const got = g.perft(depth);
  assert.strictEqual(got, want, `perft ${depth} of ${fen}: got ${got}, want ${want}`);
  assert.strictEqual(g.fen(), before, "position restored after perft");
  assert.strictEqual(g.hash(), h, "hash restored after perft");
}
console.log("perft suite OK:", cases.length, "positions in", Date.now() - t0, "ms");

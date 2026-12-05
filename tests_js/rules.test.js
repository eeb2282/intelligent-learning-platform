const C = require("../static/js/chess-engine.js");
const assert = require("assert");
let n = 0; function t(name, fn) { fn(); n++; }

t("fool's mate is checkmate", () => {
  const g = new C.Game(); ["f2f3", "e7e5", "g2g4", "d8h4"].forEach(m => assert(g.move(m), m));
  assert(g.isCheckmate()); assert.deepStrictEqual(g.status(), { over: true, result: "0-1", reason: "checkmate" });
});
t("stalemate", () => { const g = new C.Game("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"); assert(g.isStalemate()); assert.strictEqual(g.status().result, "1/2-1/2"); });
t("insufficient material", () => {
  assert(new C.Game("8/8/8/4k3/8/8/8/4K3 w - - 0 1").insufficientMaterial());
  assert(new C.Game("8/8/8/4k3/8/8/8/3NK3 w - - 0 1").insufficientMaterial());
  assert(!new C.Game("8/8/8/4k3/8/8/8/3RK3 w - - 0 1").insufficientMaterial());
});
t("threefold repetition", () => {
  const g = new C.Game();
  for (let i = 0; i < 2; i++) ["g1f3", "g8f6", "f3g1", "f6g8"].forEach(m => g.move(m));
  assert(g.isThreefold()); assert.strictEqual(g.status().reason, "threefold repetition");
});
t("fifty-move rule", () => { assert.strictEqual(new C.Game("8/8/8/4k3/8/8/8/R3K3 w - - 100 80").status().reason, "fifty-move rule"); });
t("cannot castle through check", () => {
  const g = new C.Game("4k3/8/8/8/8/8/5r2/4K2R w K - 0 1");
  assert(!g.moves({ square: "e1" }).some(m => m.flags === "k"));
});
t("cannot castle out of check", () => {
  const g = new C.Game("4k3/4r3/8/8/8/8/8/4K2R w K - 0 1");
  assert(!g.moves().some(m => m.flags === "k"));
});
t("castling rights lost after rook moves", () => {
  const g = new C.Game("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"); g.move("h1h2"); g.move("a8a7"); g.move("h2h1"); g.move("a7a8");
  assert(!g.moves({ square: "e1" }).some(m => m.flags === "k"));
  assert(g.moves({ square: "e1" }).some(m => m.flags === "q"));
});
t("en passant only immediately", () => {
  const g = new C.Game("4k3/3p4/8/4P3/8/8/8/4K3 b - - 0 1"); g.move("d7d5");
  assert(g.moves().some(m => m.flags === "e"));
  g.move("e1d1"); g.move("e8d8");
  assert(!g.moves().some(m => m.flags === "e"));
});
t("promotion choices and SAN", () => {
  const g = new C.Game("8/4P3/8/8/8/8/8/k6K w - - 0 1");
  const promos = g.moves().filter(m => m.promotion).map(m => m.san).sort();
  assert.deepStrictEqual(promos, ["e8=B", "e8=N", "e8=Q", "e8=R"]);
  g.move({ from: "e7", to: "e8", promotion: "n" }); assert.strictEqual(g.get("e8"), "N");
});
t("SAN disambiguation", () => {
  const g = new C.Game("4k3/8/8/8/8/8/4K3/R6R w - - 0 1");
  assert(g.moves().some(m => m.san === "Rad1")); assert(g.moves().some(m => m.san === "Rhd1"));
  const h = new C.Game("4k3/8/R7/8/8/8/4K3/R7 w - - 0 1");
  assert(h.moves().some(m => m.san === "R1a3")); assert(h.moves().some(m => m.san === "R6a3"));
});
t("illegal moves rejected", () => {
  const g = new C.Game(); assert.strictEqual(g.move("e2e5"), null); assert.strictEqual(g.move("Ke2"), null); assert.strictEqual(g.move({ from: "e1", to: "e2" }), null);
});
t("pinned piece cannot move", () => {
  const g = new C.Game("4k3/4r3/8/8/8/8/4N3/4K3 w - - 0 1"); assert.strictEqual(g.moves({ square: "e2" }).length, 0);
});
t("undo restores position", () => {
  const g = new C.Game(); const f = g.fen(); g.move("e2e4"); g.move("e7e5"); g.undo(); g.undo(); assert.strictEqual(g.fen(), f);
});
t("bad FEN rejected", () => { assert.throws(() => new C.Game("8/8/8 w - - 0 1")); assert.throws(() => new C.Game("8/8/8/8/8/8/8/8 w - - 0 1")); });
t("engine finds mate in one", () => {
  const r = C.analyse(new C.Game("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1"), { depth: 2 });
  assert.strictEqual(r.moves[0].move.san, "Ra8#");
});
t("engine takes a free queen", () => {
  assert.strictEqual(C.analyse(new C.Game("4k3/8/8/3q4/8/8/3R4/4K3 w - - 0 1"), { depth: 2 }).moves[0].move.san, "Rxd5");
});
t("every bot plays only legal moves through a game", () => {
  let seed = 7; const rng = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (const bot of C.BOTS) {
    const g = new C.Game();
    for (let ply = 0; ply < 16 && !g.status().over; ply++) {
      const m = C.chooseBotMove(g, Object.assign({}, bot, { depth: Math.min(bot.depth, 2) }), rng);
      assert(m && g.move(m.uci), bot.id + " illegal move");
    }
    assert(bot.quips.start.length && bot.quips.win.length && bot.quips.lose.length);
  }
});
t("bots differ: level 4 never blunders a queen that level 1 might", () => {
  const nova = C.BOTS.find(b => b.id === "nova");
  const g = new C.Game("4k3/8/8/3q4/8/8/3R4/4K3 w - - 0 1");
  assert.strictEqual(C.chooseBotMove(g, Object.assign({}, nova, { depth: 2 })).san, "Rxd5");
});
t("coach flags a blunder with the engine's refutation and praises a good move", () => {
  const g = new C.Game("4k3/8/8/3q4/8/8/3R4/4K3 w - - 0 1");
  const bad = g.moves().find(m => m.uci === "d2h2");
  const notes = C.coachMove(g, bad);
  assert(notes.some(n => n.kind === "mistake" || n.kind === "missed"), JSON.stringify(notes));
  const good = g.moves().find(m => m.uci === "d2d5");
  const n2 = C.coachMove(g, good);
  assert(n2.some(n => n.kind === "good"), JSON.stringify(n2));
});
t("coach detects a missed mate", () => {
  const g = new C.Game("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1");
  const notes = C.coachMove(g, g.moves().find(m => m.uci === "a1b1"));
  assert(notes.some(n => n.kind === "missed" && /Ra8#/.test(n.text)), JSON.stringify(notes));
});
t("verified puzzle file agrees with engine", () => {
  const data = require("../domain/chess/puzzles.json");
  for (const p of data.puzzles.filter(p => p.goal === "mate1")) for (const u of p.accept) assert(C.puzzleMoveOk(p.fen, u, "mate1"), p.id);
});
console.log("rules tests passed:", n);

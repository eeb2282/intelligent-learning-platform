// Coach: every explanation is checked against the rules engine (no invented moves or
// claims), classification thresholds hold, comments are rate-limited, and the
// post-game review returns at most three grounded moments.
const C = require("../static/js/chess-engine.js");
const K = require("../static/js/chess-coach.js");
const assert = require("assert");

function rng(seed) { let s = seed >>> 0 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
const sqOf = s => C.sq(s);
const colour = p => (p === p.toUpperCase() ? "w" : "b");
let n = 0; function t(name, fn) { fn(); n++; }

// Verifies the machine-readable facts behind an explanation.
function verify(before, uci, as) {
  const mover = before.turn, opp = mover === "w" ? "b" : "w";
  const legal = before.moves().map(m => m.uci);
  assert(legal.includes(as.played.uci) && legal.includes(as.best.uci), "moves named are legal");
  if (["blunder"].includes(as.cls)) assert(as.loss >= 200 || ["missed_mate", "allowed_mate", "stalemate"].includes(as.error), "blunder threshold");
  if (!as.why) return null;
  const f = as.why.facts || {}, after = before.clone(); after.move(uci);
  assert(as.why.text.length <= 170, "comment is short: " + as.why.text);
  if (f.better) assert(legal.includes(f.better), "better move is legal");
  if (as.why.arrow) assert(legal.includes(as.why.arrow.from + as.why.arrow.to) || legal.some(u => u.startsWith(as.why.arrow.from + as.why.arrow.to)), "arrow is a legal move");
  switch (f.type) {
    case "missed_mate": {
      if (f.mateIn === 1) { const g = before.clone(); g.move(f.better); assert(g.isCheckmate(), "claimed mate in one is mate"); }
      break;
    }
    case "allowed_mate": {
      const g = after.clone(); assert(g.move(f.reply), "mating reply is legal");
      if (f.mateIn === 1) assert(g.isCheckmate(), "claimed mate is mate");
      break;
    }
    case "stalemate": assert(after.isStalemate(), "claimed stalemate"); break;
    case "free_piece": case "cheaper_attacker": {
      const p = after.get(f.square), a = after.get(f.attacker);
      assert(p && colour(p) === mover && p.toLowerCase() === f.piece, "named piece is on the named square");
      assert(a && colour(a) === opp, "attacker is the opponent's");
      assert(after.attackers(sqOf(f.square), opp).some(x => C.name(x.square) === f.attacker), "attacker really attacks the square");
      if (f.type === "free_piece") assert.strictEqual(after.attackers(sqOf(f.square), mover).length, 0, "'for free' means no defender");
      else assert(C.VALUE[a.toLowerCase()] < C.VALUE[f.piece], "attacker is cheaper");
      assert(after.clone().move(f.reply), "capture is legal");
      break;
    }
    case "fork": {
      const g = after.clone(); const r = g.move(f.reply); assert(r, "fork move legal");
      for (const s of f.targets) {
        assert(g.get(s) && colour(g.get(s)) === mover, "fork target is ours");
        assert(g.attackers(sqOf(s), opp).some(x => C.name(x.square) === r.to), "forking piece attacks " + s);
      }
      break;
    }
    case "loses_material": assert(f.material <= -200, "loses at least two pawns along the engine line"); break;
    case "missed_free_piece": {
      const m = before.findMove(f.better);
      assert(m.captured && before.attackers(sqOf(m.to), opp).length === 0, "missed capture was undefended");
      break;
    }
    case "missed_material": assert(f.material >= 200, "missed gain is at least two pawns"); break;
    case "won_free_piece": {
      const m = before.findMove(uci); assert(m.captured && before.attackers(sqOf(m.to), opp).length === 0); break;
    }
    case "wins_material": assert(f.material >= 200); break;
    case "escaped": assert(before.get(f.from) && after.get(f.to)); break;
    case "defends": {
      const m = before.findMove(uci);
      assert(after.attackers(sqOf(f.square), mover).some(x => C.name(x.square) === m.to), "moved piece defends the square");
      break;
    }
    case "blocks": case "check": case "castle": case "stronger": break;
    default: assert.fail("unknown fact type " + f.type);
  }
  return f.type;
}

t("hand-picked positions give the expected grounded explanation", () => {
  const cases = [
    ["6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1", "a1b1", "missed_mate", /You missed Ra8#, checkmate!/],
    ["r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3", "f3g5", "hanging_piece", /knight on g5 can be taken for free by the queen on d8/],
    ["4k3/8/8/1r3q2/8/8/3N4/4K3 w - - 0 1", "d2c4", "allowed_fork", /fork/],
    ["k7/8/2K5/8/8/8/8/1Q6 w - - 0 1", "b1b6", "stalemate", /stalemate/],
    ["4k3/8/8/3q4/8/8/3R4/4K3 w - - 0 1", "d2h2", "missed_win", /for free with Rxd5/],
    ["6k1/5ppp/8/8/8/8/5PPP/1r1R2K1 w - - 0 1", "g2g3", null, null],
  ];
  for (const [fen, uci, code, re] of cases) {
    const g = new C.Game(fen), as = K.assess(g, uci);
    verify(g, uci, as);
    if (code) { assert.strictEqual(as.error, code, fen + " " + JSON.stringify(as.why)); assert(re.test(as.why.text), as.why.text); }
  }
});

t("allowed mate is named with the mating move", () => {
  const g = new C.Game("6k1/5pp1/7p/8/8/8/r4PPP/3R2K1 w - - 0 1"); // Rd1 guards the back rank
  const as = K.assess(g, "d1a1");
  verify(g, "d1a1", as);
  assert.strictEqual(as.error, "allowed_mate"); assert(/Rxa1#, checkmate/.test(as.why.text), as.why.text);
});

t("defending a threatened piece is recognised", () => {
  const g = new C.Game("4k3/8/8/8/1b6/8/3R4/4K1N1 w - - 0 1"); // bishop attacks the rook on d2
  const as = K.assess(g, "e1e2");
  const type = verify(g, "e1e2", as);
  assert(["defends", "blocks", "escaped"].includes(type) || as.cls !== "blunder", JSON.stringify(as));
});

t("grounding holds on 250 random positions and moves", () => {
  const types = {};
  let comments = 0;
  for (let i = 0; i < 50; i++) {
    const r = rng(9000 + i), g = new C.Game();
    const len = 6 + Math.floor(r() * 50);
    for (let k = 0; k < len && !g.status().over; k++) {
      const bot = C.BOTS[1 + (k % 2)];
      const m = C.chooseBotMove(g, bot, r, { ms: 20 }); g.move(m.uci);
    }
    if (g.status().over) continue;
    const legal = g.moves();
    for (let j = 0; j < 5; j++) {
      const m = legal[Math.floor(r() * legal.length)];
      const as = K.assess(g, m.uci, { depth: 2, ms: 150 });
      const type = verify(g, m.uci, as);
      if (type) { types[type] = (types[type] || 0) + 1; comments++; }
    }
  }
  assert(comments > 50, "enough explanations exercised");
  console.log("  grounded explanation types:", JSON.stringify(types));
});

t("commentary is rate-limited: one per move, blunders always, praise spaced out", () => {
  const cm = new K.Commentator({ gap: 2 });
  const praise = { cls: "best", why: { text: "Nice!", good: [] } };
  const blunder = { cls: "blunder", critical: true, why: { text: "Oops", good: [], danger: [] } };
  const quiet = { cls: "good", why: null };
  const out = [praise, praise, praise, praise, blunder, blunder, quiet, praise, praise, praise].map(a => cm.next(a));
  assert.deepStrictEqual(out.map(x => (x ? x.text : null)), ["Nice!", null, null, "Nice!", "Oops", "Oops", null, null, "Nice!", null]);
  assert(out[4].retry && out[4].kind === "mistake");
});

t("post-game review: at most three moments, grounded, in game order; errors only on the learner's moves", () => {
  // A short game where White blunders the queen and later misses mate.
  const moves = ["e2e4", "e7e5", "d1h5", "b8c6", "h5f7", "e8f7", "f1c4", "d7d5"];
  const rv = K.review(C.START, moves, "w", { depth: 3, ms: 300 });
  assert(rv.moments.length >= 1 && rv.moments.length <= 3, JSON.stringify(rv.moments));
  for (let i = 1; i < rv.moments.length; i++) assert(rv.moments[i].ply > rv.moments[i - 1].ply);
  for (const mo of rv.moments) {
    const g = new C.Game(mo.fen);
    assert(g.findMove(mo.san), "played move legal in its position");
    if (mo.better) assert(g.findMove(mo.better.uci), "better move legal");
  }
  assert(rv.errors.length >= 1 && rv.errors.every(e => e.ply % 2 === 0), JSON.stringify(rv.errors));
  assert(rv.errors.some(e => e.ply === 4 && ["hanging_piece", "lost_material"].includes(e.code)), JSON.stringify(rv.errors));
});

t("assessment of the only legal move is 'forced' and silent", () => {
  const g = new C.Game("7k/8/8/8/8/8/6q1/7K w - - 0 1");
  const as = K.assess(g, "h1g2");
  assert.strictEqual(as.cls, "forced"); assert.strictEqual(as.why, null);
});
t("great: the only good move (a knight fork) is labelled great", () => {
  const g = new C.Game("r3k3/7p/8/1N6/8/8/4P3/4K3 w - - 0 1");
  const as = K.assess(g, "b5c7", { depth: 3, ms: 600 });
  assert.strictEqual(as.cls, "best"); assert.strictEqual(as.highlight, "great");
});
t("no celebration for grabbing a free piece, a weaker move or a sacrifice that fails", () => {
  const free = K.assess(new C.Game("4k3/8/3p4/4n3/7r/5N2/8/4K3 w - - 0 1"), "f3h4", { depth: 3, ms: 600 });
  assert.strictEqual(free.cls, "best"); assert(!free.highlight, "free capture is not 'great'");
  const g = new C.Game("r3k3/7p/8/1N6/8/8/4P3/4K3 w - - 0 1");
  assert(!K.assess(g, "e2e4", { depth: 3, ms: 600 }).highlight, "not the best move");
  const blunder = K.assess(new C.Game(C.START), "d1h5", { depth: 3, ms: 400 });
  assert(!blunder || !blunder.highlight, "early queen move is not brilliant");
});
t("brilliant: a working piece sacrifice, checked against the search", () => {
  const fen = "2qk1b2/r2bpppr/1pp5/p2n3p/4N2P/BPNB2P1/PR1P1P2/3QKR2 w - - 7 22";
  const as = K.assess(new C.Game(fen), "e4d6", { depth: 3, ms: 600 });
  if (as.highlight === "brilliant") {
    const after = new C.Game(fen); after.move("e4d6");
    assert(after.attackers(C.sq("d6"), "b").length > 0, "the knight can be taken");
    assert.strictEqual(as.played.uci, as.best.uci, "it is the engine's best move");
  }
  for (let seed = 1; seed <= 3; seed++) {   // labels only ever go on best moves
    const r = rng(seed), game = new C.Game();
    for (let ply = 0; ply < 24 && !game.status().over; ply++) {
      const ms = game.moves(), m = ms[Math.floor(r() * ms.length)];
      const x = K.assess(game, m.uci, { depth: 2, ms: 120 });
      if (x && x.highlight) assert.strictEqual(x.cls, "best");
      game.move(m.uci);
    }
  }
});
console.log("coach tests passed:", n);

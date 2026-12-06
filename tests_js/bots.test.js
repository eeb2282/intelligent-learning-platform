// Bots: every level always returns a legal move, within its time budget, and the
// levels are measurably different on verified tactics (internal levels, not Elo).
const C = require("../static/js/chess-engine.js");
const assert = require("assert");
const data = require("../domain/chess/puzzles.json");

function rng(seed) { let s = seed >>> 0 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647; }

// 1. Legality from many random positions (short budgets so the test is fast).
const positions = [];
for (let gi = 0; gi < 40; gi++) {
  const r = rng(500 + gi), g = new C.Game();
  const len = 10 + Math.floor(r() * 80);
  for (let i = 0; i < len && !g.status().over; i++) { const ms = g.moves({ verbose: false }); const m = ms[Math.floor(r() * ms.length)]; g.move(C.name(m.from) + C.name(m.to) + (m.promotion || "")); }
  if (!g.status().over) positions.push(g);
}
let checked = 0;
for (const bot of C.BOTS) {
  const r = rng(bot.level * 101);
  for (const g of positions) {
    const m = C.chooseBotMove(g, bot, r, { ms: 40 });
    assert(m, bot.id + " returned no move");
    const legal = g.moves().map(x => x.uci);
    assert(legal.includes(m.uci), `${bot.id} illegal move ${m.uci} in ${g.fen()}`);
    checked++;
  }
}
// Bot-vs-bot games: every move legal, games end or run to the ply cap.
for (const [w, b] of [[0, 3], [1, 2], [3, 0]]) {
  const g = new C.Game(), r = rng(w * 10 + b);
  for (let ply = 0; ply < 60 && !g.status().over; ply++) {
    const bot = C.BOTS[ply % 2 ? b : w];
    const m = C.chooseBotMove(g, bot, r, { ms: 30 });
    assert(m && g.move(m.uci), bot.id + " illegal in game");
    checked++;
  }
}

// 2. Time budget with each bot's real settings, on busy middlegame positions.
const busy = [
  "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
  "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10",
  "r1bq1rk1/pp2bppp/2n1pn2/3p4/2PP4/2N2N2/PP2BPPP/R2QKB1R w KQ - 0 8",
];
const timing = {};
for (const bot of C.BOTS) {
  const noBlunder = Object.assign({}, bot, { blunder: 0 }); // time the real search, not the random-move shortcut
  for (const fen of busy) {
    const t = Date.now();
    const m = C.chooseBotMove(new C.Game(fen), noBlunder, rng(3));
    const ms = Date.now() - t;
    timing[bot.id] = Math.max(timing[bot.id] || 0, ms);
    assert(m, "no move");
    assert(ms <= bot.ms * 1.25 + 300, `${bot.id} took ${ms} ms (budget ${bot.ms} ms)`);
  }
}

// 3. Distinct strength: verified one-move tactics (mate in one, winning material).
const tactics = data.puzzles.filter(p => p.goal === "mate1" || p.goal === "win").filter(p => !new C.Game(p.fen).illegal);
const solved = {};
for (const bot of C.BOTS) {
  const r = rng(42);
  solved[bot.id] = tactics.filter(p => p.accept.includes(C.chooseBotMove(new C.Game(p.fen), bot, r, { ms: 400 }).uci)).length;
}
assert(solved.nova >= solved.rook && solved.rook > solved.hoot && solved.hoot > solved.pip,
       "levels should be ordered by tactical strength: " + JSON.stringify(solved));
assert(solved.nova >= 0.9 * tactics.length, "level 4 solves at least 90% of verified tactics: " + JSON.stringify(solved));
// Personality lines exist for every event the UI uses, and stay short.
for (const bot of C.BOTS) for (const k of ["start", "capture", "lose_piece", "check", "win", "lose", "draw"]) {
  assert(bot.quips[k] && bot.quips[k].length, bot.id + " missing quip " + k);
  bot.quips[k].forEach(q => assert(q.length <= 60, "quip too long: " + q));
}
console.log("bots OK:", checked, "legal-move checks; worst think time (ms):", JSON.stringify(timing),
            "; tactics solved of", tactics.length + ":", JSON.stringify(solved));

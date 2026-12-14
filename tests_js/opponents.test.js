// Opponent roster and game-panel logic (no DOM, no animation): roster validity,
// strength ordering on verified tactics, opening book, move-list replay, material
// count, the game-page worker, and no external URLs in the chess polish files.
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert");
const C = require("../static/js/chess-engine.js");
const O = require("../static/js/chess-opponents.js");
const data = require("../domain/chess/puzzles.json");
const ROOT = path.join(__dirname, "..");
function rng(seed) { let s = seed >>> 0 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
let n = 0; function t(name, fn) { try { fn(); n++; } catch (e) { console.error("FAIL:", name); throw e; } }

t("roster is valid: 8 unique ids, levels 1-8, strength never decreases, lines short", () => {
  assert.deepStrictEqual(O.validateRoster(O.ROSTER, C), []);
  assert.strictEqual(O.ROSTER.length, 8);
  assert.strictEqual(new Set(O.ROSTER.map(o => o.id)).size, 8);
  assert.strictEqual(new Set(O.ROSTER.map(o => o.name)).size, 8);
  assert.deepStrictEqual(O.ROSTER.map(o => o.level), [1, 2, 3, 4, 5, 6, 7, 8]);
  for (const o of O.ROSTER) assert(fs.existsSync(path.join(ROOT, "static/img/chess/opponents", o.portrait)), "portrait file for " + o.id);
  // The validator itself catches problems.
  const bad = JSON.parse(JSON.stringify(O.ROSTER));
  bad[3].strength.blunder = 0.9; bad[5].id = bad[4].id; bad[7].quips.win = [];
  const probs = O.validateRoster(bad, C).join("\n");
  assert(/blunder rate must not increase/.test(probs) && /duplicate id/.test(probs) && /missing quip win/.test(probs), probs);
});

t("no taunting words in any line a child reads", () => {
  const banned = /\b(stupid|dumb|loser|idiot|pathetic|crush|destroy|bad at|baby|weak|hate|kill)\b/i;
  for (const o of O.ROSTER) {
    [o.greeting, o.bio, o.title].concat(...Object.values(o.quips)).forEach(line => assert(!banned.test(line), o.id + ": " + line));
  }
});

t("strength increases with level on verified tactics", () => {
  const tactics = data.puzzles.filter(p => p.goal === "mate1" || p.goal === "win").filter(p => !new C.Game(p.fen).illegal);
  const solved = O.ROSTER.map(o => {
    let tot = 0;
    for (const seed of [1, 2, 3]) {
      const r = rng(seed * 77 + o.level);
      tot += tactics.filter(p => p.accept.includes(C.chooseBotMove(new C.Game(p.fen), O.asBot(o), r, { ms: Math.min(250, o.strength.ms) }).uci)).length;
    }
    return tot / 3;
  });
  for (let i = 1; i < solved.length; i++) assert(solved[i] >= solved[i - 1] - 2, "level " + (i + 1) + " not weaker than level " + i + ": " + solved);
  assert(solved[0] < solved[2] && solved[2] < solved[4] && solved[4] <= solved[7], "clear steps: " + solved);
  assert(solved[0] < 0.6 * tactics.length, "level 1 misses many tactics: " + solved);
  assert(solved[7] >= 0.95 * tactics.length, "level 8 finds nearly all: " + solved);
  console.log("  tactics solved (of " + tactics.length + ") by level:", solved.map(x => x.toFixed(0)).join(" "));
});

t("opening book: only known lines, bounded by the level's depth, always legal", () => {
  const tilly = O.byId("tilly"), celesta = O.byId("celesta"), pomelo = O.byId("pomelo");
  assert.strictEqual(O.bookMove(tilly, [], rng(1)), null, "level 1 plays without a book");
  const firsts = new Set();
  for (let s = 1; s < 60; s++) firsts.add(O.bookMove(celesta, [], rng(s * 104729 + 7)));
  assert(firsts.size >= 3, "level 8 varies its first move: " + [...firsts]);
  assert.strictEqual(O.bookMove(pomelo, ["e2e4", "e7e5", "d2d4", "e5d4"], rng(1)), null, "book depth respected");
  assert.strictEqual(O.bookMove(celesta, ["a2a3"], rng(1)), null, "out of book after an unknown move");
  // Bot games: every chosen move is legal, book or not.
  for (const opp of O.ROSTER) {
    const g = new C.Game(), r = rng(opp.level);
    for (let ply = 0; ply < 16 && !g.status().over; ply++) {
      const m = O.chooseMove(C, g, opp, r, { ms: 30 });
      assert(m && g.move(m.uci), opp.id + " legal move at ply " + ply);
    }
  }
});

t("move-list replay: rows, positions and clicks reproduce the game", () => {
  const g = new C.Game(), ucis = ["e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6", "b5c6", "d7c6", "e1g1"];
  const fens = [g.fen()];
  ucis.forEach(u => { assert(g.move(u)); fens.push(g.fen()); });
  const sans = g.history.map(h => h.san);
  const rows = O.moveRows(sans, "w");
  assert.strictEqual(rows.length, 5);
  assert.deepStrictEqual(rows[0], { no: 1, white: { san: "e4", ply: 1 }, black: { san: "e5", ply: 2 } });
  assert.deepStrictEqual(rows[4], { no: 5, white: { san: "O-O", ply: 9 }, black: null });
  for (let ply = 0; ply <= ucis.length; ply++) assert.strictEqual(O.positionAt(C, ucis, ply).fen(), fens[ply], "position after ply " + ply);
  assert.strictEqual(O.positionAt(C, ucis, 99).fen(), fens[fens.length - 1], "clamped to the end");
  assert.strictEqual(O.positionAt(C, ["e2e5"], 1), null, "illegal record refused");
  assert.deepStrictEqual(O.moveRows(["e5", "Nf3"], "b")[0], { no: 1, white: null, black: { san: "e5", ply: 1 } });
  // Replaying never changes the live game.
  assert.strictEqual(g.fen(), fens[fens.length - 1]);
});

t("material count: captures, difference, en passant and promotion", () => {
  let ms = O.materialSummary(new C.Game());
  assert.deepStrictEqual(ms.capturedBy, { w: [], b: [] }); assert.strictEqual(ms.diff, 0);
  const g = new C.Game();
  ["e2e4", "d7d5", "e4d5", "d8d5", "b1c3", "d5a2", "a1a2"].forEach(u => assert(g.move(u)));
  ms = O.materialSummary(g);
  assert.deepStrictEqual(ms.capturedBy.w, ["q", "p"]); assert.deepStrictEqual(ms.capturedBy.b, ["p", "p"]);
  assert.strictEqual(ms.diff, 8, "White is up a queen for a pawn: +8");
  const ep = new C.Game("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2"), before = O.materialSummary(ep);
  assert(ep.move("e5d6"));
  const after = O.materialSummary(ep);
  assert.strictEqual(after.capturedBy.w.length, before.capturedBy.w.length + 1, "en passant counts as a pawn capture");
  assert.strictEqual(after.diff, before.diff + 1);
  ms = O.materialSummary(new C.Game("4k3/8/8/8/8/8/8/QQ2K3 w - - 0 1")); // two queens: one was a promoted pawn
  assert.strictEqual(ms.capturedBy.b.filter(x => x === "q").length, 0, "a promoted queen is not a capture");
  assert.strictEqual(ms.capturedBy.b.filter(x => x === "p").length, 7);
  assert.strictEqual(ms.diff, 18);
});

t("game-page worker: opponent and eval commands, base commands still work", () => {
  const dir = path.join(ROOT, "static/js"), replies = [];
  const ctx = { location: { search: "?v=2" }, postMessage: m => replies.push(m), console };
  ctx.self = ctx;
  ctx.importScripts = (...files) => files.forEach(f => {
    assert(/^chess-(engine|coach|worker|opponents)\.js\?v=2$/.test(f), "same-origin import with version: " + f);
    vm.runInContext(fs.readFileSync(path.join(dir, f.split("?")[0]), "utf8"), ctx);
  });
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(dir, "chess-play-worker.js"), "utf8"), ctx);
  const send = d => { ctx.onmessage({ data: d }); return replies[replies.length - 1]; };
  let r = send({ id: 1, cmd: "opp", moves: ["e2e4"], opp: "juniper" });
  assert(r.ok && /^[a-h][1-8][a-h][1-8][qrbn]?$/.test(r.result.uci), JSON.stringify(r));
  const g = new C.Game(); g.move("e2e4"); assert(g.findMove(r.result.uci), "legal reply");
  r = send({ id: 2, cmd: "eval", moves: ["e2e4", "e7e5", "d1g4", "d7d5", "g1f3", "c8g4"] });
  assert(r.ok && r.result.cp < -300, "eval from White's view: Black is up a queen " + JSON.stringify(r));
  r = send({ id: 3, cmd: "eval", moves: ["f2f3", "e7e5", "g2g4", "d8h4"] });
  assert(r.ok && r.result.over && r.result.cp < 0, "checkmated White");
  r = send({ id: 4, cmd: "opp", moves: ["e2e5"], opp: "tilly" });
  assert(!r.ok && /illegal/.test(r.error), "illegal history refused");
  r = send({ id: 5, cmd: "opp", moves: [], opp: "nobody" });
  assert(!r.ok, "unknown opponent refused");
  r = send({ id: 6, cmd: "bot", moves: ["e2e4"], bot: "hoot" });
  assert(r.ok && r.id === 6, "base worker command passes through");
});

t("no external URLs or inline styles in the chess polish files", () => {
  const files = ["static/js/chess-board.js", "static/js/chess-ui.js", "static/js/chess-opponents.js", "static/js/chess-play-worker.js",
                 "templates/learning/chess/play.html", "templates/learning/chess/home.html", "templates/learning/chess/puzzle.html"]
    .concat(fs.readdirSync(path.join(ROOT, "static/img/chess/opponents")).map(f => "static/img/chess/opponents/" + f));
  for (const f of files) {
    const src = fs.readFileSync(path.join(ROOT, f), "utf8").replace(/http:\/\/www\.w3\.org\/2000\/svg/g, ""); // SVG namespace name, not a fetch
    assert(!/https?:\/\//.test(src), "external URL in " + f);
    assert(!/\sstyle\s*=/.test(src), "inline style attribute in " + f);
    assert(!/<script(?![^>]*\ssrc=)[^>]*>/.test(src) || /json_script/.test(src), "inline script in " + f);
  }
});

t("live review: textbook opening moves are recognised and named, off-book moves are not", () => {
  assert.strictEqual(O.bookName(["e2e4"]), "Centre Game");          // first line that starts 1.e4
  assert.strictEqual(O.bookName("e2e4 e7e5 g1f3 b8c6 f1c4".split(" ")), "Italian Game");
  assert.strictEqual(O.bookName("d2d4 g8f6 c2c4 e7e6 b1c3 f8b4".split(" ")), "Nimzo-Indian Defence");
  assert.strictEqual(O.bookName("e2e4 e7e5 d1h5".split(" ")), null);
  assert.strictEqual(O.bookName([]), null);
  assert.strictEqual(O.bookName(new Array(18).fill("e2e4")), null);   // never book after move 8
});
t("live review: labels follow the engine's assessment and give the better move for errors", () => {
  const L = (as, book) => O.reviewLabel(as, book);
  assert.strictEqual(L({ cls: "best", highlight: "brilliant", played: { san: "Nd6" } }).key, "brilliant");
  assert.strictEqual(L({ cls: "best", highlight: "great", played: { san: "Nc7+" } }).key, "great");
  assert.strictEqual(L({ cls: "best", played: { san: "e4" } }).key, "best");
  assert.strictEqual(L({ cls: "good", loss: 20, played: { san: "a3" } }).key, "excellent");
  assert.strictEqual(L({ cls: "good", loss: 45, played: { san: "a3" } }).key, "good");
  const inacc = L({ cls: "good", loss: 90, played: { san: "h3" }, best: { san: "Nf3" } });
  assert.strictEqual(inacc.key, "inaccuracy"); assert.strictEqual(inacc.detail, "Best was Nf3");
  assert.strictEqual(L({ cls: "mistake", loss: 150, played: { san: "Qd2" }, best: { san: "Bd2" } }).sym, "?");
  assert.strictEqual(L({ cls: "blunder", loss: 600, played: { san: "Qh5" }, best: { san: "Nf3" } }).sym, "??");
  assert.strictEqual(L({ cls: "blunder" }, "Italian Game").key, "book");  // book wins: it is theory
  assert.strictEqual(L(null, null), null);
  Object.keys(O.REVIEW_KINDS).forEach(k => assert(O.REVIEW_KINDS[k].sym && O.REVIEW_KINDS[k].text));
});

console.log("opponents tests passed: " + n);

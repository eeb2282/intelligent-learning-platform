// Randomized self-play fuzz test (fixed seeds, reproducible).
// 300 games of random legal moves. At every ply we check:
//  - the incrementally updated Zobrist hash equals a from-scratch hash;
//  - make/unmake of every legal move restores the exact position (FEN) and hash (every 2nd ply);
//  - no legal move captures a king and the side not to move is never in check;
//  - FEN round-trips (same FEN, same legal moves);
//  - game-end detection agrees with independent re-implementations of checkmate,
//    stalemate, insufficient material, the fifty-move rule and threefold repetition.
// At the end of each game every move is undone back to the start position.
const C = require("../static/js/chess-engine.js");
const assert = require("assert");

function rng(seed) { let s = seed >>> 0 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
const GAMES = +(process.env.FUZZ_GAMES || 300), MAX_PLIES = 400;

// Independent rules used as oracles.
function insufficient(g) {
  const pieces = [];
  for (let r = 1; r <= 8; r++) for (const f of "abcdefgh") {
    const p = g.get(f + r);
    if (p && p.toLowerCase() !== "k") pieces.push({ t: p.toLowerCase(), colour: ("abcdefgh".indexOf(f) + r) % 2 });
  }
  if (!pieces.length) return true;
  if (pieces.length === 1 && "nb".includes(pieces[0].t)) return true;
  return pieces.every(p => p.t === "b") && pieces.every(p => p.colour === pieces[0].colour);
}
function repKey(g) {
  const f = g.fen().split(" ");
  const ep = g.moves({ verbose: false }).some(m => m.flags === "e") ? f[3] : "-";
  return [f[0], f[1], f[2], ep].join(" ");
}

const reasons = {};
let plies = 0, moveChecks = 0;
const t0 = Date.now();
for (let gi = 0; gi < GAMES; gi++) {
  const rand = rng(1000 + gi * 7919);
  const g = new C.Game();
  const seen = new Map([[repKey(g), 1]]);
  const fens = [g.fen()];
  let st;
  for (let ply = 0; ply < MAX_PLIES; ply++) {
    const h = g.computeHash();
    assert.strictEqual(g.hlo, h.lo, "hash lo at game " + gi + " ply " + ply);
    assert.strictEqual(g.hhi, h.hi, "hash hi at game " + gi + " ply " + ply);
    const fen = g.fen(), hash = g.hash();
    const legal = g.moves({ verbose: false });
    const us = g.turn, them = us === "w" ? "b" : "w";
    assert(!g.inCheck(them), "side not to move is in check: " + fen);
    for (const m of legal) assert(!m.captured || m.captured.toLowerCase() !== "k", "king capture generated: " + fen);
    if (ply % 2 === 0) {
      for (const m of legal) {
        const u = g._make(m);
        const hh = g.computeHash();
        assert(g.hlo === hh.lo && g.hhi === hh.hi, "incremental hash after make: " + fen + " " + C.name(m.from) + C.name(m.to));
        assert(!g.inCheck(us), "legal move leaves king in check: " + fen);
        g._unmake(u);
        assert.strictEqual(g.fen(), fen, "unmake restores FEN");
        assert.strictEqual(g.hash(), hash, "unmake restores hash");
        moveChecks++;
      }
    }
    // FEN round trip
    const rt = new C.Game(fen);
    assert.strictEqual(rt.fen(), fen, "FEN round trip");
    if (ply % 5 === 0) {
      const a = legal.map(m => C.name(m.from) + C.name(m.to) + (m.promotion || "")).sort().join(",");
      const b = rt.moves({ verbose: false }).map(m => C.name(m.from) + C.name(m.to) + (m.promotion || "")).sort().join(",");
      assert.strictEqual(a, b, "same legal moves after FEN round trip: " + fen);
    }
    // Game-end detection vs oracles
    st = g.status();
    let want = null;
    if (!legal.length) want = g.inCheck() ? "checkmate" : "stalemate";
    else if (insufficient(g)) want = "insufficient material";
    else if (seen.get(repKey(g)) >= 3) want = "threefold repetition";
    else if (g.half >= 100) want = "fifty-move rule";
    assert.strictEqual(st.over ? st.reason : null, want, "status at " + fen);
    if (st.over) break;
    const m = legal[Math.floor(rand() * legal.length)];
    const made = g.move(C.name(m.from) + C.name(m.to) + (m.promotion || ""));
    assert(made, "legal move accepted");
    const k = repKey(g); seen.set(k, (seen.get(k) || 0) + 1);
    fens.push(g.fen());
    plies++;
  }
  reasons[st.over ? st.reason : "unfinished"] = (reasons[st.over ? st.reason : "unfinished"] || 0) + 1;
  // Clone + undo on the clone must never disturb the original (regression: shared castling objects).
  if (g.history.length > 2) {
    const c = g.clone(); c.undo();
    const alt = c.moves({ verbose: false })[0];
    if (alt) { c._make(alt); }
  }
  for (let i = fens.length - 1; i > 0; i--) {
    assert.strictEqual(g.fen(), fens[i], "undo chain");
    g.undo();
  }
  assert.strictEqual(g.fen(), C.START, "back to start");
  assert.deepStrictEqual(Object.values(g.positions), [1], "repetition table emptied");
  assert.strictEqual(g.stack.length, 1, "hash stack emptied");
}
for (const r of ["checkmate", "stalemate", "insufficient material", "threefold repetition", "fifty-move rule"])
  if (GAMES >= 300) assert(reasons[r] > 0, "fuzz games never reached: " + r);
console.log("fuzz OK:", GAMES, "games,", plies, "plies,", moveChecks, "make/unmake checks in", Date.now() - t0, "ms; endings:", JSON.stringify(reasons));

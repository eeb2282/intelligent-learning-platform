// Computes and verifies the accepted answers for every chess lesson and puzzle.
// Output: domain/chess/puzzles.json (read by the Django server to check answers).
// A position is rejected if its FEN is illegal, if no move achieves the goal, or
// (for "win") if the best move does not gain at least 3 pawns of material over a
// depth-4 search.
const fs = require("fs");
const path = require("path");
const C = require("../static/js/chess-engine.js");
const src = JSON.parse(fs.readFileSync(path.join(__dirname, "../domain/chess/puzzles_src.json"), "utf8"));
const problems = [];

function accept(item) {
  const g = new C.Game(item.fen);
  if (g.status().over) { problems.push(item.id + ": game already over"); return []; }
  const legal = g.moves();
  if (item.goal === "mate1") {
    return legal.filter(m => { const h = g.clone(); h.move(m.uci); return h.isCheckmate(); }).map(m => m.uci);
  }
  if (item.goal === "reach") {
    return legal.filter(m => item.targets.includes(m.to) && (!item.piece || m.piece === item.piece)).map(m => m.uci);
  }
  if (item.goal === "win") {
    const res = C.analyse(g, { depth: 4, ms: 20000, nodes: 3000000 });
    const base = g.evaluate();
    const best = res.moves[0].score;
    if (best - base < 300) problems.push(`${item.id}: best line gains only ${best - base}cp`);
    return res.moves.filter(x => x.score >= best - 50).map(x => x.move.uci);
  }
  problems.push(item.id + ": unknown goal");
  return [];
}

const out = { version: src.version, status: src.status, lessons: [], puzzles: [] };
for (const kind of ["lessons", "puzzles"]) {
  for (const item of src[kind]) {
    const acc = accept(item);
    if (!acc.length) problems.push(item.id + ": no accepted move");
    const g = new C.Game(item.fen);
    const san = acc.map(u => g.moves().find(m => m.uci === u).san);
    out[kind].push(Object.assign({}, item, { accept: acc, solution_san: san, side: g.turn }));
  }
}
if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
fs.writeFileSync(path.join(__dirname, "../domain/chess/puzzles.json"), JSON.stringify(out, null, 1));
for (const k of ["lessons", "puzzles"]) for (const x of out[k]) console.log(x.id.padEnd(4), x.goal.padEnd(6), x.solution_san.join(", "));
console.log("verified", out.lessons.length, "lessons and", out.puzzles.length, "puzzles");

// Runs static/js/chess-worker.js in a sandbox (stub importScripts/postMessage) and checks
// that bot, assess and review commands answer, and that bad input yields an error reply.
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert");
const dir = path.join(__dirname, "../static/js");
const replies = [];
const ctx = { location: { search: "?v=1" }, postMessage: m => replies.push(m), console };
ctx.self = ctx;
ctx.importScripts = (...files) => files.forEach(f => {
  assert(/^chess-(engine|coach)\.js\?v=1$/.test(f), "imports same-origin engine files with the version: " + f);
  vm.runInContext(fs.readFileSync(path.join(dir, f.split("?")[0]), "utf8"), ctx);
});
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(dir, "chess-worker.js"), "utf8"), ctx);
const send = d => { ctx.onmessage({ data: d }); return replies[replies.length - 1]; };
let r = send({ id: 1, cmd: "bot", moves: ["e2e4", "e7e5"], bot: "hoot" });
assert(r.ok && r.id === 1 && /^[a-h][1-8][a-h][1-8][qrbn]?$/.test(r.result), JSON.stringify(r));
const g = new ctx.ILPChess.Game(); g.move("e2e4"); g.move("e7e5");
assert(g.moves().some(m => m.uci === r.result), "bot move legal");
r = send({ id: 2, cmd: "assess", moves: [], uci: "e2e4", opts: { depth: 2, ms: 200 } });
assert(r.ok && r.result.played.uci === "e2e4", JSON.stringify(r).slice(0, 200));
r = send({ id: 3, cmd: "review", moves: ["f2f3", "e7e5", "g2g4", "d8h4"], color: "w", opts: { ms: 150 } });
assert(r.ok && r.result.errors.some(e => e.code === "allowed_mate" && e.ply === 2), JSON.stringify(r.result.errors));
r = send({ id: 4, cmd: "bot", moves: ["e2e5"] });
assert(!r.ok && /illegal/.test(r.error), "illegal history is refused, not guessed");
r = send({ id: 5, cmd: "nope" });
assert(!r.ok);
console.log("worker tests passed: 5");

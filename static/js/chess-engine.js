/*
 * ILP Chess engine: rules, search, bots and coach.
 * Original code for the Intelligent Learning Platform (no third-party engine).
 * Rules follow the FIDE Laws of Chess for: legal moves, castling, en passant,
 * promotion, check, checkmate, stalemate, fifty-move rule, threefold repetition
 * and insufficient material (K v K, K+minor v K, KB v KB same colour).
 * Strength labels are internal levels, NOT Elo ratings.
 */
(function (root) {
  "use strict";
  var WHITE = "w", BLACK = "b";
  var EMPTY = null;
  var START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
  var N_OFF = [-18, -33, -31, -14, 18, 33, 31, 14];
  var B_OFF = [-17, -15, 17, 15];
  var R_OFF = [-16, 1, 16, -1];
  var K_OFF = [-17, -16, -15, 1, 17, 16, 15, -1];
  var VALUE = { p: 100, n: 320, b: 330, r: 500, q: 900, k: 0 };
  var NAMES = { p: "pawn", n: "knight", b: "bishop", r: "rook", q: "queen", k: "king" };

  function sq(name) { return (8 - parseInt(name[1], 10)) * 16 + (name.charCodeAt(0) - 97); }
  function name(s) { return String.fromCharCode(97 + (s & 7)) + (8 - (s >> 4)); }
  function rank(s) { return s >> 4; }
  function file(s) { return s & 7; }
  function colorOf(p) { return p === p.toUpperCase() ? WHITE : BLACK; }
  function typeOf(p) { return p.toLowerCase(); }
  function other(c) { return c === WHITE ? BLACK : WHITE; }

  function Game(fen) { this.load(fen || START); }

  Game.prototype.load = function (fen) {
    var parts = fen.trim().split(/\s+/);
    if (parts.length < 4) throw new Error("bad fen");
    this.board = new Array(128).fill(EMPTY);
    var rows = parts[0].split("/");
    if (rows.length !== 8) throw new Error("bad fen");
    var kings = { w: 0, b: 0 };
    for (var r = 0; r < 8; r++) {
      var f = 0;
      for (var i = 0; i < rows[r].length; i++) {
        var ch = rows[r][i];
        if (/[1-8]/.test(ch)) { f += parseInt(ch, 10); continue; }
        if (!/[pnbrqkPNBRQK]/.test(ch) || f > 7) throw new Error("bad fen");
        this.board[r * 16 + f] = ch;
        if (ch === "K") { this.kingW = r * 16 + f; kings.w++; }
        if (ch === "k") { this.kingB = r * 16 + f; kings.b++; }
        f++;
      }
      if (f !== 8) throw new Error("bad fen");
    }
    if (kings.w !== 1 || kings.b !== 1) throw new Error("bad fen: kings");
    this.turn = parts[1] === "b" ? BLACK : WHITE;
    this.castling = { K: parts[2].indexOf("K") >= 0, Q: parts[2].indexOf("Q") >= 0, k: parts[2].indexOf("k") >= 0, q: parts[2].indexOf("q") >= 0 };
    this.ep = parts[3] === "-" ? -1 : sq(parts[3]);
    this.half = parseInt(parts[4] || "0", 10);
    this.full = parseInt(parts[5] || "1", 10);
    this.history = [];
    this.positions = {};
    this.positions[this.key()] = 1;
    return this;
  };

  Game.prototype.clone = function () {
    var g = Object.create(Game.prototype);
    g.board = this.board.slice();
    g.turn = this.turn; g.kingW = this.kingW; g.kingB = this.kingB;
    g.castling = { K: this.castling.K, Q: this.castling.Q, k: this.castling.k, q: this.castling.q };
    g.ep = this.ep; g.half = this.half; g.full = this.full;
    g.history = this.history.slice();
    g.positions = Object.assign({}, this.positions);
    return g;
  };

  Game.prototype.get = function (s) { return this.board[typeof s === "string" ? sq(s) : s]; };

  Game.prototype.fen = function () {
    var out = [];
    for (var r = 0; r < 8; r++) {
      var row = "", empty = 0;
      for (var f = 0; f < 8; f++) {
        var p = this.board[r * 16 + f];
        if (!p) { empty++; continue; }
        if (empty) { row += empty; empty = 0; }
        row += p;
      }
      if (empty) row += empty;
      out.push(row);
    }
    var c = (this.castling.K ? "K" : "") + (this.castling.Q ? "Q" : "") + (this.castling.k ? "k" : "") + (this.castling.q ? "q" : "");
    return out.join("/") + " " + this.turn + " " + (c || "-") + " " + (this.ep >= 0 ? name(this.ep) : "-") + " " + this.half + " " + this.full;
  };

  // Repetition key: placement, side, castling, and en passant only when a capture is possible.
  Game.prototype.key = function () {
    var f = this.fen().split(" ");
    var ep = "-";
    if (this.ep >= 0) {
      var pawn = this.turn === WHITE ? "P" : "p";
      var from = this.turn === WHITE ? this.ep + 16 : this.ep - 16;
      [from - 1, from + 1].forEach(function (s) { if (!(s & 0x88) && this.board[s] === pawn) ep = name(this.ep); }, this);
    }
    return f[0] + " " + f[1] + " " + f[2] + " " + ep;
  };

  Game.prototype.attacked = function (s, by) {
    for (var i = 0; i < 128; i++) {
      if (i & 0x88) { i += 7; continue; }
      var p = this.board[i];
      if (!p || colorOf(p) !== by) continue;
      var t = typeOf(p), diff = s - i;
      if (t === "p") {
        if (by === WHITE && (diff === -15 || diff === -17)) return true;
        if (by === BLACK && (diff === 15 || diff === 17)) return true;
        continue;
      }
      if (t === "n") { if (N_OFF.indexOf(diff) >= 0) return true; continue; }
      if (t === "k") { if (K_OFF.indexOf(diff) >= 0) return true; continue; }
      var dirs = t === "b" ? B_OFF : t === "r" ? R_OFF : K_OFF;
      for (var d = 0; d < dirs.length; d++) {
        var x = i + dirs[d];
        while (!(x & 0x88)) {
          if (x === s) return true;
          if (this.board[x]) break;
          x += dirs[d];
        }
      }
    }
    return false;
  };

  Game.prototype.attackers = function (s, by) {
    var out = [];
    for (var i = 0; i < 128; i++) {
      if (i & 0x88) { i += 7; continue; }
      var p = this.board[i];
      if (!p || colorOf(p) !== by) continue;
      var g = this;
      var t = typeOf(p), diff = s - i, hit = false;
      if (t === "p") hit = (by === WHITE && (diff === -15 || diff === -17)) || (by === BLACK && (diff === 15 || diff === 17));
      else if (t === "n") hit = N_OFF.indexOf(diff) >= 0;
      else if (t === "k") hit = K_OFF.indexOf(diff) >= 0;
      else {
        var dirs = t === "b" ? B_OFF : t === "r" ? R_OFF : K_OFF;
        for (var d = 0; d < dirs.length && !hit; d++) {
          var x = i + dirs[d];
          while (!(x & 0x88)) { if (x === s) { hit = true; break; } if (g.board[x]) break; x += dirs[d]; }
        }
      }
      if (hit) out.push({ square: i, piece: p });
    }
    return out;
  };

  Game.prototype.inCheck = function (c) {
    c = c || this.turn;
    return this.attacked(c === WHITE ? this.kingW : this.kingB, other(c));
  };

  Game.prototype._pseudo = function (onlySquare) {
    var moves = [], us = this.turn, them = other(us), b = this.board;
    for (var i = 0; i < 128; i++) {
      if (i & 0x88) { i += 7; continue; }
      if (onlySquare !== undefined && i !== onlySquare) continue;
      var p = b[i];
      if (!p || colorOf(p) !== us) continue;
      var t = typeOf(p);
      if (t === "p") {
        var dir = us === WHITE ? -16 : 16, startRank = us === WHITE ? 6 : 1, lastRank = us === WHITE ? 0 : 7;
        var one = i + dir;
        if (!(one & 0x88) && !b[one]) {
          this._addPawn(moves, i, one, p, null, "n", lastRank);
          var two = one + dir;
          if (rank(i) === startRank && !b[two]) moves.push({ from: i, to: two, piece: p, flags: "b" });
        }
        [dir - 1, dir + 1].forEach(function (cd) {
          var to = i + cd;
          if (to & 0x88) return;
          if (b[to] && colorOf(b[to]) === them) this._addPawn(moves, i, to, p, b[to], "c", lastRank);
          else if (to === this.ep) moves.push({ from: i, to: to, piece: p, captured: us === WHITE ? "p" : "P", flags: "e" });
        }, this);
        continue;
      }
      var offs = t === "n" ? N_OFF : t === "b" ? B_OFF : t === "r" ? R_OFF : K_OFF;
      var slide = t === "b" || t === "r" || t === "q";
      for (var d = 0; d < offs.length; d++) {
        var to = i + offs[d];
        while (!(to & 0x88)) {
          if (b[to]) {
            if (colorOf(b[to]) === them) moves.push({ from: i, to: to, piece: p, captured: b[to], flags: "c" });
            break;
          }
          moves.push({ from: i, to: to, piece: p, flags: "n" });
          if (!slide) break;
          to += offs[d];
        }
      }
      if (t === "k") {
        var home = us === WHITE ? sq("e1") : sq("e8");
        if (i === home && !this.attacked(i, them)) {
          var ks = us === WHITE ? this.castling.K : this.castling.k;
          var qs = us === WHITE ? this.castling.Q : this.castling.q;
          var rook = us === WHITE ? "R" : "r";
          if (ks && !b[i + 1] && !b[i + 2] && b[i + 3] === rook && !this.attacked(i + 1, them) && !this.attacked(i + 2, them))
            moves.push({ from: i, to: i + 2, piece: p, flags: "k" });
          if (qs && !b[i - 1] && !b[i - 2] && !b[i - 3] && b[i - 4] === rook && !this.attacked(i - 1, them) && !this.attacked(i - 2, them))
            moves.push({ from: i, to: i - 2, piece: p, flags: "q" });
        }
      }
    }
    return moves;
  };

  Game.prototype._addPawn = function (moves, from, to, p, cap, flag, lastRank) {
    if (rank(to) === lastRank) {
      ["q", "r", "b", "n"].forEach(function (pr) {
        moves.push({ from: from, to: to, piece: p, captured: cap || undefined, promotion: pr, flags: flag + "p" });
      });
    } else moves.push({ from: from, to: to, piece: p, captured: cap || undefined, flags: flag });
  };

  Game.prototype._make = function (m) {
    var b = this.board, us = this.turn;
    var undo = { m: m, castling: Object.assign({}, this.castling), ep: this.ep, half: this.half, full: this.full,
                 kingW: this.kingW, kingB: this.kingB, captured: b[m.to] };
    b[m.to] = m.promotion ? (us === WHITE ? m.promotion.toUpperCase() : m.promotion) : b[m.from];
    b[m.from] = EMPTY;
    if (m.flags === "e") { var cs = us === WHITE ? m.to + 16 : m.to - 16; undo.epSquare = cs; undo.captured = b[cs]; b[cs] = EMPTY; }
    if (m.flags === "k") { b[m.to - 1] = b[m.to + 1]; b[m.to + 1] = EMPTY; }
    if (m.flags === "q") { b[m.to + 1] = b[m.to - 2]; b[m.to - 2] = EMPTY; }
    var t = typeOf(m.piece);
    if (t === "k") {
      if (us === WHITE) { this.kingW = m.to; this.castling.K = this.castling.Q = false; }
      else { this.kingB = m.to; this.castling.k = this.castling.q = false; }
    }
    var corners = { 119: "K", 112: "Q", 7: "k", 0: "q" };
    if (corners[m.from] !== undefined) this.castling[corners[m.from]] = false;
    if (corners[m.to] !== undefined) this.castling[corners[m.to]] = false;
    this.ep = m.flags === "b" ? (m.from + m.to) / 2 : -1;
    this.half = (t === "p" || m.captured) ? 0 : this.half + 1;
    if (us === BLACK) this.full++;
    this.turn = other(us);
    return undo;
  };

  Game.prototype._unmake = function (u) {
    var m = u.m, b = this.board;
    this.turn = other(this.turn);
    b[m.from] = m.piece;
    b[m.to] = m.flags === "e" ? EMPTY : u.captured;
    if (m.flags === "e") b[u.epSquare] = u.captured;
    if (m.flags === "k") { b[m.to + 1] = b[m.to - 1]; b[m.to - 1] = EMPTY; }
    if (m.flags === "q") { b[m.to - 2] = b[m.to + 1]; b[m.to + 1] = EMPTY; }
    this.castling = u.castling; this.ep = u.ep; this.half = u.half; this.full = u.full;
    this.kingW = u.kingW; this.kingB = u.kingB;
  };

  Game.prototype.moves = function (opts) {
    opts = opts || {};
    var only = opts.square !== undefined ? (typeof opts.square === "string" ? sq(opts.square) : opts.square) : undefined;
    var out = [], us = this.turn;
    var pseudo = this._pseudo(only);
    for (var i = 0; i < pseudo.length; i++) {
      var u = this._make(pseudo[i]);
      if (!this.inCheck(us)) out.push(pseudo[i]);
      this._unmake(u);
    }
    if (opts.verbose === false) return out;
    var self = this;
    return out.map(function (m) { return self._decorate(m, out); });
  };

  Game.prototype._decorate = function (m, all) {
    var d = { from: name(m.from), to: name(m.to), piece: typeOf(m.piece), color: colorOf(m.piece), flags: m.flags,
              captured: m.captured ? typeOf(m.captured) : undefined, promotion: m.promotion, _raw: m };
    d.uci = d.from + d.to + (m.promotion || "");
    d.san = this._san(m, all);
    return d;
  };

  Game.prototype._san = function (m, all) {
    var s;
    if (m.flags === "k") s = "O-O";
    else if (m.flags === "q") s = "O-O-O";
    else {
      var t = typeOf(m.piece);
      if (t === "p") {
        s = m.captured ? name(m.from)[0] + "x" + name(m.to) : name(m.to);
        if (m.promotion) s += "=" + m.promotion.toUpperCase();
      } else {
        var amb = all.filter(function (o) { return o !== m && o.to === m.to && o.piece === m.piece && o.from !== m.from; });
        var dis = "";
        if (amb.length) {
          var sameFile = amb.some(function (o) { return file(o.from) === file(m.from); });
          var sameRank = amb.some(function (o) { return rank(o.from) === rank(m.from); });
          if (!sameFile) dis = name(m.from)[0];
          else if (!sameRank) dis = name(m.from)[1];
          else dis = name(m.from);
        }
        s = t.toUpperCase() + dis + (m.captured ? "x" : "") + name(m.to);
      }
    }
    var u = this._make(m);
    if (this.inCheck()) s += this.moves({ verbose: false }).length ? "+" : "#";
    this._unmake(u);
    return s;
  };

  Game.prototype.move = function (mv) {
    // accepts {from,to,promotion}, a UCI string "e2e4"/"e7e8q" or SAN "Nf3"
    var legal = this.moves();
    var found = null;
    if (typeof mv === "string") {
      var clean = mv.replace(/[+#!?]/g, "");
      found = legal.find(function (m) { return m.uci === mv || m.san.replace(/[+#]/g, "") === clean; });
      if (!found && /^[a-h][1-8][a-h][1-8]$/.test(mv)) found = legal.find(function (m) { return m.uci === mv + "q"; });
    } else if (mv) {
      found = legal.find(function (m) { return m.from === mv.from && m.to === mv.to && (!m.promotion || m.promotion === (mv.promotion || "q")); });
    }
    if (!found) return null;
    var u = this._make(found._raw);
    u.san = found.san; u.uci = found.uci;
    this.history.push(u);
    var k = this.key();
    this.positions[k] = (this.positions[k] || 0) + 1;
    return found;
  };

  Game.prototype.undo = function () {
    var u = this.history.pop();
    if (!u) return null;
    var k = this.key();
    this.positions[k]--;
    if (!this.positions[k]) delete this.positions[k];
    this._unmake(u);
    return u;
  };

  Game.prototype.insufficientMaterial = function () {
    var pieces = [], bishops = [];
    for (var i = 0; i < 128; i++) {
      if (i & 0x88) { i += 7; continue; }
      var p = this.board[i];
      if (!p || typeOf(p) === "k") continue;
      pieces.push(typeOf(p));
      if (typeOf(p) === "b") bishops.push((rank(i) + file(i)) % 2);
    }
    if (pieces.length === 0) return true;
    if (pieces.length === 1 && (pieces[0] === "n" || pieces[0] === "b")) return true;
    if (pieces.every(function (t) { return t === "b"; }) && bishops.every(function (c) { return c === bishops[0]; })) return true;
    return false;
  };

  Game.prototype.isCheckmate = function () { return this.inCheck() && this.moves({ verbose: false }).length === 0; };
  Game.prototype.isStalemate = function () { return !this.inCheck() && this.moves({ verbose: false }).length === 0; };
  Game.prototype.isThreefold = function () { return (this.positions[this.key()] || 0) >= 3; };
  Game.prototype.isFiftyMove = function () { return this.half >= 100; };
  Game.prototype.status = function () {
    if (this.isCheckmate()) return { over: true, result: this.turn === WHITE ? "0-1" : "1-0", reason: "checkmate" };
    if (this.isStalemate()) return { over: true, result: "1/2-1/2", reason: "stalemate" };
    if (this.insufficientMaterial()) return { over: true, result: "1/2-1/2", reason: "insufficient material" };
    if (this.isThreefold()) return { over: true, result: "1/2-1/2", reason: "threefold repetition" };
    if (this.isFiftyMove()) return { over: true, result: "1/2-1/2", reason: "fifty-move rule" };
    return { over: false, check: this.inCheck() };
  };

  Game.prototype.perft = function (depth) {
    if (depth === 0) return 1;
    var ms = this.moves({ verbose: false }), n = 0;
    if (depth === 1) return ms.length;
    for (var i = 0; i < ms.length; i++) { var u = this._make(ms[i]); n += this.perft(depth - 1); this._unmake(u); }
    return n;
  };

  // ------------------------------------------------------------- evaluation
  // Simple piece-square tables (white's perspective, rank 8 first).
  var PST = {
    p: [0,0,0,0,0,0,0,0, 50,50,50,50,50,50,50,50, 10,10,20,30,30,20,10,10, 5,5,10,25,25,10,5,5, 0,0,0,20,20,0,0,0, 5,-5,-10,0,0,-10,-5,5, 5,10,10,-20,-20,10,10,5, 0,0,0,0,0,0,0,0],
    n: [-50,-40,-30,-30,-30,-30,-40,-50, -40,-20,0,0,0,0,-20,-40, -30,0,10,15,15,10,0,-30, -30,5,15,20,20,15,5,-30, -30,0,15,20,20,15,0,-30, -30,5,10,15,15,10,5,-30, -40,-20,0,5,5,0,-20,-40, -50,-40,-30,-30,-30,-30,-40,-50],
    b: [-20,-10,-10,-10,-10,-10,-10,-20, -10,0,0,0,0,0,0,-10, -10,0,5,10,10,5,0,-10, -10,5,5,10,10,5,5,-10, -10,0,10,10,10,10,0,-10, -10,10,10,10,10,10,10,-10, -10,5,0,0,0,0,5,-10, -20,-10,-10,-10,-10,-10,-10,-20],
    r: [0,0,0,0,0,0,0,0, 5,10,10,10,10,10,10,5, -5,0,0,0,0,0,0,-5, -5,0,0,0,0,0,0,-5, -5,0,0,0,0,0,0,-5, -5,0,0,0,0,0,0,-5, -5,0,0,0,0,0,0,-5, 0,0,0,5,5,0,0,0],
    q: [-20,-10,-10,-5,-5,-10,-10,-20, -10,0,0,0,0,0,0,-10, -10,0,5,5,5,5,0,-10, -5,0,5,5,5,5,0,-5, 0,0,5,5,5,5,0,-5, -10,5,5,5,5,5,0,-10, -10,0,5,0,0,0,0,-10, -20,-10,-10,-5,-5,-10,-10,-20],
    k: [-30,-40,-40,-50,-50,-40,-40,-30, -30,-40,-40,-50,-50,-40,-40,-30, -30,-40,-40,-50,-50,-40,-40,-30, -30,-40,-40,-50,-50,-40,-40,-30, -20,-30,-30,-40,-40,-30,-30,-20, -10,-20,-20,-20,-20,-20,-20,-10, 20,20,0,0,0,0,20,20, 20,30,10,0,0,10,30,20]
  };

  // Static evaluation in centipawns from the side to move's point of view.
  Game.prototype.evaluate = function () {
    var score = 0;
    for (var i = 0; i < 128; i++) {
      if (i & 0x88) { i += 7; continue; }
      var p = this.board[i];
      if (!p) continue;
      var t = typeOf(p), w = colorOf(p) === WHITE;
      var idx = w ? rank(i) * 8 + file(i) : (7 - rank(i)) * 8 + file(i);
      var v = VALUE[t] + PST[t][idx];
      score += w ? v : -v;
    }
    return this.turn === WHITE ? score : -score;
  };

  var MATE = 100000;

  function orderMoves(ms) {
    return ms.sort(function (a, b) {
      var va = (a.captured ? 10 * VALUE[typeOf(a.captured)] - VALUE[typeOf(a.piece)] : 0) + (a.promotion ? 800 : 0);
      var vb = (b.captured ? 10 * VALUE[typeOf(b.captured)] - VALUE[typeOf(b.piece)] : 0) + (b.promotion ? 800 : 0);
      return vb - va;
    });
  }

  function Searcher(game, limits) {
    this.g = game; this.nodes = 0;
    this.maxNodes = (limits && limits.nodes) || 200000;
    this.deadline = Date.now() + ((limits && limits.ms) || 1500);
    this.stopped = false;
  }
  Searcher.prototype.timeUp = function () {
    if ((this.nodes & 1023) === 0 && (Date.now() > this.deadline || this.nodes > this.maxNodes)) this.stopped = true;
    return this.stopped;
  };
  Searcher.prototype.quiesce = function (alpha, beta, depth) {
    this.nodes++;
    var stand = this.g.evaluate();
    if (stand >= beta) return beta;
    if (stand > alpha) alpha = stand;
    if (depth <= 0 || this.timeUp()) return alpha;
    var ms = orderMoves(this.g.moves({ verbose: false }).filter(function (m) { return m.captured || m.promotion; }));
    for (var i = 0; i < ms.length; i++) {
      var u = this.g._make(ms[i]);
      var s = -this.quiesce(-beta, -alpha, depth - 1);
      this.g._unmake(u);
      if (s >= beta) return beta;
      if (s > alpha) alpha = s;
    }
    return alpha;
  };
  Searcher.prototype.negamax = function (depth, alpha, beta, ply) {
    this.nodes++;
    var ms = this.g.moves({ verbose: false });
    if (!ms.length) return this.g.inCheck() ? -MATE + ply : 0;
    if (ply > 0 && (this.g.half >= 100 || this.g.insufficientMaterial())) return 0;
    if (depth <= 0) return this.quiesce(alpha, beta, 6);
    orderMoves(ms);
    for (var i = 0; i < ms.length; i++) {
      var u = this.g._make(ms[i]);
      var s = -this.negamax(depth - 1, -beta, -alpha, ply + 1);
      this.g._unmake(u);
      if (this.timeUp()) return alpha;
      if (s >= beta) return beta;
      if (s > alpha) alpha = s;
    }
    return alpha;
  };
  // Returns scored root moves (best first) after iterative deepening.
  Searcher.prototype.rootScores = function (maxDepth) {
    var g = this.g;
    var root = orderMoves(g.moves({ verbose: false }));
    var scored = root.map(function (m) { return { m: m, s: 0 }; });
    for (var d = 1; d <= maxDepth; d++) {
      var next = [];
      var alpha = -MATE - 1;
      for (var i = 0; i < scored.length; i++) {
        var u = g._make(scored[i].m);
        var s = -this.negamax(d - 1, -MATE - 1, MATE + 1, 1);
        g._unmake(u);
        if (this.stopped) break;
        next.push({ m: scored[i].m, s: s });
        if (s > alpha) alpha = s;
      }
      if (this.stopped && next.length < scored.length) {
        // keep previous full iteration but promote any move proven better at this depth
        break;
      }
      next.sort(function (a, b) { return b.s - a.s; });
      scored = next;
      this.depth = d;
      if (scored.length && Math.abs(scored[0].s) > MATE - 100) break;
    }
    var self = this;
    return scored.map(function (x) { return { move: g._decorate(x.m, root), score: x.s }; });
  };

  function analyse(game, opts) {
    opts = opts || {};
    var s = new Searcher(game.clone(), { ms: opts.ms || 800, nodes: opts.nodes || 150000 });
    var list = s.rootScores(opts.depth || 3);
    return { moves: list, depth: s.depth || 0, nodes: s.nodes };
  }

  // ------------------------------------------------------------------ bots
  var BOTS = [
    { id: "pip", name: "Pip the Puppy", level: 1, avatar: "🐶", blurb: "Just learned how the pieces move. Loves chasing pieces.",
      depth: 1, noise: 400, blunder: 0.35,
      quips: { start: ["Woof! Let's play!", "I promise not to chew the pieces."], capture: ["Got it! *wags tail*", "Fetch!"],
               lose_piece: ["Hey, that was my favourite piece!", "Ruff..."], check: ["Check! Did I do that right?"], win: ["I won? Best day ever!"],
               lose: ["You win! Good game, have a biscuit."], draw: ["A draw! We both get treats."] } },
    { id: "hoot", name: "Professor Hoot", level: 2, avatar: "🦉", blurb: "A wise owl who sometimes forgets to look behind him.",
      depth: 2, noise: 120, blunder: 0.12,
      quips: { start: ["Hoo-hoo! Shall we begin?"], capture: ["A fine capture, if I say so myself."], lose_piece: ["Hmm, I did not see that coming."],
               check: ["Check! Your king should think carefully."], win: ["Hoo! Experience pays off."], lose: ["Splendid play. I shall study this game."],
               draw: ["A draw: wisdom on both sides."] } },
    { id: "rook", name: "Captain Rookbeard", level: 3, avatar: "🏴‍☠️", blurb: "A pirate who plays solid moves and loves open files.",
      depth: 3, noise: 40, blunder: 0.03,
      quips: { start: ["Arr! Ready yer pieces!"], capture: ["Treasure! Into the chest it goes."], lose_piece: ["Blast! Ye sank one of my ships."],
               check: ["Check, matey!"], win: ["The sea is mine!"], lose: ["Ye've bested me. Fair winds to ye."], draw: ["We split the treasure."] } },
    { id: "nova", name: "Robo Nova", level: 4, avatar: "🤖", blurb: "Calculates deeper. Not a grandmaster, but very careful.",
      depth: 4, noise: 0, blunder: 0,
      quips: { start: ["Systems online. Good luck, human."], capture: ["Material advantage detected."], lose_piece: ["Recalculating..."],
               check: ["Check. Probability of escape: being computed."], win: ["Game complete. Want a rematch?"], lose: ["Error: you were too good. Impressive."],
               draw: ["Draw. Balanced output."] } }
  ];

  function chooseBotMove(game, bot, rng) {
    rng = rng || Math.random;
    var legal = game.moves();
    if (!legal.length) return null;
    if (bot.blunder && rng() < bot.blunder) {
      var caps = legal.filter(function (m) { return m.captured; });
      var pool = caps.length && rng() < 0.6 ? caps : legal;
      return pool[Math.floor(rng() * pool.length)];
    }
    var res = analyse(game, { depth: bot.depth, ms: bot.level >= 4 ? 1500 : 700 });
    var best = res.moves[0].score;
    var near = res.moves.filter(function (x) { return x.score >= best - bot.noise; });
    return near[Math.floor(rng() * near.length)].move;
  }

  // ----------------------------------------------------------------- coach
  // Every statement is derived from the rules engine or a search result.
  function hanging(game, color) {
    var out = [];
    for (var i = 0; i < 128; i++) {
      if (i & 0x88) { i += 7; continue; }
      var p = game.board[i];
      if (!p || colorOf(p) !== color || typeOf(p) === "k") continue;
      var att = game.attackers(i, other(color));
      if (!att.length) continue;
      var def = game.attackers(i, color);
      var cheapest = Math.min.apply(null, att.map(function (a) { return VALUE[typeOf(a.piece)] || 10000; }));
      if (!def.length || cheapest < VALUE[typeOf(p)]) out.push({ square: name(i), piece: typeOf(p) });
    }
    return out;
  }

  function coachMove(before, move, opts) {
    opts = opts || {};
    var notes = [];
    var mover = before.turn;
    var pre = analyse(before, { depth: opts.depth || 2, ms: opts.ms || 600 });
    if (!pre.moves.length) return notes;
    var best = pre.moves[0];
    var played = pre.moves.find(function (x) { return x.move.uci === move.uci; });
    var playedScore = played ? played.score : best.score;
    var loss = best.score - playedScore;
    var after = before.clone(); after.move(move.uci);
    if (best.score > MATE - 100 && loss > 0) {
      notes.push({ kind: "missed", squares: [best.move.from, best.move.to],
                   text: "There was a checkmate: " + best.move.san + ". Look for checks first!" });
    } else if (loss >= 150) {
      // show the refutation found by search
      var reply = analyse(after, { depth: 2, ms: 400 }).moves[0];
      var txt = "Careful: this move may lose material.";
      if (reply) txt += " Your opponent can answer " + reply.move.san + (reply.move.captured ? ", capturing your " + NAMES[reply.move.captured] : "") + ".";
      txt += " A stronger idea was " + best.move.san + ".";
      notes.push({ kind: "mistake", squares: reply ? [reply.move.from, reply.move.to] : [], text: txt });
    } else if (loss <= 20 && pre.moves.length > 1) {
      notes.push({ kind: "good", squares: [move.from, move.to], text: "Good move. It's as strong as the best move I found." });
    }
    if (move.captured) {
      var wasHanging = hanging(before, other(mover)).some(function (h) { return h.square === move.to; });
      if (wasHanging && loss < 150) notes.push({ kind: "good", squares: [move.to], text: "You captured an unprotected " + NAMES[move.captured] + "." });
    }
    if (move.flags === "k" || move.flags === "q") notes.push({ kind: "idea", squares: [move.to], text: "Castling keeps your king safe and brings a rook into play." });
    if (before.full <= 10 && (move.piece === "n" || move.piece === "b") && (move.from[1] === "1" || move.from[1] === "8"))
      notes.push({ kind: "idea", squares: [move.to], text: "Developing a knight or bishop early is a key opening principle." });
    var hangs = hanging(after, mover).filter(function (h) { return VALUE[h.piece] >= 300; });
    if (hangs.length && loss >= 150) notes.push({ kind: "warning", squares: [hangs[0].square], text: "Your " + NAMES[hangs[0].piece] + " on " + hangs[0].square + " is not safe." });
    if (after.inCheck() && !after.isCheckmate()) notes.push({ kind: "idea", squares: [], text: "Check! Your opponent must deal with the threat to their king." });
    return notes.slice(0, 3);
  }

  // Puzzle goal checking (used both in the browser and by the verifier script).
  function puzzleMoveOk(fen, uci, goal) {
    var g = new Game(fen);
    var m = g.move(uci);
    if (!m) return false;
    if (goal === "mate1") return g.isCheckmate();
    return false;
  }

  var api = { Game: Game, START: START, BOTS: BOTS, VALUE: VALUE, NAMES: NAMES, analyse: analyse, chooseBotMove: chooseBotMove,
              coachMove: coachMove, hanging: hanging, puzzleMoveOk: puzzleMoveOk, MATE: MATE, sq: sq, name: name };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.ILPChess = api;
})(typeof self !== "undefined" ? self : this);

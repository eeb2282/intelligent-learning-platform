/*
 * ILP Chess engine: rules, search and bots.
 * Original code for the Intelligent Learning Platform (no third-party engine).
 * Rules follow the FIDE Laws of Chess for: legal moves, castling, en passant,
 * promotion, check, checkmate, stalemate, fifty-move rule, threefold repetition
 * and insufficient material (K v K, K+minor v K, bishops all on one colour).
 * Strength labels are internal levels, NOT Elo ratings.
 *
 * Coaching / explanations live in chess-coach.js: this file states only rules
 * facts and search results (Charter §14: rules and evaluation are kept separate
 * from personality and explanation).
 *
 * Reliability notes (see tests_js/*.test.js):
 *  - perft-verified against the standard suite (start, Kiwipete, positions 3-6)
 *    and edge-case positions (en passant pins, castling, promotions, stalemate);
 *  - a Zobrist hash is updated incrementally by every make/unmake and checked
 *    against a from-scratch hash in the randomized self-play fuzz test;
 *  - every search is bounded by a node and a time budget (iterative deepening),
 *    so a bot always answers, and answers quickly.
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

  // ------------------------------------------------------------ Zobrist keys
  // Two 32-bit lanes from a fixed-seed xorshift, so hashes are reproducible.
  var PIECE_INDEX = { P: 0, N: 1, B: 2, R: 3, Q: 4, K: 5, p: 6, n: 7, b: 8, r: 9, q: 10, k: 11 };
  var ZL = [], ZH = [], ZC_L = [], ZC_H = [], ZE_L = [], ZE_H = [], ZS_L, ZS_H;
  (function () {
    var x = 0x9E3779B9 | 0;
    function rnd() { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; return x | 0; }
    for (var i = 0; i < 12 * 128; i++) { ZL.push(rnd()); ZH.push(rnd()); }
    for (var c = 0; c < 16; c++) { ZC_L.push(rnd()); ZC_H.push(rnd()); }
    for (var f = 0; f < 8; f++) { ZE_L.push(rnd()); ZE_H.push(rnd()); }
    ZS_L = rnd(); ZS_H = rnd();
  })();
  function castleIndex(c) { return (c.K ? 1 : 0) | (c.Q ? 2 : 0) | (c.k ? 4 : 0) | (c.q ? 8 : 0); }

  function Game(fen) { this.load(fen || START); }

  // Loads and validates a FEN. Illegal positions are rejected; castling rights
  // and the en passant square are normalised to what the position allows.
  Game.prototype.load = function (fen) {
    if (typeof fen !== "string") throw new Error("bad fen");
    var parts = fen.trim().split(/\s+/);
    if (parts.length < 4 || parts.length > 6) throw new Error("bad fen");
    this.board = new Array(128).fill(EMPTY);
    var rows = parts[0].split("/");
    if (rows.length !== 8) throw new Error("bad fen");
    var kings = { w: 0, b: 0 };
    for (var r = 0; r < 8; r++) {
      var f = 0;
      for (var i = 0; i < rows[r].length; i++) {
        var ch = rows[r][i];
        if (/[1-8]/.test(ch)) { f += parseInt(ch, 10); if (f > 8) throw new Error("bad fen"); continue; }
        if (!/[pnbrqkPNBRQK]/.test(ch) || f > 7) throw new Error("bad fen");
        if ((ch === "p" || ch === "P") && (r === 0 || r === 7)) throw new Error("bad fen: pawn on back rank");
        this.board[r * 16 + f] = ch;
        if (ch === "K") { this.kingW = r * 16 + f; kings.w++; }
        if (ch === "k") { this.kingB = r * 16 + f; kings.b++; }
        f++;
      }
      if (f !== 8) throw new Error("bad fen");
    }
    if (kings.w !== 1 || kings.b !== 1) throw new Error("bad fen: kings");
    if (parts[1] !== "w" && parts[1] !== "b") throw new Error("bad fen: side");
    this.turn = parts[1];
    if (!/^(-|K?Q?k?q?)$/.test(parts[2]) || parts[2] === "") throw new Error("bad fen: castling");
    var b = this.board;
    this.castling = {
      K: parts[2].indexOf("K") >= 0 && b[116] === "K" && b[119] === "R",
      Q: parts[2].indexOf("Q") >= 0 && b[116] === "K" && b[112] === "R",
      k: parts[2].indexOf("k") >= 0 && b[4] === "k" && b[7] === "r",
      q: parts[2].indexOf("q") >= 0 && b[4] === "k" && b[0] === "r"
    };
    this.ep = -1;
    if (parts[3] !== "-") {
      if (!/^[a-h][36]$/.test(parts[3])) throw new Error("bad fen: en passant");
      var e = sq(parts[3]);
      // Valid only if the opponent's pawn has just made a double step past it.
      var pawnSq = this.turn === WHITE ? e + 16 : e - 16, fromSq = this.turn === WHITE ? e - 16 : e + 16;
      var wantRank = this.turn === WHITE ? 2 : 5;
      if (rank(e) === wantRank && b[pawnSq] === (this.turn === WHITE ? "p" : "P") && !b[e] && !b[fromSq]) this.ep = e;
    }
    var half = parts.length > 4 ? parts[4] : "0", full = parts.length > 5 ? parts[5] : "1";
    if (!/^\d+$/.test(half) || !/^\d+$/.test(full)) throw new Error("bad fen: counters");
    this.half = parseInt(half, 10);
    this.full = Math.max(1, parseInt(full, 10));
    // The side that just moved may not be in check (its king could be captured).
    // The side that just moved may not be in check. Such a position is illegal;
    // it still loads (so content tools can report it) but is flagged, and the
    // move generator never produces a king capture.
    this.illegal = this.attacked(this.turn === WHITE ? this.kingB : this.kingW, this.turn) ? "king can be captured" : null;
    this._rehash();
    this.history = [];
    this.stack = [this.hash()];
    this.positions = {};
    this.positions[this.key()] = 1;
    return this;
  };

  Game.prototype.clone = function () {
    var g = Object.create(Game.prototype);
    g.board = this.board.slice();
    g.turn = this.turn; g.kingW = this.kingW; g.kingB = this.kingB;
    g.castling = this.castling; // castling objects are never mutated after creation
    g.ep = this.ep; g.half = this.half; g.full = this.full; g.illegal = this.illegal;
    g.hlo = this.hlo; g.hhi = this.hhi; g.epf = this.epf;
    g.history = this.history.slice();
    g.stack = this.stack.slice();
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

  // ------------------------------------------------------------------ hashing
  // File of the en passant square if a pawn of the side to move stands next to
  // the double-stepped pawn (a pseudo-legal capture exists), else -1.
  Game.prototype._epFile = function () {
    if (this.ep < 0) return -1;
    var pawn = this.turn === WHITE ? "P" : "p";
    var at = this.turn === WHITE ? this.ep + 16 : this.ep - 16;
    var l = at - 1, r = at + 1;
    if ((!(l & 0x88) && this.board[l] === pawn) || (!(r & 0x88) && this.board[r] === pawn)) return file(this.ep);
    return -1;
  };
  // From-scratch Zobrist hash (used on load and by tests to check the incremental one).
  Game.prototype.computeHash = function () {
    var lo = 0, hi = 0;
    for (var i = 0; i < 128; i++) {
      if (i & 0x88) { i += 7; continue; }
      var p = this.board[i];
      if (p) { var k = PIECE_INDEX[p] * 128 + i; lo ^= ZL[k]; hi ^= ZH[k]; }
    }
    var ci = castleIndex(this.castling);
    lo ^= ZC_L[ci]; hi ^= ZC_H[ci];
    var ef = this._epFile();
    if (ef >= 0) { lo ^= ZE_L[ef]; hi ^= ZE_H[ef]; }
    if (this.turn === BLACK) { lo ^= ZS_L; hi ^= ZS_H; }
    return { lo: lo | 0, hi: hi | 0, epf: ef };
  };
  Game.prototype._rehash = function () { var h = this.computeHash(); this.hlo = h.lo; this.hhi = h.hi; this.epf = h.epf; };
  // 53-bit position hash (fits exactly in a JS number).
  Game.prototype.hash = function () { return (this.hhi & 0x1FFFFF) * 4294967296 + (this.hlo >>> 0); };

  // Repetition key for the threefold rule: placement, side, castling rights and
  // the en passant square only when an en passant capture is actually legal.
  Game.prototype.key = function () {
    var f = this.fen().split(" ");
    var ep = "-";
    if (this._epFile() >= 0) {
      var self = this;
      if (this._pseudo().some(function (m) { return m.flags === "e" && self._legal(m); })) ep = name(this.ep);
    }
    return f[0] + " " + f[1] + " " + f[2] + " " + ep;
  };

  // ------------------------------------------------------------------ attacks
  // Is square s attacked by colour `by`? Looks outward from s (fast reverse lookup).
  Game.prototype.attacked = function (s, by) {
    var b = this.board, x, p, d;
    var P = by === WHITE ? "P" : "p", N = by === WHITE ? "N" : "n", K = by === WHITE ? "K" : "k";
    var B = by === WHITE ? "B" : "b", R = by === WHITE ? "R" : "r", Q = by === WHITE ? "Q" : "q";
    if (by === WHITE) {
      x = s + 15; if (!(x & 0x88) && b[x] === P) return true;
      x = s + 17; if (!(x & 0x88) && b[x] === P) return true;
    } else {
      x = s - 15; if (!(x & 0x88) && b[x] === P) return true;
      x = s - 17; if (!(x & 0x88) && b[x] === P) return true;
    }
    for (d = 0; d < 8; d++) {
      x = s + N_OFF[d]; if (!(x & 0x88) && b[x] === N) return true;
      x = s + K_OFF[d]; if (!(x & 0x88) && b[x] === K) return true;
    }
    for (d = 0; d < 4; d++) {
      x = s + B_OFF[d];
      while (!(x & 0x88)) { p = b[x]; if (p) { if (p === B || p === Q) return true; break; } x += B_OFF[d]; }
      x = s + R_OFF[d];
      while (!(x & 0x88)) { p = b[x]; if (p) { if (p === R || p === Q) return true; break; } x += R_OFF[d]; }
    }
    return false;
  };

  // Every piece of colour `by` that attacks square s (pins ignored, as in "attacks").
  Game.prototype.attackers = function (s, by) {
    var out = [], b = this.board, x, p, d;
    var up = by === WHITE;
    function mine(p) { return p && (up ? p === p.toUpperCase() : p === p.toLowerCase()); }
    var pawnFrom = up ? [s + 15, s + 17] : [s - 15, s - 17];
    pawnFrom.forEach(function (x) { if (!(x & 0x88) && mine(b[x]) && typeOf(b[x]) === "p") out.push({ square: x, piece: b[x] }); });
    for (d = 0; d < 8; d++) {
      x = s + N_OFF[d]; if (!(x & 0x88) && mine(b[x]) && typeOf(b[x]) === "n") out.push({ square: x, piece: b[x] });
      x = s + K_OFF[d]; if (!(x & 0x88) && mine(b[x]) && typeOf(b[x]) === "k") out.push({ square: x, piece: b[x] });
    }
    for (d = 0; d < 8; d++) {
      var off = K_OFF[d], diag = B_OFF.indexOf(off) >= 0;
      x = s + off;
      while (!(x & 0x88)) {
        p = b[x];
        if (p) { var t = typeOf(p); if (mine(p) && (t === "q" || (diag ? t === "b" : t === "r"))) out.push({ square: x, piece: p }); break; }
        x += off;
      }
    }
    return out;
  };

  Game.prototype.inCheck = function (c) {
    c = c || this.turn;
    return this.attacked(c === WHITE ? this.kingW : this.kingB, other(c));
  };

  // -------------------------------------------------------------- generation
  // Pseudo-legal moves (may leave own king in check). onlySquare limits the origin.
  // capturesOnly limits to captures and promotions (quiescence search).
  Game.prototype._pseudo = function (onlySquare, capturesOnly) {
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
          if (!capturesOnly || rank(one) === lastRank) this._addPawn(moves, i, one, p, null, "n", lastRank);
          var two = one + dir;
          if (!capturesOnly && rank(i) === startRank && !b[two]) moves.push({ from: i, to: two, piece: p, flags: "b" });
        }
        for (var c = 0; c < 2; c++) {
          var to = i + (c ? dir + 1 : dir - 1);
          if (to & 0x88) continue;
          if (b[to] && colorOf(b[to]) === them) { if (typeOf(b[to]) !== "k") this._addPawn(moves, i, to, p, b[to], "c", lastRank); }
          else if (to === this.ep) moves.push({ from: i, to: to, piece: p, captured: us === WHITE ? "p" : "P", flags: "e" });
        }
        continue;
      }
      var offs = t === "n" ? N_OFF : t === "b" ? B_OFF : t === "r" ? R_OFF : K_OFF;
      var slide = t === "b" || t === "r" || t === "q";
      for (var d = 0; d < offs.length; d++) {
        var dest = i + offs[d];
        while (!(dest & 0x88)) {
          if (b[dest]) {
            if (colorOf(b[dest]) === them && typeOf(b[dest]) !== "k") moves.push({ from: i, to: dest, piece: p, captured: b[dest], flags: "c" });
            break;
          }
          if (!capturesOnly) moves.push({ from: i, to: dest, piece: p, flags: "n" });
          if (!slide) break;
          dest += offs[d];
        }
      }
      if (t === "k" && !capturesOnly) {
        var home = us === WHITE ? 116 : 4;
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

  var CORNER = { 119: "K", 112: "Q", 7: "k", 0: "q" };

  Game.prototype._make = function (m) {
    var b = this.board, us = this.turn;
    var undo = { m: m, castling: this.castling, ep: this.ep, half: this.half, full: this.full,
                 kingW: this.kingW, kingB: this.kingB, captured: b[m.to], hlo: this.hlo, hhi: this.hhi, epf: this.epf };
    var lo = this.hlo, hi = this.hhi, k;
    var moved = b[m.from], placed = m.promotion ? (us === WHITE ? m.promotion.toUpperCase() : m.promotion) : moved;
    k = PIECE_INDEX[moved] * 128 + m.from; lo ^= ZL[k]; hi ^= ZH[k];
    if (b[m.to]) { k = PIECE_INDEX[b[m.to]] * 128 + m.to; lo ^= ZL[k]; hi ^= ZH[k]; }
    k = PIECE_INDEX[placed] * 128 + m.to; lo ^= ZL[k]; hi ^= ZH[k];
    b[m.to] = placed;
    b[m.from] = EMPTY;
    if (m.flags === "e") {
      var cs = us === WHITE ? m.to + 16 : m.to - 16;
      undo.epSquare = cs; undo.captured = b[cs];
      k = PIECE_INDEX[b[cs]] * 128 + cs; lo ^= ZL[k]; hi ^= ZH[k];
      b[cs] = EMPTY;
    }
    if (m.flags === "k" || m.flags === "q") {
      var rf = m.flags === "k" ? m.to + 1 : m.to - 2, rt = m.flags === "k" ? m.to - 1 : m.to + 1, rk = b[rf];
      k = PIECE_INDEX[rk] * 128 + rf; lo ^= ZL[k]; hi ^= ZH[k];
      k = PIECE_INDEX[rk] * 128 + rt; lo ^= ZL[k]; hi ^= ZH[k];
      b[rt] = rk; b[rf] = EMPTY;
    }
    var t = typeOf(m.piece);
    if (t === "k") { if (us === WHITE) this.kingW = m.to; else this.kingB = m.to; }
    var c = this.castling;
    if (c.K || c.Q || c.k || c.q) {
      var nK = c.K, nQ = c.Q, nk = c.k, nq = c.q;
      if (t === "k") { if (us === WHITE) nK = nQ = false; else nk = nq = false; }
      var cf = CORNER[m.from], ct = CORNER[m.to];
      if (cf === "K" || ct === "K") nK = false;
      if (cf === "Q" || ct === "Q") nQ = false;
      if (cf === "k" || ct === "k") nk = false;
      if (cf === "q" || ct === "q") nq = false;
      if (nK !== c.K || nQ !== c.Q || nk !== c.k || nq !== c.q) {
        var nc = { K: nK, Q: nQ, k: nk, q: nq };
        var oi = castleIndex(c), ni = castleIndex(nc);
        lo ^= ZC_L[oi] ^ ZC_L[ni]; hi ^= ZC_H[oi] ^ ZC_H[ni];
        this.castling = nc; // fresh object: stored undo objects are never mutated
      }
    }
    if (this.epf >= 0) { lo ^= ZE_L[this.epf]; hi ^= ZE_H[this.epf]; }
    this.ep = m.flags === "b" ? (m.from + m.to) / 2 : -1;
    this.half = (t === "p" || m.captured) ? 0 : this.half + 1;
    if (us === BLACK) this.full++;
    this.turn = other(us);
    lo ^= ZS_L; hi ^= ZS_H;
    var ef = this.ep >= 0 ? this._epFile() : -1;
    if (ef >= 0) { lo ^= ZE_L[ef]; hi ^= ZE_H[ef]; }
    this.epf = ef; this.hlo = lo | 0; this.hhi = hi | 0;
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
    this.hlo = u.hlo; this.hhi = u.hhi; this.epf = u.epf;
  };

  // Is a pseudo-legal move legal (does not leave the mover's king attacked)?
  Game.prototype._legal = function (m) {
    var us = this.turn, u = this._make(m);
    var ok = !this.attacked(us === WHITE ? this.kingW : this.kingB, other(us));
    this._unmake(u);
    return ok;
  };

  Game.prototype.hasLegalMove = function () {
    var ps = this._pseudo();
    for (var i = 0; i < ps.length; i++) if (this._legal(ps[i])) return true;
    return false;
  };

  Game.prototype.moves = function (opts) {
    opts = opts || {};
    var only = opts.square !== undefined ? (typeof opts.square === "string" ? sq(opts.square) : opts.square) : undefined;
    var out = [];
    var pseudo = this._pseudo(only);
    for (var i = 0; i < pseudo.length; i++) if (this._legal(pseudo[i])) out.push(pseudo[i]);
    if (opts.verbose === false) return out;
    var self = this;
    var all = only === undefined ? out : this.moves({ verbose: false });
    return out.map(function (m) { return self._decorate(m, all); });
  };

  Game.prototype._decorate = function (m, all) {
    var d = { from: name(m.from), to: name(m.to), piece: typeOf(m.piece), color: colorOf(m.piece), flags: m.flags,
              captured: m.captured ? typeOf(m.captured) : undefined, promotion: m.promotion, _raw: m };
    d.uci = d.from + d.to + (m.promotion || "");
    d.san = this._san(m, all || this.moves({ verbose: false }));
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
    if (this.inCheck()) s += this.hasLegalMove() ? "+" : "#";
    this._unmake(u);
    return s;
  };

  // Finds the legal move matching {from,to,promotion}, a UCI string ("e2e4", "e7e8q")
  // or SAN ("Nf3"). Returns the decorated move or null. Does not change the position.
  Game.prototype.findMove = function (mv) {
    var legal = this.moves({ verbose: false }), raw = null, self = this;
    if (typeof mv === "string") {
      var uci = /^([a-h][1-8])([a-h][1-8])([qrbn]?)$/.exec(mv);
      if (uci) {
        var f = sq(uci[1]), t = sq(uci[2]), pr = uci[3] || undefined;
        raw = legal.find(function (m) { return m.from === f && m.to === t && m.promotion === pr; }) ||
              (!pr ? legal.find(function (m) { return m.from === f && m.to === t && m.promotion === "q"; }) : null) || null;
      }
      if (!raw) {
        var clean = mv.replace(/[+#!?]/g, "").replace(/^0-0-0$/, "O-O-O").replace(/^0-0$/, "O-O");
        raw = legal.find(function (m) { return self._san(m, legal).replace(/[+#]/g, "") === clean; }) || null;
      }
    } else if (mv && typeof mv.from === "string" && typeof mv.to === "string") {
      var a = sq(mv.from), z = sq(mv.to);
      raw = legal.find(function (m) { return m.from === a && m.to === z && (!m.promotion || m.promotion === (mv.promotion || "q")); }) || null;
    }
    return raw ? this._decorate(raw, legal) : null;
  };

  Game.prototype.move = function (mv) {
    var found = this.findMove(mv);
    if (!found) return null;
    var u = this._make(found._raw);
    u.san = found.san; u.uci = found.uci;
    this.history.push(u);
    this.stack.push(this.hash());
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
    this.stack.pop();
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

  Game.prototype.isCheckmate = function () { return this.inCheck() && !this.hasLegalMove(); };
  Game.prototype.isStalemate = function () { return !this.inCheck() && !this.hasLegalMove(); };
  Game.prototype.isThreefold = function () { return (this.positions[this.key()] || 0) >= 3; };
  Game.prototype.isFiftyMove = function () { return this.half >= 100; };
  // Checkmate takes precedence over the fifty-move rule (FIDE 9.3).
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
    var ps = this._pseudo(), n = 0, us = this.turn;
    for (var i = 0; i < ps.length; i++) {
      var u = this._make(ps[i]);
      if (!this.attacked(us === WHITE ? this.kingW : this.kingB, other(us))) n += depth === 1 ? 1 : this.perft(depth - 1);
      this._unmake(u);
    }
    return n;
  };

  // Material only (no square bonuses), from white's point of view, in centipawns.
  Game.prototype.material = function () {
    var s = 0;
    for (var i = 0; i < 128; i++) {
      if (i & 0x88) { i += 7; continue; }
      var p = this.board[i];
      if (p) s += colorOf(p) === WHITE ? VALUE[typeOf(p)] : -VALUE[typeOf(p)];
    }
    return s;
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

  function moveValue(m) {
    return (m.captured ? 10 * VALUE[typeOf(m.captured)] - VALUE[typeOf(m.piece)] : 0) + (m.promotion ? 800 : 0);
  }
  function orderMoves(ms) {
    // Stable sort, captures by most valuable victim / least valuable attacker.
    return ms.sort(function (a, b) { return moveValue(b) - moveValue(a); });
  }

  // limits: {ms, nodes}. Depth 1 always completes (within a hard cap of 3x the
  // budget), so a move is always backed by at least a one-ply search.
  function Searcher(game, limits) {
    limits = limits || {};
    this.g = game; this.nodes = 0;
    this.maxNodes = limits.nodes || 200000;
    this.ms = limits.ms || 1500;
    this.start = Date.now();
    this.deadline = this.start + this.ms;
    this.hardDeadline = this.start + 3 * this.ms + 50;
    this.stopped = false;
    this.iter = 1;
    this.pv = [];
    this.path = game.stack ? game.stack.slice() : [game.hash()];
  }
  Searcher.prototype.timeUp = function () {
    if (this.stopped) return true;
    if ((this.nodes & 255) === 0) {
      var now = Date.now();
      if (this.iter > 1 ? (now > this.deadline || this.nodes > this.maxNodes) : now > this.hardDeadline) this.stopped = true;
    }
    return this.stopped;
  };
  // Draw by repetition inside the search: the position already occurred since the
  // last capture or pawn move (on the game record or on the current search path).
  Searcher.prototype.repeated = function () {
    var p = this.path, h = p[p.length - 1], lim = Math.max(0, p.length - 1 - this.g.half);
    for (var i = p.length - 3; i >= lim; i -= 2) if (p[i] === h) return true;
    return false;
  };
  Searcher.prototype.quiesce = function (alpha, beta, depth, ply) {
    this.nodes++;
    this.pv[ply] = [];
    var stand = this.g.evaluate();
    if (stand >= beta) return beta;
    if (stand > alpha) alpha = stand;
    if (depth <= 0 || this.timeUp()) return alpha;
    var g = this.g, us = g.turn;
    var ms = orderMoves(g._pseudo(undefined, true));
    for (var i = 0; i < ms.length; i++) {
      var u = g._make(ms[i]);
      if (g.attacked(us === WHITE ? g.kingW : g.kingB, other(us))) { g._unmake(u); continue; }
      var s = -this.quiesce(-beta, -alpha, depth - 1, ply + 1);
      g._unmake(u);
      if (s >= beta) return beta;
      if (s > alpha) { alpha = s; this.pv[ply] = [ms[i]].concat(this.pv[ply + 1] || []); }
    }
    return alpha;
  };
  Searcher.prototype.negamax = function (depth, alpha, beta, ply) {
    this.nodes++;
    this.pv[ply] = [];
    var g = this.g, us = g.turn;
    // Order of checks: checkmate/stalemate first, then draws, then the horizon.
    if (depth <= 0) {
      if (!g.hasLegalMove()) return g.inCheck() ? -MATE + ply : 0;
      if (ply > 0 && (g.half >= 100 || g.insufficientMaterial() || this.repeated())) return 0;
      return this.quiesce(alpha, beta, 6, ply);
    }
    var ms = orderMoves(g._pseudo());
    var legal = 0, drawn = ply > 0 && (g.half >= 100 || g.insufficientMaterial() || this.repeated());
    for (var i = 0; i < ms.length; i++) {
      var u = g._make(ms[i]);
      if (g.attacked(us === WHITE ? g.kingW : g.kingB, other(us))) { g._unmake(u); continue; }
      legal++;
      if (drawn) { g._unmake(u); return 0; }
      this.path.push(g.hash());
      var s = -this.negamax(depth - 1, -beta, -alpha, ply + 1);
      this.path.pop();
      g._unmake(u);
      if (this.timeUp()) return alpha;
      if (s >= beta) return beta;
      if (s > alpha) { alpha = s; this.pv[ply] = [ms[i]].concat(this.pv[ply + 1] || []); }
    }
    if (!legal) return g.inCheck() ? -MATE + ply : 0;
    return alpha;
  };
  // Iterative deepening over all root moves. Every root move gets an exact score
  // (full window) unless opts.window is given: then moves scoring below
  // (best - window) only get an upper bound (used by bots, which discard them).
  Searcher.prototype.rootScores = function (maxDepth, window) {
    var g = this.g, us = g.turn;
    var root = orderMoves(g.moves({ verbose: false }));
    var scored = root.map(function (m) { return { m: m, s: 0, pv: [m] }; });
    this.depth = 0;
    for (var d = 1; d <= maxDepth; d++) {
      this.iter = d;
      var next = [], best = -MATE - 1;
      for (var i = 0; i < scored.length; i++) {
        var u = g._make(scored[i].m);
        this.path.push(g.hash());
        var alpha = window !== undefined && best > -MATE ? best - window - 1 : -MATE - 1;
        var s = -this.negamax(d - 1, -MATE - 1, -alpha, 1);
        this.path.pop();
        g._unmake(u);
        if (this.stopped) break;
        next.push({ m: scored[i].m, s: s, pv: [scored[i].m].concat(this.pv[1] || []) });
        if (s > best) best = s;
      }
      if (this.stopped && next.length < scored.length) break; // keep the last complete iteration
      next.sort(function (a, b) { return b.s - a.s; });
      scored = next;
      this.depth = d;
      if (scored.length && Math.abs(scored[0].s) > MATE - 100) break;
      if (this.stopped) break;
    }
    return scored.map(function (x) {
      return { move: g._decorate(x.m, root), score: x.s === 0 ? 0 : x.s, pv: pvUci(x.pv) }; // no -0
    });
  };
  function pvUci(list) {
    return list.map(function (m) { return name(m.from) + name(m.to) + (m.promotion || ""); });
  }

  // Scores every legal move of `game` (best first). opts: depth, ms, nodes, window.
  // Each entry: {move (decorated), score (cp, side to move), pv (uci list, starts with move)}.
  function analyse(game, opts) {
    opts = opts || {};
    var s = new Searcher(game.clone(), { ms: opts.ms || 800, nodes: opts.nodes || 150000 });
    var list = s.rootScores(opts.depth || 3, opts.window);
    return { moves: list, depth: s.depth || 0, nodes: s.nodes, ms: Date.now() - s.start };
  }

  // Mate distance helpers for explanations: plies until mate for a mate score.
  function mateIn(score) {
    if (Math.abs(score) < MATE - 1000) return 0;
    var plies = MATE - Math.abs(score);
    return score > 0 ? Math.ceil(plies / 2) : -Math.ceil(plies / 2);
  }

  // ------------------------------------------------------------------ bots
  // Internal levels (not Elo). Distinct by search depth, randomness ("noise", in
  // centipawns: any move within this much of the best may be chosen) and the
  // chance of an outright careless move. ms/nodes bound the thinking time.
  var BOTS = [
    { id: "pip", name: "Pip the Puppy", level: 1, avatar: "🐶", blurb: "Just learned how the pieces move. Loves chasing pieces.",
      depth: 1, noise: 400, blunder: 0.35, ms: 300, nodes: 20000,
      quips: { start: ["Woof! Let's play!", "I promise not to chew the pieces."], capture: ["Got it! *wags tail*", "Fetch!"],
               lose_piece: ["Hey, that was my favourite piece!", "Ruff..."], check: ["Check! Did I do that right?"], win: ["I won? Best day ever!"],
               lose: ["You win! Good game, have a biscuit."], draw: ["A draw! We both get treats."],
               oops: ["Oops, my paw slipped!"], think: ["*sniff sniff*"] } },
    { id: "hoot", name: "Professor Hoot", level: 2, avatar: "🦉", blurb: "A wise owl who sometimes forgets to look behind him.",
      depth: 2, noise: 120, blunder: 0.12, ms: 500, nodes: 60000,
      quips: { start: ["Hoo-hoo! Shall we begin?"], capture: ["A fine capture, if I say so myself."], lose_piece: ["Hmm, I did not see that coming."],
               check: ["Check! Your king should think carefully."], win: ["Hoo! Experience pays off."], lose: ["Splendid play. I shall study this game."],
               draw: ["A draw: wisdom on both sides."], oops: ["Hoo! Where are my glasses?"], think: ["Let me ponder..."] } },
    { id: "rook", name: "Captain Rookbeard", level: 3, avatar: "🏴‍☠️", blurb: "A pirate who plays solid moves and loves open files.",
      depth: 3, noise: 40, blunder: 0.03, ms: 900, nodes: 150000,
      quips: { start: ["Arr! Ready yer pieces!"], capture: ["Treasure! Into the chest it goes."], lose_piece: ["Blast! Ye sank one of my ships."],
               check: ["Check, matey!"], win: ["The sea is mine!"], lose: ["Ye've bested me. Fair winds to ye."], draw: ["We split the treasure."],
               oops: ["Shiver me timbers!"], think: ["Arr, let me check me map..."] } },
    { id: "nova", name: "Robo Nova", level: 4, avatar: "🤖", blurb: "Calculates deeper. Not a grandmaster, but very careful.",
      depth: 5, noise: 0, blunder: 0, ms: 1500, nodes: 400000,
      quips: { start: ["Systems online. Good luck, human."], capture: ["Material advantage detected."], lose_piece: ["Recalculating..."],
               check: ["Check. Probability of escape: being computed."], win: ["Game complete. Want a rematch?"], lose: ["Error: you were too good. Impressive."],
               draw: ["Draw. Balanced output."], oops: ["Beep? Unexpected input."], think: ["Computing..."] } }
  ];

  // Picks a legal move for a bot. opts.ms / opts.nodes override the bot's budget
  // (tests use this). Always returns a legal decorated move, or null if none exist.
  // Returns null for a legal position, else a short reason (structure or legality).
  function validateFen(fen) {
    try { var g = new Game(fen); return g.illegal; } catch (e) { return e.message; }
  }

  function chooseBotMove(game, bot, rng, opts) {
    rng = rng || Math.random; opts = opts || {};
    var legal = game.moves();
    if (!legal.length) return null;
    if (legal.length === 1) return legal[0];
    if (bot.blunder && rng() < bot.blunder) {
      var caps = legal.filter(function (m) { return m.captured; });
      var pool = caps.length && rng() < 0.6 ? caps : legal;
      return pool[Math.floor(rng() * pool.length)];
    }
    var res = analyse(game, { depth: bot.depth, ms: opts.ms || bot.ms || 800, nodes: opts.nodes || bot.nodes || 150000, window: bot.noise || 0 });
    var best = res.moves[0].score;
    // Never pass up a forced mate, at any level.
    if (best > MATE - 1000) return res.moves[0].move;
    var near = res.moves.filter(function (x) { return x.score >= best - (bot.noise || 0); });
    return near[Math.floor(rng() * near.length)].move;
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
              puzzleMoveOk: puzzleMoveOk, validateFen: validateFen, MATE: MATE, mateIn: mateIn, sq: sq, name: name, Searcher: Searcher };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.ILPChess = api;
})(typeof self !== "undefined" ? self : this);

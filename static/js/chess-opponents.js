/*
 * ILP chess opponents: the roster of ORIGINAL characters (levels 1-8), their
 * strength settings, a small opening book, and pure helper logic used by the
 * game page, the worker and the tests (move-list replay, material count).
 *
 * The roster between the ROSTER-JSON markers is strict JSON: the Django server
 * reads the same block (learning/catalog.py) so names, levels and unlock order
 * have one source of truth. Levels are internal settings, NOT Elo ratings.
 *
 * Strength mapping (all searches use ILPChess.chooseBotMove):
 *   depth   - search depth in plies (iterative deepening, bounded by ms/nodes)
 *   noise   - any move within this many centipawns of the best may be chosen
 *   blunder - chance of a careless (random, often a capture) move
 *   book    - how many plies of opening book the opponent may follow
 *   openings- which opening lines it knows (more variety at higher levels)
 * Every level always takes a forced mate it finds (engine rule), except on a
 * careless move.
 */
(function (root) {
  "use strict";

  var ROSTER = /*ROSTER-JSON-START*/[
    {"id": "tilly", "level": 1, "name": "Tilly Sprout", "title": "Just learning",
     "bio": "A tiny forest sprite in a leaf hat. She has just learned how the pieces move and loves watching knights hop.",
     "portrait": "tilly.svg", "color": "#3FA34D", "soft": "#DFF5E1",
     "greeting": "Hello! I'm Tilly. Shall we grow a game together?",
     "strength": {"depth": 1, "noise": 450, "blunder": 0.4, "ms": 250, "nodes": 15000, "book": 0, "openings": []},
     "quips": {"start": ["Hello! Let's play in the sunshine!", "I'll try my very best!"],
               "capture": ["Oh! I picked one up like a berry.", "Got one! Was that okay?"],
               "lose_piece": ["Oh! You found my piece. Nice!", "Hee hee, good catch!"],
               "check": ["Check! Did I do that right?", "Your king needs to move, I think!"],
               "think": ["Hmm, which way does the horsey hop?"],
               "win": ["I won? Thank you for playing with me!", "Good game! Let's play again soon!"],
               "lose": ["You won! That was lovely to watch.", "Hooray for you! Great game."],
               "draw": ["A draw! We both did well."],
               "draw_yes": ["A draw sounds nice. Let's call it even!"],
               "draw_no": ["Can we keep playing a bit more? It's fun!"]}},
    {"id": "pomelo", "level": 2, "name": "Pomelo Pockets", "title": "Loves grabbing pieces",
     "bio": "A bakery apprentice with flour on her nose. She grabs pieces as fast as warm buns, sometimes a little too fast.",
     "portrait": "pomelo.svg", "color": "#E7761E", "soft": "#FFE9D2",
     "greeting": "Fresh from the oven: one chess game! I'm Pomelo.",
     "strength": {"depth": 1, "noise": 200, "blunder": 0.25, "ms": 300, "nodes": 25000, "book": 4, "openings": ["center", "italian"]},
     "quips": {"start": ["Aprons on! Let's play!", "Ready, set, bake... I mean, play!"],
               "capture": ["Into my pocket it goes!", "Yum, a fresh capture!"],
               "lose_piece": ["Oops, I dropped that one!", "Nice grab! You're quick."],
               "check": ["Check! Mind the hot tray!", "Check! Careful now!"],
               "think": ["Let me check the recipe..."],
               "win": ["Good game! Rematch with extra sprinkles?", "I won this batch. Maybe you'll win the next!"],
               "lose": ["You win! That game was perfectly baked.", "Well played! You earned a cinnamon star."],
               "draw": ["A draw! Let's share the cake."],
               "draw_yes": ["Deal! Half the cake each."],
               "draw_no": ["Not yet! My game is still in the oven."]}},
    {"id": "wren", "level": 3, "name": "Wren Kitewind", "title": "Bold attacker",
     "bio": "A sky adventurer who flies a paper kite. She attacks boldly and sometimes forgets to guard her own king.",
     "portrait": "wren.svg", "color": "#2387C4", "soft": "#DCF1FB",
     "greeting": "Wind's up! I'm Wren. Ready to fly?",
     "strength": {"depth": 2, "noise": 130, "blunder": 0.15, "ms": 450, "nodes": 50000, "book": 6, "openings": ["italian", "scotch", "scandinavian"]},
     "quips": {"start": ["Kites up! Let's go!", "Fair winds and good moves!"],
               "capture": ["Swoosh! Caught it on the breeze.", "Scooped up!"],
               "lose_piece": ["Whoa, a gust took that one!", "Good spotting, sky-eyes!"],
               "check": ["Check! Watch the sky!", "Check! Your king feels a breeze."],
               "think": ["Checking the wind..."],
               "win": ["Good flight! You nearly caught me.", "Great game! Want another flight?"],
               "lose": ["You win! You flew higher today.", "Brilliant! That was a great landing."],
               "draw": ["A draw! The wind is calm."],
               "draw_yes": ["Calm skies. A draw it is!"],
               "draw_no": ["Let's fly a little longer!"]}},
    {"id": "juniper", "level": 4, "name": "Juniper Cogs", "title": "Careful builder",
     "bio": "A young inventor with big round glasses. She tests every idea like a little machine and keeps her pieces protected.",
     "portrait": "juniper.svg", "color": "#7B4FD6", "soft": "#ECE4FF",
     "greeting": "Gears ready! I'm Juniper. Let's build a good game.",
     "strength": {"depth": 2, "noise": 60, "blunder": 0.08, "ms": 600, "nodes": 80000, "book": 8, "openings": ["italian", "four_knights", "london", "queens_gambit", "caro_kann"]},
     "quips": {"start": ["Testing, testing... game on!", "All gears turning. Your move!"],
               "capture": ["Click! Part collected.", "That piece fits my machine!"],
               "lose_piece": ["Bolts! I missed a screw there.", "Clever! I'll fix that design."],
               "check": ["Check! My gadget beeped!", "Check! Time to check your defence."],
               "think": ["Running the numbers..."],
               "win": ["Good game! Your machine nearly worked.", "Experiment complete! Want to try again?"],
               "lose": ["You win! Excellent engineering.", "Well done! I'm taking notes."],
               "draw": ["A draw: perfectly balanced gears."],
               "draw_yes": ["Balanced! I accept the draw."],
               "draw_no": ["My calculations say keep going!"]}},
    {"id": "tansy", "level": 5, "name": "Tansy Inkwell", "title": "Calm and tidy",
     "bio": "A calm calligraphy student who writes every move in neat ink. She plays carefully and rarely rushes.",
     "portrait": "tansy.svg", "color": "#C2304A", "soft": "#FBE3E7",
     "greeting": "Hello. I'm Tansy. Let's write a beautiful game.",
     "strength": {"depth": 3, "noise": 35, "blunder": 0.04, "ms": 800, "nodes": 140000, "book": 10, "openings": ["italian", "ruy_lopez", "queens_gambit", "slav", "french", "sicilian"]},
     "quips": {"start": ["A fresh page. Let's begin.", "Brush ready. Good luck!"],
               "capture": ["A neat stroke.", "That piece is mine. Calmly done."],
               "lose_piece": ["Ah, a smudge on my page.", "Neatly spotted."],
               "check": ["Check. Breathe, then look around.", "Check. Your king needs care."],
               "think": ["Choosing my next stroke..."],
               "win": ["Thank you for a thoughtful game.", "Good game. Your moves are getting neater."],
               "lose": ["You win. A lovely game to write.", "Well played. I'll study this page."],
               "draw": ["A draw. A balanced page."],
               "draw_yes": ["Yes, a draw seems fair."],
               "draw_no": ["I'd like to keep writing, thank you."]}},
    {"id": "nayo", "level": 6, "name": "Nayo Starling", "title": "Plans ahead",
     "bio": "Captain of the astronomy club. She maps the board like constellations and plans a few moves ahead.",
     "portrait": "nayo.svg", "color": "#24346E", "soft": "#E2E7F8",
     "greeting": "Hi! I'm Nayo. Let's map the stars on this board.",
     "strength": {"depth": 3, "noise": 12, "blunder": 0.015, "ms": 1000, "nodes": 200000, "book": 12, "openings": ["italian", "ruy_lopez", "scotch", "queens_gambit", "kings_indian", "english", "sicilian", "caro_kann"]},
     "quips": {"start": ["Telescope ready. Let's play!", "Clear skies tonight. Good luck!"],
               "capture": ["A shooting star! Caught it.", "That one joins my constellation."],
               "lose_piece": ["Oh! I missed that star.", "Nice spotting! Sharp eyes."],
               "check": ["Check! Your king is in my telescope.", "Check! Find a safe orbit."],
               "think": ["Tracing the star map..."],
               "win": ["Good game! You're learning the star map.", "That was fun! Want another look?"],
               "lose": ["You win! You're a real stargazer.", "Wonderful! You saw further than me."],
               "draw": ["A draw. Balanced like twin stars."],
               "draw_yes": ["Twin stars! I accept the draw."],
               "draw_no": ["The night is young. Let's keep going!"]}},
    {"id": "orrin", "level": 7, "name": "Orrin Tidecaller", "title": "Patient and steady",
     "bio": "A patient lighthouse keeper. He plays steady, careful chess and waits for the tide to turn.",
     "portrait": "orrin.svg", "color": "#127C77", "soft": "#D8F2EF",
     "greeting": "Ahoy. I'm Orrin. Shall we watch the tide together?",
     "strength": {"depth": 4, "noise": 4, "blunder": 0, "ms": 1200, "nodes": 300000, "book": 14, "openings": ["italian", "ruy_lopez", "scotch", "four_knights", "queens_gambit", "slav", "london", "french", "caro_kann", "english"]},
     "quips": {"start": ["Lamp lit. Let's begin.", "Calm waters. Your move."],
               "capture": ["The tide brings that piece to me.", "Washed ashore on my side."],
               "lose_piece": ["Ah, a wave took that one.", "Well spotted, sailor."],
               "check": ["Check. Steer your king to safety.", "Check. Mind the rocks."],
               "think": ["Watching the tide..."],
               "win": ["Good game. Every sailor learns the tides.", "Thank you. You're getting stronger."],
               "lose": ["You win! A fine voyage.", "Well sailed! I'm impressed."],
               "draw": ["A draw. The sea is calm."],
               "draw_yes": ["A calm harbour. Draw accepted."],
               "draw_no": ["The tide is still moving. Let's play on."]}},
    {"id": "celesta", "level": 8, "name": "Celesta Quartz", "title": "Strongest here",
     "bio": "The chess club champion with a crystal hairpin. The strongest opponent here: she calculates deeply and rarely slips.",
     "portrait": "celesta.svg", "color": "#4B3BAF", "soft": "#E7E4FA",
     "greeting": "I'm Celesta. Bring your best ideas!",
     "strength": {"depth": 5, "noise": 0, "blunder": 0, "ms": 1500, "nodes": 400000, "book": 16, "openings": ["italian", "ruy_lopez", "scotch", "four_knights", "queens_gambit", "slav", "london", "french", "caro_kann", "sicilian", "kings_indian", "english", "scandinavian"]},
     "quips": {"start": ["Let's have a great game.", "Crystal clear. Good luck!"],
               "capture": ["A clean capture.", "That piece sparkles on my side."],
               "lose_piece": ["Impressive. I didn't expect that.", "Sharp move!"],
               "check": ["Check. Think carefully.", "Check. Look for every escape."],
               "think": ["Calculating..."],
               "win": ["Good game! You made me think hard.", "Thank you. Let's play again soon!"],
               "lose": ["You beat me! That was truly excellent.", "Amazing! You earned that win."],
               "draw": ["A draw against me is a great result!"],
               "draw_yes": ["Agreed. A well-earned draw."],
               "draw_no": ["Let's keep playing. There's still a fight!"]}}
  ]/*ROSTER-JSON-END*/;

  // Opening lines (UCI, both sides). Mainstream, sound openings only; verified
  // legal by tests_js/opponents.test.js.
  var BOOK = {
    center: "e2e4 e7e5 d2d4 e5d4 d1d4 b8c6 d4e3 g8f6",
    italian: "e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 c2c3 g8f6 d2d3 d7d6 e1g1 e8g8 b1d2 a7a6",
    four_knights: "e2e4 e7e5 g1f3 b8c6 b1c3 g8f6 f1b5 f8b4 e1g1 e8g8 d2d3 d7d6",
    ruy_lopez: "e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5a4 g8f6 e1g1 f8e7 f1e1 b7b5 a4b3 d7d6 c2c3 e8g8",
    scotch: "e2e4 e7e5 g1f3 b8c6 d2d4 e5d4 f3d4 g8f6 d4c6 b7c6 e4e5 d8e7 d1e2 f6d5",
    queens_gambit: "d2d4 d7d5 c2c4 e7e6 b1c3 g8f6 c1g5 f8e7 e2e3 e8g8 g1f3 h7h6 g5h4 b7b6",
    slav: "d2d4 d7d5 c2c4 c7c6 g1f3 g8f6 b1c3 d5c4 a2a4 c8f5 e2e3 e7e6",
    london: "d2d4 d7d5 c1f4 g8f6 e2e3 e7e6 g1f3 f8d6 f1d3 e8g8 e1g1 c7c5",
    sicilian: "e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 a7a6 c1e3 e7e5 d4b3 c8e6",
    french: "e2e4 e7e6 d2d4 d7d5 b1c3 g8f6 c1g5 f8e7 e4e5 f6d7 g5e7 d8e7",
    caro_kann: "e2e4 c7c6 d2d4 d7d5 b1c3 d5e4 c3e4 c8f5 e4g3 f5g6 h2h4 h7h6",
    kings_indian: "d2d4 g8f6 c2c4 g7g6 b1c3 f8g7 e2e4 d7d6 g1f3 e8g8 f1e2 e7e5",
    english: "c2c4 e7e5 b1c3 g8f6 g1f3 b8c6 g2g3 d7d5 c4d5 f6d5 f1g2 d5b6",
    scandinavian: "e2e4 d7d5 e4d5 d8d5 b1c3 d5a5 d2d4 g8f6 g1f3 c8f5"
  };
  var OPENING_NAMES = {
    center: "Centre Game", italian: "Italian Game", four_knights: "Four Knights Game", ruy_lopez: "Spanish Game",
    scotch: "Scotch Game", queens_gambit: "Queen's Gambit", slav: "Slav Defence", london: "London System",
    sicilian: "Sicilian Defence", french: "French Defence", caro_kann: "Caro-Kann Defence",
    kings_indian: "King's Indian Defence", english: "English Opening", scandinavian: "Scandinavian Defence"
  };
  // Extra well-known lines used only to recognise "book" (textbook) moves in live review; bots do not play them.
  var REVIEW_BOOK = {
    petrov: "e2e4 e7e5 g1f3 g8f6 f3e5 d7d6 e5f3 f6e4 d2d4 d6d5",
    philidor: "e2e4 e7e5 g1f3 d7d6 d2d4 g8f6 b1c3 b8d7",
    two_knights: "e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 d2d3 f8e7 e1g1 e8g8",
    vienna: "e2e4 e7e5 b1c3 g8f6 g2g3 d7d5 e4d5 f6d5 f1g2",
    kings_gambit: "e2e4 e7e5 f2f4 e5f4 g1f3 g7g5",
    pirc: "e2e4 d7d6 d2d4 g8f6 b1c3 g7g6 g1f3 f8g7 f1e2 e8g8",
    alekhine: "e2e4 g8f6 e4e5 f6d5 d2d4 d7d6 g1f3",
    sicilian_alapin: "e2e4 c7c5 c2c3 g8f6 e4e5 f6d5 d2d4 c5d4 g1f3",
    sicilian_nc6: "e2e4 c7c5 g1f3 b8c6 d2d4 c5d4 f3d4 g8f6 b1c3 e7e5",
    french_advance: "e2e4 e7e6 d2d4 d7d5 e4e5 c7c5 c2c3 b8c6 g1f3 d8b6",
    caro_advance: "e2e4 c7c6 d2d4 d7d5 e4e5 c8f5 g1f3 e7e6 f1e2",
    qgd_exchange: "d2d4 d7d5 c2c4 e7e6 b1c3 g8f6 c4d5 e6d5 c1g5 f8e7",
    qga: "d2d4 d7d5 c2c4 d5c4 g1f3 g8f6 e2e3 e7e6 f1c4 c7c5",
    nimzo_indian: "d2d4 g8f6 c2c4 e7e6 b1c3 f8b4 e2e3 e8g8 f1d3 d7d5",
    queens_indian: "d2d4 g8f6 c2c4 e7e6 g1f3 b7b6 g2g3 c8b7 f1g2 f8e7",
    grunfeld: "d2d4 g8f6 c2c4 g7g6 b1c3 d7d5 c4d5 f6d5 e2e4 d5c3 b2c3 f8g7",
    catalan: "d2d4 g8f6 c2c4 e7e6 g2g3 d7d5 f1g2 f8e7 g1f3 e8g8",
    dutch: "d2d4 f7f5 g2g3 g8f6 f1g2 e7e6 g1f3 f8e7 e1g1 e8g8",
    reti: "g1f3 d7d5 c2c4 e7e6 g2g3 g8f6 f1g2 f8e7 e1g1 e8g8",
    english_sym: "c2c4 c7c5 b1c3 b8c6 g2g3 g7g6 f1g2 f8g7"
  };
  var REVIEW_NAMES = {
    petrov: "Petrov Defence", philidor: "Philidor Defence", two_knights: "Two Knights Defence", vienna: "Vienna Game",
    kings_gambit: "King's Gambit", pirc: "Pirc Defence", alekhine: "Alekhine Defence", sicilian_alapin: "Sicilian Defence",
    sicilian_nc6: "Sicilian Defence", french_advance: "French Defence", caro_advance: "Caro-Kann Defence",
    qgd_exchange: "Queen's Gambit Declined", qga: "Queen's Gambit Accepted", nimzo_indian: "Nimzo-Indian Defence",
    queens_indian: "Queen's Indian Defence", grunfeld: "Gr\u00fcnfeld Defence", catalan: "Catalan Opening",
    dutch: "Dutch Defence", reti: "R\u00e9ti Opening", english_sym: "English Opening"
  };

  // Is the last move of `history` (uci list, from the normal starting position) a book move?
  // Returns the opening's name, or null. Only the first 16 plies can be book.
  function bookName(history) {
    var ply = history.length;
    if (!ply || ply > 16) return null;
    var found = null;
    [[BOOK, OPENING_NAMES], [REVIEW_BOOK, REVIEW_NAMES]].forEach(function (pair) {
      Object.keys(pair[0]).forEach(function (n) {
        if (found) return;
        var line = pair[0][n].split(" ");
        if (line.length < ply) return;
        for (var i = 0; i < ply; i++) if (line[i] !== history[i]) return;
        found = pair[1][n] || "Opening";
      });
    });
    return found;
  }

  // Live-review label for one move, from the coach's assessment `as` (never a guess).
  // Thresholds are in centipawns lost compared with the engine's best move.
  var REVIEW_KINDS = {
    book:       { sym: "\u{1F4D6}", text: "Book move" },
    brilliant:  { sym: "!!", text: "Brilliant" },
    great:      { sym: "!",  text: "Great move" },
    best:       { sym: "\u2605", text: "Best move" },
    excellent:  { sym: "\u{1F44D}", text: "Excellent" },
    good:       { sym: "\u2713", text: "Good" },
    forced:     { sym: "\u2192", text: "Only move" },
    inaccuracy: { sym: "?!", text: "Inaccuracy" },
    mistake:    { sym: "?",  text: "Mistake" },
    blunder:    { sym: "??", text: "Blunder" }
  };
  function reviewLabel(as, book) {
    var key;
    if (book) key = "book";
    else if (!as) return null;
    else if (as.highlight === "brilliant" || as.highlight === "great") key = as.highlight;
    else if (as.cls === "best" || as.cls === "forced" || as.cls === "blunder" || as.cls === "mistake") key = as.cls;
    else if ((as.loss || 0) <= 30) key = "excellent";
    else if (as.loss < 60) key = "good";
    else key = "inaccuracy";
    var k = REVIEW_KINDS[key];
    var out = { key: key, sym: k.sym, text: k.text, san: as && as.played ? as.played.san : "" };
    if (book) out.detail = book;
    else if ((key === "inaccuracy" || key === "mistake" || key === "blunder") && as.best) out.detail = "Best was " + as.best.san;
    return out;
  }

  var QUIP_KEYS = ["start", "capture", "lose_piece", "check", "think", "win", "lose", "draw", "draw_yes", "draw_no"];
  var PIECE_POINTS = { p: 1, n: 3, b: 3, r: 5, q: 9, k: 0 };
  var START_COUNT = { p: 8, n: 2, b: 2, r: 2, q: 1 };

  function byId(id) {
    for (var i = 0; i < ROSTER.length; i++) if (ROSTER[i].id === id) return ROSTER[i];
    return null;
  }

  // The engine's bot shape (ILPChess.chooseBotMove reads depth/noise/blunder/ms/nodes).
  function asBot(opp) {
    var s = opp.strength;
    return { id: opp.id, level: opp.level, depth: s.depth, noise: s.noise, blunder: s.blunder, ms: s.ms, nodes: s.nodes };
  }

  // Next book move for this opponent after `history` (uci list), or null when out of
  // book. Chooses uniformly among the lines it knows that match the game so far.
  function bookMove(opp, history, rng) {
    rng = rng || Math.random;
    var s = opp.strength, ply = history.length;
    if (!s.book || ply >= s.book) return null;
    var options = [];
    (s.openings || []).forEach(function (name) {
      var line = (BOOK[name] || "").split(" ");
      if (line.length <= ply) return;
      for (var i = 0; i < ply; i++) if (line[i] !== history[i]) return;
      if (options.indexOf(line[ply]) < 0) options.push(line[ply]);
    });
    return options.length ? options[Math.floor(rng() * options.length)] : null;
  }

  // Picks the opponent's move: a (validated) book move if any, else the engine's
  // choice with this opponent's strength. Returns {uci, book} or null.
  function chooseMove(C, game, opp, rng, opts) {
    var hist = game.history.map(function (u) { return u.uci; });
    var b = bookMove(opp, hist, rng);
    if (b && game.findMove(b)) return { uci: b, book: true };
    var m = C.chooseBotMove(game, asBot(opp), rng, opts);
    return m ? { uci: m.uci, book: false } : null;
  }

  // Position after `ply` half-moves of a game given as uci moves (read-only replay).
  // Returns a fresh Game, or null if the record contains an illegal move.
  function positionAt(C, ucis, ply, fen) {
    var g = new C.Game(fen || C.START), n = Math.max(0, Math.min(ply, ucis.length));
    for (var i = 0; i < n; i++) if (!g.move(ucis[i])) return null;
    return g;
  }

  // Move-list rows: [{no, white: {san, ply}, black: {san, ply}}]; ply = position index after the move.
  function moveRows(sans, firstTurn) {
    var rows = [], i = 0, no = 1;
    if (firstTurn === "b" && sans.length) { rows.push({ no: 1, white: null, black: { san: sans[0], ply: 1 } }); i = 1; no = 2; }
    for (; i < sans.length; i += 2, no++) {
      rows.push({ no: no, white: { san: sans[i], ply: i + 1 }, black: i + 1 < sans.length ? { san: sans[i + 1], ply: i + 2 } : null });
    }
    return rows;
  }

  // Captured pieces and material difference (in pawns) from the board alone.
  // capturedBy.w lists black pieces White has taken (most valuable first).
  // Promotions are handled: a side's "lost" count never goes below zero, and the
  // difference is computed from the material actually on the board.
  function materialSummary(game) {
    var have = { w: { p: 0, n: 0, b: 0, r: 0, q: 0 }, b: { p: 0, n: 0, b: 0, r: 0, q: 0 } }, pts = { w: 0, b: 0 };
    for (var r = 1; r <= 8; r++) for (var f = 0; f < 8; f++) {
      var p = game.get("abcdefgh"[f] + r);
      if (!p) continue;
      var c = p === p.toUpperCase() ? "w" : "b", t = p.toLowerCase();
      if (t === "k") continue;
      have[c][t]++; pts[c] += PIECE_POINTS[t];
    }
    var capturedBy = { w: [], b: [] };
    ["w", "b"].forEach(function (c) {
      var taker = c === "w" ? "b" : "w", pawnsKnown = have[c].p;
      ["q", "r", "b", "n"].forEach(function (t) {
        pawnsKnown += Math.max(0, have[c][t] - START_COUNT[t]); // a promoted piece was a pawn, not a capture
        for (var k = have[c][t]; k < START_COUNT[t]; k++) capturedBy[taker].push(t);
      });
      for (var k = pawnsKnown; k < 8; k++) capturedBy[taker].push("p");
    });
    return { capturedBy: capturedBy, points: pts, diff: pts.w - pts.b };
  }

  // Problems with a roster (empty list = valid). C (the engine) is used to check
  // that every opening line is legal.
  function validateRoster(roster, C) {
    var out = [], ids = {};
    if (roster.length !== 8) out.push("roster must have 8 opponents, has " + roster.length);
    roster.forEach(function (o, i) {
      if (!/^[a-z]{3,12}$/.test(o.id || "")) out.push("bad id at " + i);
      if (ids[o.id]) out.push("duplicate id " + o.id);
      ids[o.id] = true;
      if (o.level !== i + 1) out.push(o.id + ": levels must run 1..8 in order");
      ["name", "title", "bio", "greeting", "portrait"].forEach(function (k) { if (!o[k] || typeof o[k] !== "string") out.push(o.id + ": missing " + k); });
      if (o.portrait !== o.id + ".svg") out.push(o.id + ": portrait must be " + o.id + ".svg");
      if (!/^#[0-9A-Fa-f]{6}$/.test(o.color || "") || !/^#[0-9A-Fa-f]{6}$/.test(o.soft || "")) out.push(o.id + ": colours");
      if (o.bio.length > 140) out.push(o.id + ": bio too long");
      QUIP_KEYS.forEach(function (k) {
        var q = o.quips && o.quips[k];
        if (!q || !q.length) out.push(o.id + ": missing quip " + k);
        else q.forEach(function (line) { if (line.length > 60) out.push(o.id + ": quip too long: " + line); });
      });
      var s = o.strength || {};
      if (!(s.depth >= 1 && s.depth <= 6)) out.push(o.id + ": depth");
      if (!(s.ms > 0 && s.ms <= 2000)) out.push(o.id + ": think time must stay short for phones");
      (s.openings || []).forEach(function (n) { if (!BOOK[n]) out.push(o.id + ": unknown opening " + n); });
      if (i > 0) {
        var p = roster[i - 1].strength;
        if (s.depth < p.depth) out.push(o.id + ": depth must not decrease");
        if (s.noise > p.noise) out.push(o.id + ": noise must not increase");
        if (s.blunder > p.blunder) out.push(o.id + ": blunder rate must not increase");
        if (s.ms < p.ms || s.nodes < p.nodes) out.push(o.id + ": budget must not decrease");
        if (!(s.depth > p.depth || s.noise < p.noise || s.blunder < p.blunder)) out.push(o.id + ": must be strictly stronger than " + roster[i - 1].id);
        if ((s.openings || []).length < (p.openings || []).length) out.push(o.id + ": opening variety must not shrink");
      }
    });
    if (C) Object.keys(REVIEW_BOOK).forEach(function (n) {
      var g = new C.Game();
      if (!REVIEW_NAMES[n]) out.push("review book " + n + ": no name");
      REVIEW_BOOK[n].split(" ").forEach(function (u, k) { if (!g.move(u)) out.push("review book " + n + ": illegal move " + u + " at ply " + k); });
    });
    if (C) Object.keys(BOOK).forEach(function (n) {
      var g = new C.Game();
      BOOK[n].split(" ").forEach(function (u, k) { if (!g.move(u)) out.push("book " + n + ": illegal move " + u + " at ply " + k); });
    });
    return out;
  }

  var api = { ROSTER: ROSTER, BOOK: BOOK, OPENING_NAMES: OPENING_NAMES, QUIP_KEYS: QUIP_KEYS, PIECE_POINTS: PIECE_POINTS,
              byId: byId, asBot: asBot, bookMove: bookMove, chooseMove: chooseMove, positionAt: positionAt,
              moveRows: moveRows, materialSummary: materialSummary, validateRoster: validateRoster,
              REVIEW_BOOK: REVIEW_BOOK, REVIEW_KINDS: REVIEW_KINDS, bookName: bookName, reviewLabel: reviewLabel };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.ILPOpponents = api;
})(typeof self !== "undefined" ? self : this);

/* Interactive number line: tap ticks to record jumps (path) or pick a number (tick).
   Typing into the text box works too, so the activity never depends on JavaScript. */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  document.querySelectorAll(".nl-interactive").forEach(function (box) {
    var kind = box.getAttribute("data-kind");
    var svg = box.querySelector("svg");
    if (!svg) return;
    var form = box.closest("form");
    var pathInput = form && form.querySelector("[data-path-input]");
    var tickInput = form && form.querySelector("[data-tick-input]");
    var jumps = svg.querySelector(".nl-jumps");
    var xs = {};
    svg.querySelectorAll(".nl-hit").forEach(function (c) { xs[c.getAttribute("data-n")] = parseFloat(c.getAttribute("cx")); });
    function values() { return pathInput && pathInput.value ? pathInput.value.split(",").map(function (s) { return s.trim(); }).filter(Boolean) : []; }
    function draw() {
      if (!jumps) return;
      while (jumps.firstChild) jumps.removeChild(jumps.firstChild);
      var v = values();
      svg.querySelectorAll(".nl-hit").forEach(function (c) { c.classList.toggle("on", v.indexOf(c.getAttribute("data-n")) >= 0); });
      for (var i = 1; i < v.length; i++) {
        var a = xs[v[i - 1]], b = xs[v[i]];
        if (a === undefined || b === undefined) continue;
        var p = document.createElementNS(NS, "path");
        var mid = (a + b) / 2, h = 18 + Math.min(30, Math.abs(b - a) / 3);
        p.setAttribute("d", "M" + a + " 34 Q " + mid + " " + (34 - h) + " " + b + " 34");
        p.setAttribute("class", "nl-jump");
        jumps.appendChild(p);
      }
    }
    function pick(n) {
      if (kind === "numberline_tick" && tickInput) {
        tickInput.value = n;
        svg.querySelectorAll(".nl-hit").forEach(function (c) { c.classList.toggle("on", c.getAttribute("data-n") === n); });
      } else if (pathInput) {
        var v = values(); v.push(n); pathInput.value = v.join(", "); draw();
      }
    }
    svg.querySelectorAll(".nl-hit").forEach(function (c) {
      c.addEventListener("click", function () { pick(c.getAttribute("data-n")); });
      c.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(c.getAttribute("data-n")); } });
    });
    if (pathInput) pathInput.addEventListener("input", draw);
    var clear = form && form.querySelector("[data-path-clear]");
    if (clear) clear.addEventListener("click", function () { pathInput.value = ""; draw(); });
    draw();
  });
})();

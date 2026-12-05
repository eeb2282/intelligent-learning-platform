/* Laptop keyboard shortcuts for learning pages (no effect while typing in a text box):
   1-9 choose an answer, H hint, N next question. Enter already submits forms. */
(function () {
  "use strict";
  function typing(el) {
    return el && (el.tagName === "TEXTAREA" || (el.tagName === "INPUT" && !/^(radio|checkbox|button|submit)$/.test(el.type)) || el.isContentEditable);
  }
  function visible(el) { return el && el.offsetParent !== null && !el.disabled; }
  document.addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey || typing(document.activeElement)) return;
    var main = document.getElementById("main");
    if (!main) return;
    if (/^[1-9]$/.test(e.key)) {
      var radios = Array.prototype.filter.call(main.querySelectorAll('.choices input[type=radio]'), visible);
      var r = radios[parseInt(e.key, 10) - 1];
      if (r) { r.checked = true; r.focus(); r.dispatchEvent(new Event("change", { bubbles: true })); e.preventDefault(); }
      return;
    }
    var k = e.key.toLowerCase();
    if (k === "h") {
      var hint = main.querySelector('button[value=hint], [data-hint]');
      if (visible(hint)) { hint.click(); e.preventDefault(); }
    } else if (k === "n") {
      var next = main.querySelector('button[value=next]') ||
        Array.prototype.find.call(main.querySelectorAll('a.btn.primary'), function (a) { return /next|التالي|التَّالِي/i.test(a.textContent); });
      if (visible(next)) { next.click(); e.preventDefault(); }
    }
  });
})();

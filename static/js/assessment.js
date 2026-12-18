// Step-by-step form used by the interest test and the skill challenges.
(function () {
  "use strict";
  var form = document.querySelector("form[data-stepper]");
  if (!form) return;
  var steps = Array.prototype.slice.call(form.querySelectorAll(".step"));
  var prev = form.querySelector(".btn-prev"), next = form.querySelector(".btn-next"), submit = form.querySelector(".btn-submit");
  var label = form.querySelector(".step-label"), answered = form.querySelector(".answered-label"), bar = document.getElementById("stepbar");
  var isTest = form.getAttribute("action").indexOf("assessment") !== -1, i = 0;

  function groupsOk(step, mark) {
    var ok = true;
    step.querySelectorAll("[data-qgroup]").forEach(function (g) {
      if (g.dataset.required !== "true") return;
      var done = g.querySelector("input:checked") !== null;
      if (mark) g.classList.toggle("invalid", !done);
      if (!done) ok = false;
    });
    return ok;
  }
  function counts() {
    var total = steps.reduce(function (n, s) { return n + s.querySelectorAll("[data-qgroup]").length; }, 0);
    var done = 0;
    steps.forEach(function (st) {
      st.querySelectorAll("[data-qgroup]").forEach(function (g) {
        var ta = g.querySelector("textarea");
        if (g.querySelector("input:checked") || (ta && ta.value.trim())) done++;
      });
    });
    return { total: total, done: done };
  }
  function show(n) {
    i = n;
    steps.forEach(function (s, k) { s.hidden = k !== i; });
    prev.style.visibility = i === 0 ? "hidden" : "visible";
    next.hidden = i === steps.length - 1; submit.hidden = !next.hidden;
    label.textContent = (isTest ? "Page " : "Challenge ") + (i + 1) + " of " + steps.length;
    var c = counts();
    if (isTest) answered.textContent = c.done + " of " + c.total + " answered";
    bar.style.width = Math.round((i + 1) / steps.length * 100) + "%";
    steps[i].querySelector(".step-error").hidden = true;
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  next.addEventListener("click", function () {
    if (!groupsOk(steps[i], true)) { steps[i].querySelector(".step-error").hidden = false; return; }
    show(i + 1);
  });
  prev.addEventListener("click", function () { if (i > 0) show(i - 1); });
  form.addEventListener("change", function (e) {
    var g = e.target.closest("[data-qgroup]"); if (g) g.classList.remove("invalid");
    if (isTest) { var c = counts(); answered.textContent = c.done + " of " + c.total + " answered"; }
  });
  form.addEventListener("submit", function (e) {
    for (var k = 0; k < steps.length; k++) {
      if (!groupsOk(steps[k], true)) { e.preventDefault(); show(k); steps[k].querySelector(".step-error").hidden = false; return; }
    }
  });
  show(0);
})();

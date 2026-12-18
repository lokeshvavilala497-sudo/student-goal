// Draws every <canvas data-chart="radar|bar|hbar"> with Chart.js.
(function () {
  "use strict";
  if (typeof Chart === "undefined") return;
  var navy = "#0E2A5C", blue = "#2F6FE4";
  document.querySelectorAll("canvas[data-chart]").forEach(function (cv) {
    var type = cv.dataset.chart, labels = JSON.parse(cv.dataset.labels), values = JSON.parse(cv.dataset.values);
    var common = { responsive: true, plugins: { legend: { display: false } } };
    if (type === "radar") {
      new Chart(cv, { type: "radar", data: { labels: labels, datasets: [{ label: cv.dataset.label, data: values, backgroundColor: "rgba(47,111,228,.22)", borderColor: blue, pointBackgroundColor: navy, borderWidth: 2 }] },
        options: Object.assign({}, common, { scales: { r: { min: 0, max: 100, ticks: { stepSize: 25, backdropColor: "transparent" }, pointLabels: { font: { size: 12 } } } } }) });
    } else {
      var horizontal = type === "hbar";
      new Chart(cv, { type: "bar", data: { labels: labels, datasets: [{ label: cv.dataset.label, data: values, backgroundColor: blue, borderRadius: 6, maxBarThickness: 34 }] },
        options: Object.assign({}, common, { indexAxis: horizontal ? "y" : "x", scales: horizontal ? { x: { min: 0, max: 100 } } : { y: { min: 0, max: 100 } } }) });
    }
  });
})();

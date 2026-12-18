/* Placeholder shell JS: the real frontend replaces this file. */
(function () {
  "use strict";
  var view = document.getElementById("view");
  if (!view) return;
  fetch("/api/health")
    .then(function (response) { return response.json(); })
    .then(function (data) {
      view.textContent =
        "StudyPilot " + (data.version || "") + " — stato: " + (data.status || "sconosciuto");
    })
    .catch(function () {
      view.textContent = "StudyPilot — backend non raggiungibile.";
    });
})();

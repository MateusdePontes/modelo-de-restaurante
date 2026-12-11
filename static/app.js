(function () {
  var root = document.documentElement;
  var saved = null;
  try { saved = localStorage.getItem("tema"); } catch (e) {}
  var escuro = saved ? saved === "escuro" : window.matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.tema = escuro ? "escuro" : "claro";
  document.addEventListener("DOMContentLoaded", function () {
    document.getElementById("tema").addEventListener("click", function () {
      var proximo = root.dataset.tema === "escuro" ? "claro" : "escuro";
      root.dataset.tema = proximo;
      try { localStorage.setItem("tema", proximo); } catch (e) {}
    });
  });
})();

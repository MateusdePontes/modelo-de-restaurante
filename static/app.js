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

    var botoes = document.querySelectorAll("[data-filtro]");
    botoes.forEach(function (botao) {
      botao.addEventListener("click", function () {
        var filtro = botao.dataset.filtro;
        botoes.forEach(function (b) {
          b.classList.toggle("ativo", b === botao);
          b.setAttribute("aria-pressed", b === botao);
        });
        document.querySelectorAll(".prato").forEach(function (prato) {
          prato.hidden = filtro !== "todos" && prato.dataset.tags.split(" ").indexOf(filtro) === -1;
        });
        document.querySelectorAll(".cat").forEach(function (cat) {
          cat.hidden = !cat.querySelector(".prato:not([hidden])");
        });
      });
    });
  });
})();

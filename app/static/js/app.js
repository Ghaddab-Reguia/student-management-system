(function () {
  var body = document.body;
  var menu = document.getElementById("menu-btn");
  var scrim = document.getElementById("scrim");
  if (menu) menu.addEventListener("click", function () { body.classList.toggle("nav-open"); });
  if (scrim) scrim.addEventListener("click", function () { body.classList.remove("nav-open"); });

  // Toasts: dismiss on click, auto-hide after a few seconds.
  document.querySelectorAll(".toast").forEach(function (toast) {
    var hide = function () { toast.remove(); };
    toast.querySelector(".toast-close").addEventListener("click", hide);
    setTimeout(hide, 5000);
  });

  // Confirmation before any form marked with data-confirm is submitted.
  var dialog = document.getElementById("confirm-dialog");
  var text = document.getElementById("confirm-text");
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!form.dataset.confirm || !dialog || typeof dialog.showModal !== "function") {
      if (form.dataset.confirm && !window.confirm(form.dataset.confirm)) event.preventDefault();
      return;
    }
    event.preventDefault();
    text.textContent = form.dataset.confirm;
    dialog.returnValue = "";
    dialog.onclose = function () { if (dialog.returnValue === "confirm") form.submit(); };
    dialog.showModal();
  });

})();
// Live search: results update while typing, no need to press Search.
document.querySelectorAll("form.search").forEach(function (form) {
  var input = form.querySelector('input[name="q"]');
  var card = form.closest(".card");
  var timer, controller;

  function run() {
    var q = input.value.trim();
    var url = form.getAttribute("action") + (q ? "?q=" + encodeURIComponent(q) : "");
    if (controller) controller.abort();
    controller = new AbortController();
    fetch(url, { signal: controller.signal })
      .then(function (r) { return r.text(); })
      .then(function (html) {
        var doc = new DOMParser().parseFromString(html, "text/html");
        var fresh = doc.querySelector(".card");
        if (!fresh) return;
        // Update the result count, then swap everything below the toolbar.
        card.querySelector(".toolbar > .muted").textContent =
          fresh.querySelector(".toolbar > .muted").textContent;
        while (card.children.length > 1) card.removeChild(card.lastChild);
        Array.prototype.slice.call(fresh.children, 1).forEach(function (el) {
          card.appendChild(document.importNode(el, true));
        });
        history.replaceState(null, "", url);
      })
      .catch(function () { /* ignored: a newer search replaced this one */ });
  }

  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(run, 250);
  });
});

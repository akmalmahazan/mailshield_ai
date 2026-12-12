// MailShield page helpers: the light/dark switch, the sliding highlights, and the Scan again spinner.
// Everything here is extra polish: each control still works as a plain link or form without JavaScript.
(function () {
  var root = document.documentElement;
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---------- light/dark switch ----------
  var toggle = document.getElementById("mode-switch");
  if (toggle) {
    toggle.addEventListener("click", function (event) {
      event.preventDefault();
      var dark = root.getAttribute("data-theme") !== "dark";
      root.setAttribute("data-theme", dark ? "dark" : "light");
      toggle.setAttribute("aria-checked", dark ? "true" : "false");
      toggle.title = dark ? toggle.dataset.toLight : toggle.dataset.toDark;
      toggle.href = dark ? toggle.dataset.lightUrl : toggle.dataset.darkUrl;
      // remember it for the next page (not secret, so a normal cookie is fine)
      document.cookie = "theme=" + (dark ? "dark" : "light") + "; path=/; max-age=31536000; samesite=lax" +
        (location.protocol === "https:" ? "; secure" : "");
    });
  }

  // ---------- sliding highlight for the filters and the language switch ----------
  // Both are links to a new page, so the highlight slides first and the page opens right after.
  function glider(container, gliderClass) {
    var current = container.querySelector('a[aria-current="true"]');
    if (!current) return;
    var bar = document.createElement("span");
    bar.className = gliderClass;
    bar.setAttribute("aria-hidden", "true");
    container.appendChild(bar);

    function moveTo(link) {
      bar.style.width = link.offsetWidth + "px";
      bar.style.height = link.offsetHeight + "px";
      bar.style.transform = "translate(" + link.offsetLeft + "px," + link.offsetTop + "px)";
    }
    // place it under the current option without animating
    bar.style.transition = "none";
    moveTo(current);
    bar.getBoundingClientRect();
    bar.style.transition = "";
    container.classList.add("has-glider");
    window.addEventListener("resize", function () { moveTo(current); });

    container.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function (event) {
        if (link === current || event.metaKey || event.ctrlKey || event.shiftKey || reduceMotion) return;
        event.preventDefault();
        container.classList.add("is-moving");
        link.classList.add("is-target");
        moveTo(link);
        setTimeout(function () { window.location.href = link.href; }, 220);
      });
    });
  }
  document.querySelectorAll(".filters").forEach(function (el) { glider(el, "filter-glider"); });
  document.querySelectorAll(".lang").forEach(function (el) { glider(el, "lang-glider"); });

  // ---------- Scan again: keep the arrow spinning while the new scan runs ----------
  document.querySelectorAll(".band-head form").forEach(function (form) {
    form.addEventListener("submit", function () {
      var button = form.querySelector("button");
      if (button) button.classList.add("is-spinning");
    });
  });
})();

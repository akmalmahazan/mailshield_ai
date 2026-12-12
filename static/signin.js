// Sign-in page: example switcher with a sliding highlight, tappable evidence words,
// the lamp switching on, and a loading state on the Google button
(function () {
  var tabList = document.querySelector(".tabs");
  var tabs = Array.prototype.slice.call(document.querySelectorAll('.tabs [role="tab"]'));
  var glider = null;

  if (tabList) {
    glider = document.createElement("span");
    glider.className = "tab-glider";
    glider.setAttribute("aria-hidden", "true");
    tabList.insertBefore(glider, tabList.firstChild);
    tabList.classList.add("has-glider");
  }

  function moveGlider(tab) {
    if (!glider) return;
    glider.style.transform = "translateX(" + tab.offsetLeft + "px) scaleX(" + tab.offsetWidth + ")";
  }

  var moveTimer = null;
  function select(tab) {
    // while the highlight slides, let it show through; afterwards the button has its own white box
    if (tabList) {
      tabList.classList.add("moving");
      clearTimeout(moveTimer);
      moveTimer = setTimeout(function () { tabList.classList.remove("moving"); }, 280);
    }
    tabs.forEach(function (t) {
      var on = t === tab;
      var panel = document.getElementById(t.getAttribute("aria-controls"));
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      panel.hidden = !on;
      if (on) {
        panel.classList.remove("enter");
        void panel.offsetWidth; // restart the animation
        panel.classList.add("enter");
      }
    });
    moveGlider(tab);
  }

  tabs.forEach(function (tab, i) {
    tab.addEventListener("click", function () { select(tab); });
    tab.addEventListener("keydown", function (e) {
      var next = null;
      if (e.key === "ArrowRight") next = tabs[(i + 1) % tabs.length];
      if (e.key === "ArrowLeft") next = tabs[(i - 1 + tabs.length) % tabs.length];
      if (next) { e.preventDefault(); select(next); next.focus(); }
    });
  });

  function placeGlider() {
    var current = tabs.filter(function (t) { return t.getAttribute("aria-selected") === "true"; })[0];
    if (current) moveGlider(current);
  }
  window.addEventListener("resize", placeGlider);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(placeGlider);
  placeGlider();

  document.querySelectorAll(".letter").forEach(function (letter) {
    var reason = letter.querySelector(".reason");
    var hint = reason.textContent;
    letter.querySelectorAll(".ev").forEach(function (word) {
      word.addEventListener("click", function () {
        var wasOn = word.getAttribute("aria-pressed") === "true";
        letter.querySelectorAll(".ev").forEach(function (w) { w.setAttribute("aria-pressed", "false"); });
        reason.classList.remove("shown", "is-safe");
        if (wasOn) {
          reason.textContent = hint;
        } else {
          word.setAttribute("aria-pressed", "true");
          reason.textContent = "\u201C" + word.textContent + "\u201D \u2014 " + word.dataset.reason;
          void reason.offsetWidth;
          reason.classList.add("shown");
          if (word.classList.contains("safe")) reason.classList.add("is-safe");
        }
      });
    });
  });

  // Google button: switch the lamp on, show a spinner, then go to Google
  var google = document.querySelector(".btn-google");
  var lampHero = document.querySelector(".hx-lamp");
  var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (google) {
    google.addEventListener("click", function (e) {
      if (lampHero && !calm && !e.metaKey && !e.ctrlKey && !e.shiftKey) {
        e.preventDefault();
        lampHero.classList.add("lamp-on");
        var href = google.href;
        setTimeout(function () { window.location.href = href; }, 700);
      } else if (lampHero) {
        lampHero.classList.add("lamp-on");
      }
      var svg = google.querySelector("svg");
      var spinner = document.createElement("span");
      spinner.className = "loader";
      spinner.setAttribute("aria-hidden", "true");
      if (svg) svg.replaceWith(spinner);
      google.lastChild.textContent = " " + (google.dataset.loading || "");
      google.classList.add("is-loading");
      google.setAttribute("aria-busy", "true");
    });
  }

  // coming back with the browser's Back button: reset the page (lamp off again)
  window.addEventListener("pageshow", function (e) {
    if (e.persisted) window.location.reload();
  });
})();
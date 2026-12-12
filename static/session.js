// MailShield: sign the page out on its own when the session ends (Q8).
// The server is the real judge: it ends sessions after 30 minutes without activity or 1 hour
// after sign-in. This script only makes the page follow it on time, so results don't stay on
// screen, and warns 2 minutes before. Without JavaScript the server still ends the session.
(function () {
  var box = document.getElementById("session-timer");
  if (!box || !window.fetch) return;
  var d = box.dataset;
  var WARN_MS = 2 * 60 * 1000;   // show the banner 2 minutes before the end
  var CHECK_MS = 15 * 1000;      // compare with the real clock every 15 seconds
  var idleEnd = 0, maxEnd = 0, askedFor = null, busy = false;
  var banner = null, bannerText = null, stayButton = null, countdown = null;

  // Deadlines are real clock times, so a sleeping laptop or a slowed-down tab can't fool them.
  function setDeadlines(idleLeft, maxLeft) {
    var now = Date.now();
    idleEnd = now + idleLeft * 1000;
    maxEnd = now + maxLeft * 1000;
  }
  function endAt() { return Math.min(idleEnd, maxEnd); }
  function reason() { return maxEnd <= idleEnd ? "max" : "idle"; }

  function goEnded(why) {
    window.location.replace(d.endedUrl + "?reason=" + encodeURIComponent(why || reason()));
  }

  // Ask the server, which sees clicks from every open tab.
  function ask() {
    if (busy) return;
    busy = true;
    fetch(d.statusUrl, { credentials: "same-origin", cache: "no-store", headers: { "Accept": "application/json" } })
      .then(function (r) { return r.json(); })
      .then(function (s) {
        busy = false;
        if (!s.active) { goEnded(s.reason); return; }
        setDeadlines(s.idle_left, s.max_left);
        askedFor = endAt();
        check();
      })
      .catch(function () { busy = false; });  // offline: try again on the next check
  }

  function check() {
    var left = endAt() - Date.now();
    if (left <= 0) { ask(); return; }
    if (left <= WARN_MS) {
      // Before warning, make sure the user wasn't busy in another tab
      if (askedFor !== endAt()) { ask(); return; }
      showBanner();
    } else {
      hideBanner();
    }
  }

  function clock(ms) {
    var s = Math.max(0, Math.ceil(ms / 1000));
    return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
  }

  function updateBanner() {
    var left = endAt() - Date.now();
    if (left <= 0) { check(); return; }
    var maxSoon = reason() === "max";
    bannerText.textContent = (maxSoon ? d.textMax : d.textIdle).replace("{time}", clock(left));
    stayButton.hidden = maxSoon;  // the 1-hour limit can't be extended
  }

  function showBanner() {
    if (!banner) {
      banner = document.createElement("div");
      banner.className = "session-banner";
      banner.setAttribute("role", "alert");
      bannerText = document.createElement("p");
      stayButton = document.createElement("button");
      stayButton.type = "button";
      stayButton.className = "btn btn-primary btn-small";
      stayButton.textContent = d.stayLabel;
      stayButton.addEventListener("click", stay);
      banner.appendChild(bannerText);
      banner.appendChild(stayButton);
      document.body.appendChild(banner);
    }
    banner.hidden = false;
    updateBanner();
    if (!countdown) countdown = setInterval(updateBanner, 1000);
  }

  function hideBanner() {
    if (banner) banner.hidden = true;
    if (countdown) { clearInterval(countdown); countdown = null; }
  }

  // "Stay signed in": counts as activity on the server, so the 30 minutes start again
  function stay() {
    var form = new FormData();
    form.append("csrf_token", d.csrf);
    stayButton.disabled = true;
    fetch(d.stayUrl, { method: "POST", body: form, credentials: "same-origin", cache: "no-store", headers: { "Accept": "application/json" } })
      .then(function (r) { return r.json(); })
      .then(function (s) {
        stayButton.disabled = false;
        if (!s.active) { goEnded(s.reason); return; }
        setDeadlines(s.idle_left, s.max_left);
        askedFor = null;
        check();
      })
      .catch(function () { stayButton.disabled = false; });
  }

  setDeadlines(Number(d.idleLeft), Number(d.maxLeft));
  setInterval(check, CHECK_MS);
  // Coming back to the tab or waking the laptop: check straight away
  document.addEventListener("visibilitychange", function () { if (!document.hidden) check(); });
  window.addEventListener("focus", check);
  // Page shown again with the Back button after signing out: ask the server
  window.addEventListener("pageshow", function (e) { if (e.persisted) ask(); });
})();

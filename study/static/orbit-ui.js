/* Orbit NEET 2027 — Lightweight Progressive Enhancement (Phase 6, zero innerHTML) */
(function () {
  "use strict";

  var root = document.documentElement;
  var themeBtn = document.getElementById("theme-toggle");

  function currentTheme() {
    var attr = root.getAttribute("data-theme");
    if (attr === "light" || attr === "dark") return attr;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }

  function applyTheme(next) {
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("orbit_theme", next); } catch (_) {}
    if (themeBtn) {
      themeBtn.textContent = next === "dark" ? "Light" : "Dark";
      themeBtn.setAttribute("aria-label", "Switch to " + (next === "dark" ? "light" : "dark") + " theme");
    }
  }

  if (themeBtn) {
    applyTheme(currentTheme());
    themeBtn.addEventListener("click", function () {
      applyTheme(currentTheme() === "dark" ? "light" : "dark");
    });
  }

  // Mobile sidebar drawer toggle
  var menuBtn = document.getElementById("menu-toggle");
  var sidebar = document.getElementById("orbit-sidebar");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", function () {
      var open = sidebar.classList.toggle("is-open");
      menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && sidebar.classList.contains("is-open")) {
        sidebar.classList.remove("is-open");
        menuBtn.setAttribute("aria-expanded", "false");
        menuBtn.focus();
      }
    });
  }

  // Mark active nav links across sidebar and mobile bottom nav
  var path = location.pathname;
  document.querySelectorAll(".side-nav a, .bottom-nav a").forEach(function (a) {
    if (a.getAttribute("href") === path) {
      a.setAttribute("aria-current", "page");
    }
  });

  // Accessible password visibility toggle on login / account forms
  document.querySelectorAll("input[type='password']").forEach(function (inp) {
    if (inp.closest(".pw-wrap")) return;
    var wrap = document.createElement("div");
    wrap.className = "pw-wrap";
    inp.parentNode.insertBefore(wrap, inp);
    wrap.appendChild(inp);
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pw-toggle";
    btn.textContent = "Show";
    btn.setAttribute("aria-label", "Show password");
    btn.addEventListener("click", function () {
      var showing = inp.type === "text";
      inp.type = showing ? "password" : "text";
      btn.textContent = showing ? "Show" : "Hide";
      btn.setAttribute("aria-label", showing ? "Show password" : "Hide password");
    });
    wrap.appendChild(btn);
  });
})();

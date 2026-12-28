/* Orbit NEET 2027 — Progressive Enhancement (Phase 7, zero innerHTML) */
(function () {
  "use strict";

  var root = document.documentElement;
  var themeBtn = document.getElementById("theme-toggle");

  function currentTheme() {
    var attr = root.getAttribute("data-theme");
    if (attr === "light" || attr === "dark") return attr;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }

  function makeIcon(kind) {
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "1.9");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");
    if (kind === "sun") {
      var c = document.createElementNS(ns, "circle");
      c.setAttribute("cx", "12");
      c.setAttribute("cy", "12");
      c.setAttribute("r", "4");
      svg.appendChild(c);
      var p = document.createElementNS(ns, "path");
      p.setAttribute("d", "M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41");
      svg.appendChild(p);
    } else {
      var m = document.createElementNS(ns, "path");
      m.setAttribute("d", "M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z");
      svg.appendChild(m);
    }
    return svg;
  }

  function applyTheme(next) {
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("orbit_theme", next); } catch (_) {}
    if (themeBtn) {
      while (themeBtn.firstChild) themeBtn.removeChild(themeBtn.firstChild);
      themeBtn.appendChild(makeIcon(next === "dark" ? "sun" : "moon"));
      var label = document.createElement("span");
      label.textContent = next === "dark" ? "Light" : "Dark";
      themeBtn.appendChild(label);
      themeBtn.setAttribute("aria-label", "Switch to " + (next === "dark" ? "light" : "dark") + " theme");
    }
  }

  if (themeBtn) {
    applyTheme(currentTheme());
    themeBtn.addEventListener("click", function () {
      applyTheme(currentTheme() === "dark" ? "light" : "dark");
    });
  }

  // Mobile sidebar drawer + backdrop
  var menuBtn = document.getElementById("menu-toggle");
  var closeBtn = document.getElementById("drawer-close");
  var sidebar = document.getElementById("orbit-sidebar");
  var backdrop = document.getElementById("nav-backdrop");

  function setDrawer(open) {
    if (!sidebar) return;
    sidebar.classList.toggle("is-open", open);
    if (backdrop) backdrop.classList.toggle("is-open", open);
    document.body.classList.toggle("nav-locked", open);
    if (menuBtn) menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    if (!open && menuBtn) menuBtn.focus();
  }

  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", function () {
      setDrawer(!sidebar.classList.contains("is-open"));
    });
  }
  if (closeBtn) {
    closeBtn.addEventListener("click", function () { setDrawer(false); });
  }
  if (backdrop) {
    backdrop.addEventListener("click", function () { setDrawer(false); });
  }
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && sidebar && sidebar.classList.contains("is-open")) {
      setDrawer(false);
    }
  });

  // Active nav prefix matching across sub-routes
  var path = location.pathname;
  function navTarget(p) {
    if (p === "/") return "/";
    if (p.indexOf("/brain/") === 0 || p.indexOf("/mentor/") === 0) return "/brain/";
    if (p.indexOf("/map/") === 0) return "/map/";
    if (p.indexOf("/practice/") === 0 || p.indexOf("/quiz/") === 0 || p.indexOf("/start/") === 0) return "/practice/";
    if (p.indexOf("/diagnostics/") === 0) return "/diagnostics/";
    if (p.indexOf("/planner/") === 0 || p.indexOf("/coaching/") === 0) return "/planner/";
    if (p.indexOf("/review/") === 0 || p.indexOf("/mistake/") === 0 || p.indexOf("/learning/") === 0 || p.indexOf("/revise/") === 0) return "/review/";
    if (p.indexOf("/progress/") === 0) return "/progress/";
    if (p.indexOf("/settings/") === 0 || p.indexOf("/mock/") === 0) return "/settings/";
    if (p.indexOf("/qi/") === 0) return "/qi/";
    if (p.indexOf("/historical/") === 0) return "/historical/";
    if (p.indexOf("/ai/") === 0) return "/ai/";
    return p;
  }

  var target = navTarget(path);
  document.querySelectorAll(".side-nav a, .bottom-nav a").forEach(function (a) {
    var href = a.getAttribute("href");
    if (href === target || href === path) {
      a.setAttribute("aria-current", "page");
    }
  });

  // Update topbar title softly from page H1 when not explicitly set
  var topTitle = document.getElementById("topbar-title");
  var pageH1 = document.querySelector("main h1");
  if (topTitle && pageH1 && !topTitle.dataset.locked) {
    var text = (pageH1.textContent || "").trim().replace(/\s+/g, " ");
    if (text && text.length <= 42) topTitle.textContent = text;
  }

  // Accessible password visibility toggle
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

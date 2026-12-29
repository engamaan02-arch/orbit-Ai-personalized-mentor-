(function () {
  "use strict";
  var bar = document.querySelector(".mock-topbar");
  if (!bar) return;

  var remaining = parseInt(bar.getAttribute("data-remaining") || "0", 10);
  var saveUrl = bar.getAttribute("data-save-url");
  var submitForm = document.getElementById("mock-final-submit-form");
  var timerEl = document.getElementById("mock-timer");
  var stateEl = document.getElementById("mock-save-state");
  var form = document.getElementById("mock-answer-form");
  var markField = document.getElementById("mock-mark-field");
  var nextField = document.getElementById("mock-next-field");
  var deltaField = document.getElementById("mock-delta-seconds");
  var reviewBtn = document.getElementById("mock-review-btn");
  var clearBtn = document.getElementById("mock-clear-btn");
  var openSubmitBtn = document.getElementById("mock-open-submit");
  var cancelSubmitBtn = document.getElementById("mock-cancel-submit");
  var dialog = document.getElementById("mock-submit-dialog");
  var csrf = form ? (form.querySelector("[name=csrfmiddlewaretoken]") || {}).value : "";
  var enteredAt = Date.now();
  var submitted = false;

  function fmt(sec) {
    sec = Math.max(0, sec | 0);
    var h = Math.floor(sec / 3600);
    var m = Math.floor((sec % 3600) / 60);
    var s = sec % 60;
    return [h, m, s].map(function (v) { return String(v).padStart(2, "0"); }).join(":");
  }

  function tick() {
    if (timerEl) {
      timerEl.textContent = fmt(remaining);
      if (remaining <= 300) timerEl.className = "pill pill-warn";
    }
    if (remaining <= 0 && !submitted) {
      submitted = true;
      if (stateEl) stateEl.textContent = "Time up — submitting...";
      if (submitForm) submitForm.submit();
      return;
    }
    remaining -= 1;
  }
  tick();
  setInterval(tick, 1000);

  function deltaSecs() {
    var d = Math.max(0, Math.round((Date.now() - enteredAt) / 1000));
    enteredAt = Date.now();
    return Math.min(600, d);
  }

  function currentPayload() {
    var sel = form.querySelector("input[name=selected_display]:checked");
    var conf = form.querySelector("input[name=confidence]:checked");
    return {
      position: parseInt(form.querySelector("input[name=position]").value, 10),
      selected_display: sel ? parseInt(sel.value, 10) : null,
      marked_for_review: markField.value === "1",
      confidence: conf ? conf.value : "",
      delta_seconds: deltaSecs()
    };
  }

  function updatePaletteDot(pos, selVal, marked) {
    var dot = document.querySelector('[data-pal-pos="' + pos + '"]');
    if (!dot) return;
    var status = "unanswered";
    if (selVal !== null && marked) status = "answered_and_marked";
    else if (marked) status = "marked_for_review";
    else if (selVal !== null) status = "answered";
    dot.className = "pal-btn is-" + status + " is-current";
  }

  function autosave() {
    if (!form || submitted) return;
    var p = currentPayload();
    if (stateEl) stateEl.textContent = "Saving...";
    fetch(saveUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrf,
        "X-Requested-With": "XMLHttpRequest"
      },
      body: JSON.stringify(p)
    }).then(function (r) { return r.json(); }).then(function (res) {
      if (res.reason === "timer_expired_auto_submitted" || res.reason === "mock_already_submitted") {
        submitted = true;
        window.location.href = bar.getAttribute("data-result-url");
        return;
      }
      if (res.accepted) {
        if (typeof res.seconds_remaining === "number") remaining = res.seconds_remaining;
        if (stateEl) stateEl.textContent = "Saved";
        updatePaletteDot(p.position, p.selected_display, p.marked_for_review);
      } else if (stateEl) {
        stateEl.textContent = "Save issue — retry";
      }
    }).catch(function () {
      if (stateEl) stateEl.textContent = "Offline — will retry on save";
    });
  }

  if (form) {
    form.querySelectorAll("input[name=selected_display]").forEach(function (inp) {
      inp.addEventListener("change", function () {
        form.querySelectorAll(".mock-opt").forEach(function (l) { l.classList.remove("is-selected"); });
        var lbl = inp.closest(".mock-opt");
        if (lbl) lbl.classList.add("is-selected");
        autosave();
      });
    });
    form.querySelectorAll("input[name=confidence]").forEach(function (inp) {
      inp.addEventListener("change", autosave);
    });
    form.addEventListener("submit", function (e) {
      var btn = e.submitter;
      if (btn && btn.getAttribute("data-nav")) {
        nextField.value = btn.getAttribute("data-nav");
      }
      if (deltaField) deltaField.value = String(deltaSecs());
    });
  }

  if (clearBtn && form) {
    clearBtn.addEventListener("click", function () {
      form.querySelectorAll("input[name=selected_display]").forEach(function (inp) { inp.checked = false; });
      form.querySelectorAll(".mock-opt").forEach(function (l) { l.classList.remove("is-selected"); });
      autosave();
    });
  }

  if (reviewBtn && markField) {
    reviewBtn.addEventListener("click", function () {
      var nowMarked = markField.value !== "1";
      markField.value = nowMarked ? "1" : "0";
      reviewBtn.textContent = nowMarked ? "Unmark Review" : "Mark for Review";
      autosave();
    });
  }

  if (openSubmitBtn && dialog) {
    openSubmitBtn.addEventListener("click", function () {
      if (typeof dialog.showModal === "function") dialog.showModal();
      else dialog.setAttribute("open", "open");
    });
  }
  if (cancelSubmitBtn && dialog) {
    cancelSubmitBtn.addEventListener("click", function () {
      if (typeof dialog.close === "function") dialog.close();
      else dialog.removeAttribute("open");
    });
  }
  if (submitForm) {
    submitForm.addEventListener("submit", function () { submitted = true; });
  }
})();

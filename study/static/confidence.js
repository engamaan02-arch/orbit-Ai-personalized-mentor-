/* Full-Syllabus Chapter Confidence Matrix — progressive enhancement (zero innerHTML) */
(function () {
  "use strict";

  var root = document.getElementById("confidence-app");
  if (!root) return;

  var version = root.getAttribute("data-version");
  var saveUrl = root.getAttribute("data-save-url");
  var csrfInput = document.querySelector("input[name='csrfmiddlewaretoken']");
  var csrfToken = csrfInput ? csrfInput.value : "";

  var searchInput = document.getElementById("chapter-search");
  var tabButtons = Array.prototype.slice.call(document.querySelectorAll("[data-subject-tab]"));
  var cards = Array.prototype.slice.call(document.querySelectorAll("[data-chapter-card]"));
  var overallBar = document.getElementById("overall-progress-bar");
  var overallText = document.getElementById("overall-progress-text");
  var confirmBtn = document.getElementById("confirm-confidence-btn");
  var activeSubject = root.getAttribute("data-active-subject") || "Physics";

  function filterCards() {
    var q = (searchInput && searchInput.value ? searchInput.value : "").trim().toLowerCase();
    cards.forEach(function (card) {
      var subj = card.getAttribute("data-subject");
      var name = (card.getAttribute("data-search") || "").toLowerCase();
      var subjMatch = activeSubject === "All" || subj === activeSubject;
      var qMatch = !q || name.indexOf(q) !== -1;
      card.hidden = !(subjMatch && qMatch);
    });
    tabButtons.forEach(function (btn) {
      var isAct = btn.getAttribute("data-subject-tab") === activeSubject;
      btn.classList.toggle("is-active", isAct);
      btn.setAttribute("aria-selected", isAct ? "true" : "false");
    });
  }

  tabButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      activeSubject = btn.getAttribute("data-subject-tab");
      filterCards();
    });
  });
  if (searchInput) {
    searchInput.addEventListener("input", filterCards);
  }
  filterCards();

  function setStatusText(card, msg, isErr) {
    var el = card.querySelector("[data-save-state]");
    if (!el) return;
    el.textContent = msg;
    el.style.color = isErr ? "var(--err)" : "var(--ok)";
  }

  function updateSummary(data) {
    if (overallBar) {
      overallBar.max = data.total || 1;
      overallBar.value = data.completed || 0;
    }
    if (overallText) {
      overallText.textContent =
        data.completed + " / " + data.total + " chapters rated (" + data.pct + "%) · " +
        data.remaining + " remaining";
    }
    if (confirmBtn) {
      confirmBtn.disabled = !data.all_done;
    }
    if (data.subjects) {
      Object.keys(data.subjects).forEach(function (s) {
        var badge = document.querySelector('[data-subject-count="' + s + '"]');
        if (badge) {
          badge.textContent = data.subjects[s].completed + "/" + data.subjects[s].total;
        }
      });
    }
  }

  function saveCard(card, payload) {
    setStatusText(card, "Saving…", false);
    fetch(saveUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify(
        Object.assign(
          {
            version: version,
            node_id: Number(card.getAttribute("data-node-id")),
          },
          payload
        )
      ),
    })
      .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, data: d }; }); })
      .then(function (res) {
        if (!res.ok || !res.data.ok) {
          setStatusText(card, "Could not save", true);
          return;
        }
        card.setAttribute("data-status", res.data.status);
        setStatusText(card, "Saved", false);
        updateSummary(res.data);
      })
      .catch(function () {
        setStatusText(card, "Offline — retry", true);
      });
  }

  cards.forEach(function (card) {
    var slider = card.querySelector("[data-conf-slider]");
    var valLabel = card.querySelector("[data-conf-value]");
    var studySel = card.querySelector("[data-study-state]");
    var statusBtns = Array.prototype.slice.call(card.querySelectorAll("[data-status-btn]"));
    var timer = null;

    function markButtons(activeStatus) {
      statusBtns.forEach(function (b) {
        var isSel = b.getAttribute("data-status-btn") === activeStatus;
        b.classList.toggle("pill-accent", isSel);
      });
    }

    if (slider) {
      slider.addEventListener("input", function () {
        var v = Number(slider.value);
        if (valLabel) valLabel.textContent = v + "%";
        markButtons("rated");
        clearTimeout(timer);
        timer = setTimeout(function () {
          saveCard(card, {
            status: "rated",
            confidence: v,
            study_state: studySel ? studySel.value : "not_started",
          });
        }, 180);
      });
    }

    statusBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var st = btn.getAttribute("data-status-btn");
        markButtons(st);
        if (st === "rated") {
          var v = slider ? Number(slider.value) : 50;
          if (valLabel) valLabel.textContent = v + "%";
          saveCard(card, {
            status: "rated",
            confidence: v,
            study_state: studySel ? studySel.value : "not_started",
          });
        } else {
          if (valLabel) valLabel.textContent = st === "not_studied" ? "Not studied" : "Unsure";
          saveCard(card, {
            status: st,
            confidence: null,
            study_state: st === "not_studied" ? "not_started" : (studySel ? studySel.value : "partial"),
          });
        }
      });
    });

    if (studySel) {
      studySel.addEventListener("change", function () {
        var currentStatus = card.getAttribute("data-status") || "unanswered";
        if (currentStatus === "unanswered") return;
        saveCard(card, {
          status: currentStatus,
          confidence: currentStatus === "rated" && slider ? Number(slider.value) : null,
          study_state: studySel.value,
        });
      });
    }
  });
})();

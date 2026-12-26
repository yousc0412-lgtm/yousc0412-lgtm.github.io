/* ==========================================================================
   SeoulFinds — small, dependency-free site behaviour
   - mobile navigation toggle
   - category filter on the home page (also driven by the URL hash)
   - reading progress bar on article pages
   - header shadow on scroll
   ========================================================================== */
(function () {
  "use strict";

  var doc = document;
  var root = doc.documentElement;

  /* ---------- Mobile navigation ---------- */
  var toggle = doc.querySelector(".nav-toggle");
  var nav = doc.getElementById("site-nav");

  function closeNav() {
    if (!toggle) return;
    toggle.setAttribute("aria-expanded", "false");
    root.classList.remove("nav-open");
  }

  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = toggle.getAttribute("aria-expanded") === "true";
      toggle.setAttribute("aria-expanded", open ? "false" : "true");
      root.classList.toggle("nav-open", !open);
    });
    nav.addEventListener("click", function (event) {
      if (event.target.closest("a")) closeNav();
    });
    doc.addEventListener("keydown", function (event) {
      if (event.key === "Escape") closeNav();
    });
  }

  /* ---------- Category filter (home page) ---------- */
  var filterBar = doc.querySelector("[data-filter-bar]");
  var filterable = doc.querySelectorAll("[data-category]");
  var emptyState = doc.querySelector("[data-filter-empty]");

  var CATEGORY_LABELS = {
    "k-beauty": "K-Beauty",
    "buy-it-for-life": "Buy It For Life",
    "tech-everyday": "Tech & Everyday"
  };

  function setFilter(category, updateHash) {
    if (!filterBar) return;
    var valid = category === "all" || CATEGORY_LABELS[category];
    var active = valid ? category : "all";

    var buttons = filterBar.querySelectorAll("[data-filter]");
    for (var i = 0; i < buttons.length; i++) {
      var on = buttons[i].getAttribute("data-filter") === active;
      buttons[i].setAttribute("aria-pressed", on ? "true" : "false");
    }

    var shown = 0;
    for (var j = 0; j < filterable.length; j++) {
      var el = filterable[j];
      var match = active === "all" || el.getAttribute("data-category") === active;
      el.hidden = !match;
      if (match) shown++;
    }

    if (emptyState) emptyState.hidden = shown !== 0;

    if (updateHash) {
      var url = window.location.pathname + window.location.search;
      if (active === "all") {
        window.history.replaceState(null, "", url);
      } else {
        window.history.replaceState(null, "", url + "#" + active);
      }
    }
  }

  if (filterBar) {
    filterBar.addEventListener("click", function (event) {
      var button = event.target.closest("[data-filter]");
      if (!button) return;
      setFilter(button.getAttribute("data-filter"), true);
    });

    window.addEventListener("hashchange", function () {
      setFilter(window.location.hash.replace("#", ""), false);
    });

    var initial = window.location.hash.replace("#", "");
    setFilter(initial || "all", false);
  }

  /* ---------- Reading progress (article pages) ---------- */
  var progress = doc.querySelector(".read-progress");
  if (progress) {
    var ticking = false;
    var updateProgress = function () {
      var scrollable = doc.documentElement.scrollHeight - window.innerHeight;
      var ratio = scrollable > 0 ? window.scrollY / scrollable : 0;
      progress.style.transform = "scaleX(" + Math.min(1, Math.max(0, ratio)) + ")";
      ticking = false;
    };
    window.addEventListener("scroll", function () {
      if (!ticking) {
        window.requestAnimationFrame(updateProgress);
        ticking = true;
      }
    }, { passive: true });
    updateProgress();
  }

  /* ---------- Header shadow on scroll ---------- */
  var header = doc.querySelector(".site-header");
  if (header) {
    var onScroll = function () {
      header.classList.toggle("is-scrolled", window.scrollY > 8);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* ---------- Footer year ---------- */
  var yearEl = doc.querySelector("[data-current-year]");
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());
})();

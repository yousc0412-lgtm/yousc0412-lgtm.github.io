/* ==========================================================================
   SeoulFinds — Amazon affiliate link builder
   Reads window.SEULFIND_CONFIG.AMAZON_TAG (see assets/js/config.js) and
   applies it to every [data-amazon] and [data-amazon-asin] link on the page.
   No tag configured  ->  clean, untagged links are left as they are.
   ========================================================================== */
(function () {
  "use strict";

  var cfg = window.SEULFIND_CONFIG || {};
  var tag = String(cfg.AMAZON_TAG || "").trim();
  var domain = String(cfg.AMAZON_DOMAIN || "www.amazon.com").trim();

  function buildUrl(link) {
    var query = link.getAttribute("data-amazon");
    var asin = link.getAttribute("data-amazon-asin");
    var url;

    if (asin) {
      asin = asin.trim();
      if (!/^[A-Z0-9]{10}$/i.test(asin)) return null;
      url = new URL("https://" + domain + "/dp/" + asin.toUpperCase());
    } else if (query) {
      query = query.trim();
      if (!query) return null;
      url = new URL("https://" + domain + "/s");
      url.searchParams.set("k", query);
    } else {
      return null;
    }

    if (tag) url.searchParams.set("tag", tag);
    return url.toString();
  }

  function applyTag() {
    var links = document.querySelectorAll("a[data-amazon], a[data-amazon-asin]");
    for (var i = 0; i < links.length; i++) {
      var link = links[i];
      var href = buildUrl(link);
      if (!href) continue;
      link.setAttribute("href", href);
      link.setAttribute("rel", "sponsored nofollow noopener");
      link.setAttribute("target", "_blank");
      link.setAttribute("data-amazon-ready", "true");
    }
    /* Expose the active tag for debugging: window.SEULFIND_AMAZON_TAG */
    window.SEULFIND_AMAZON_TAG = tag;
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", applyTag);
  } else {
    applyTag();
  }
})();

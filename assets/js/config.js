/* ==========================================================================
   SeoulFinds — site configuration (the one place to edit)
   --------------------------------------------------------------------------
   AMAZON_TAG is the ONLY value you change to update every Amazon link on the
   site. A link is written as:

       <a data-amazon="Lodge 10.25 inch cast iron skillet" href="...">Check price</a>

   When this file loads, assets/js/affiliate.js turns that into:

       https://www.amazon.com/s?k=Lodge+10.25+inch+cast+iron+skillet&tag=seungchul20-20

   (and for product links, data-amazon-asin="B000000000" becomes
    https://www.amazon.com/dp/B000000000?tag=seungchul20-20).

   Leave AMAZON_TAG as "" to serve clean links with no tag at all.
   ========================================================================== */

window.SEULFIND_CONFIG = {
  SITE_NAME: "SeoulFinds",
  SITE_URL: "https://yousc0412-lgtm.github.io",
  CONTACT_EMAIL: "yousc0412@gmail.com",

  /* Amazon Associates (US) tracking tag — issued December 26, 2026 */
  AMAZON_TAG: "seungchul20-20",
  AMAZON_DOMAIN: "www.amazon.com"
};

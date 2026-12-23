// Confirmation pop-ups before destructive actions (SR-1): add data-confirm="message" to a form or button.
document.addEventListener("submit", function (e) {
  var msg = e.target.getAttribute("data-confirm");
  if (msg && !window.confirm(msg)) { e.preventDefault(); }
});
// Auto-hide success messages after a few seconds.
setTimeout(function () {
  document.querySelectorAll(".alert-success").forEach(function (el) { el.classList.remove("show"); });
}, 6000);

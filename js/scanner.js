// QR attendance scanner (SRS 4.5). Uses the camera (html5-qrcode) or a manually typed token.
(function () {
  var box = document.getElementById("scanner");
  if (!box) { return; }
  var url = box.dataset.url, eventId = box.dataset.event, csrf = box.dataset.csrf;
  var result = document.getElementById("scan-result");
  var busy = false;

  function show(ok, text) {
    result.className = "alert " + (ok ? "alert-success" : "alert-danger");
    result.textContent = text;
  }
  function send(token) {
    if (busy) { return; }
    busy = true;
    fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify({ event_id: eventId, token: token })
    }).then(function (r) { return r.json(); }).then(function (data) {
      show(data.ok, data.message);
      if (data.ok) { setTimeout(function () { window.location.reload(); }, 1200); }
    }).catch(function () { show(false, "Network error. Please try again."); })
      .finally(function () { setTimeout(function () { busy = false; }, 1500); });
  }

  document.getElementById("manual-form").addEventListener("submit", function (e) {
    e.preventDefault();
    var token = document.getElementById("manual-token").value.trim();
    if (token) { send(token); }
  });

  if (window.Html5Qrcode) {
    var scanner = new Html5Qrcode("reader");
    document.getElementById("start-camera").addEventListener("click", function () {
      scanner.start({ facingMode: "environment" }, { fps: 10, qrbox: 220 },
        function (text) { send(text); },
        function () { /* ignore scan errors */ }
      ).catch(function () { show(false, "Could not open the camera. Allow camera access or type the code below."); });
    });
  }
})();

// Register Service Worker and display live Online/Offline indicator
(function () {
  const badge = document.getElementById("net-status-badge");
  const swStatusEl = document.getElementById("sw-cache-status");

  function updateNetworkUI() {
    if (!badge) return;
    if (navigator.onLine) {
      badge.className = "badge badge-soft-green d-none d-md-inline-flex align-items-center gap-1 px-2 py-1";
      badge.innerHTML = '<span class="tg-status-dot bg-success"></span> Online';
    } else {
      badge.className = "badge badge-soft-amber d-inline-flex align-items-center gap-1 px-2 py-1";
      badge.innerHTML = '<span class="tg-status-dot bg-warning"></span> Offline Safety Mode';
    }
  }

  window.addEventListener("online", updateNetworkUI);
  window.addEventListener("offline", updateNetworkUI);
  updateNetworkUI();

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker
        .register("/sw.js", { scope: "/" })
        .then((reg) => {
          if (swStatusEl) {
            swStatusEl.textContent = "Active — Emergency contacts & safety guides cached for offline use.";
            swStatusEl.className = "text-success fw-semibold small";
          }
          reg.update().catch(() => null);
        })
        .catch(() => {
          if (swStatusEl) {
            swStatusEl.textContent = "Service worker unavailable in this browser context.";
            swStatusEl.className = "text-warning small";
          }
        });
    });
  } else if (swStatusEl) {
    swStatusEl.textContent = "Service workers are not supported by this browser.";
    swStatusEl.className = "text-warning small";
  }
})();

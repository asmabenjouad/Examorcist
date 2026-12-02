// Examorcit — client JS (< 60 lines, no framework)

// 1. Relic contemplation timer
function startRelicTimer(seconds, btnId, labelId) {
  let remaining = seconds;
  const btn = document.getElementById(btnId);
  const lbl = document.getElementById(labelId);
  if (!btn) return;
  btn.disabled = true;
  const iv = setInterval(() => {
    remaining--;
    const m = String(Math.floor(remaining / 60)).padStart(2, "0");
    const s = String(remaining % 60).padStart(2, "0");
    if (lbl) lbl.textContent = m + ":" + s;
    if (remaining <= 0) {
      clearInterval(iv);
      btn.disabled = false;
      btn.textContent = "C\u2019est fait\u00a0!";
      if (lbl) lbl.textContent = "00:00";
    }
  }, 1000);
}

// 2. Toasts — auto-dismiss after 3 s
function dismissToasts() {
  document.querySelectorAll(".toast").forEach(function(t) {
    if (t.dataset.dismissed) return;
    t.dataset.dismissed = "1";
    setTimeout(function() { t.classList.add("toast--hide"); }, 3000);
    setTimeout(function() { if (t.parentNode) t.parentNode.removeChild(t); }, 3400);
  });
}

document.addEventListener("htmx:afterSettle", dismissToasts);
document.addEventListener("DOMContentLoaded", dismissToasts);

// 3. Two-click confirm for destructive buttons
document.addEventListener("click", function(e) {
  const btn = e.target.closest("[data-confirm]");
  if (!btn) return;
  if (!btn.dataset.confirmArmed) {
    e.preventDefault();
    btn.dataset.confirmArmed = "1";
    const orig = btn.textContent;
    btn.textContent = btn.dataset.confirm;
    btn.classList.add("btn-danger");
    setTimeout(function() {
      btn.dataset.confirmArmed = "";
      btn.textContent = orig;
      btn.classList.remove("btn-danger");
    }, 3000);
  }
});

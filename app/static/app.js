// Examorcist — client JS

// ── 1. Relic contemplation timer ────────────────────────────────────────────
function startRelicTimer(seconds, btnId, labelId) {
  var remaining = seconds;
  var btn = document.getElementById(btnId);
  var lbl = document.getElementById(labelId);
  if (!btn) return;
  btn.disabled = true;
  var iv = setInterval(function () {
    remaining--;
    var m = String(Math.floor(remaining / 60)).padStart(2, "0");
    var s = String(remaining % 60).padStart(2, "0");
    if (lbl) lbl.textContent = m + ":" + s;
    if (remaining <= 0) {
      clearInterval(iv);
      btn.disabled = false;
      btn.textContent = "C\u2019est fait\u00a0!";
      if (lbl) lbl.textContent = "00:00";
    }
  }, 1000);
}

// ── 2. Toasts — auto-dismiss after 3 s ──────────────────────────────────────
function dismissToasts() {
  document.querySelectorAll(".toast").forEach(function (t) {
    if (t.dataset.dismissed) return;
    t.dataset.dismissed = "1";
    setTimeout(function () { t.classList.add("toast--hide"); }, 3000);
    setTimeout(function () { if (t.parentNode) t.parentNode.removeChild(t); }, 3400);
  });
}
document.addEventListener("htmx:afterSettle", dismissToasts);
document.addEventListener("DOMContentLoaded",  dismissToasts);

// ── 3. Two-click confirm for destructive buttons ─────────────────────────────
document.addEventListener("click", function (e) {
  var btn = e.target.closest("[data-confirm]");
  if (!btn) return;
  if (!btn.dataset.confirmArmed) {
    e.preventDefault();
    btn.dataset.confirmArmed = "1";
    var orig = btn.textContent;
    btn.textContent = btn.dataset.confirm;
    btn.classList.add("btn-danger");
    setTimeout(function () {
      btn.dataset.confirmArmed = "";
      btn.textContent = orig;
      btn.classList.remove("btn-danger");
    }, 3000);
  }
});

// ── 4. Sound hooks ───────────────────────────────────────────────────────────
//
// WHY CLICK, NOT htmx:afterRequest
// ---------------------------------
// htmx 1.9.x fires afterRequest on the triggering element AFTER the DOM swap.
// With hx-swap="outerHTML", the element is removed from the DOM before the
// event fires, so htmx re-fires it on a surviving ancestor — which has no
// data-sound. closest() on the detached element would work, but we never
// receive it reliably on document.
//
// The click event fires BEFORE htmx processes the request, while the element
// is still in the DOM. This is the correct place to play sounds for htmx
// buttons and form submits.
//
// data-sound="sword"  → button ✓ in plan (hx-post /tasks/:id/done)
// data-sound="coin"   → button Acheter in loot panel
// data-sound="place"  → form + button in spots list
// data-sound="ghost"  → task form (handled via htmx:beforeRequest — form
//                        submit doesn't always generate a click on the button
//                        when triggered by Enter key)

document.addEventListener("click", function (e) {
  if (!window.SoundEngine) return;

  // Walk up from click target to find data-sound
  var target = e.target.closest("[data-sound]");
  if (!target) return;

  var snd = target.dataset.sound;

  // Don't fire for disabled buttons
  if (target.disabled) return;

  // Don't fire if this is a data-confirm button waiting for second click
  if (target.dataset.confirmArmed === undefined && target.hasAttribute("data-confirm")) return;

  if (snd === "sword") SoundEngine.sword();
  if (snd === "coin")  SoundEngine.coin();
  if (snd === "place") SoundEngine.place();
  // ghost is fired via htmx:beforeRequest below (covers Enter key submit too)
});

// ghost: use htmx:beforeRequest so it fires before the swap,
// triggered on the form element which stays in DOM (task form is innerHTML swap
// on #plan, the form itself is never swapped out).
document.addEventListener("htmx:beforeRequest", function (e) {
  if (!window.SoundEngine) return;
  var el = e.detail.elt;
  if (!el) return;
  var target = el.closest ? el.closest("[data-sound]") : null;
  if (!target) return;
  if (target.dataset.sound === "ghost") SoundEngine.ghost();
});

// ── 5. Sync mute button on load ──────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", function () {
  var btn = document.getElementById("mute-btn");
  if (btn && window.SoundEngine) SoundEngine.syncBtn(btn);
});

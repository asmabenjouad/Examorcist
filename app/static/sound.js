/**
 * Examorcist — Sound Engine  (Web Audio API, zero external files)
 *
 * Public API  :  SoundEngine.init()
 *                SoundEngine.ghost()    — tâche ajoutée
 *                SoundEngine.sword()    — tâche validée (✓)
 *                SoundEngine.coin()     — achat boutique
 *                SoundEngine.place()    — repaire ajouté
 *                SoundEngine.toggleMute(btn)
 *
 * Mute state  :  persisted in localStorage under key "examorcist_muted"
 * Autoplay    :  AudioContext created lazily on first user gesture
 */

(function () {
  "use strict";

  /* ── State ──────────────────────────────────────────────────────────────── */
  var _ctx         = null;
  var _masterGain  = null;
  var _ambiStarted = false;
  var _muted       = (localStorage.getItem("examorcist_muted") === "1");

  /* ── Context bootstrap ──────────────────────────────────────────────────── */
  function _ensureCtx() {
    if (_ctx) return _ctx;
    _ctx = new (window.AudioContext || window.webkitAudioContext)();
    _masterGain = _ctx.createGain();
    _masterGain.gain.value = _muted ? 0 : 1;
    _masterGain.connect(_ctx.destination);
    return _ctx;
  }

  function _resumeCtx() {
    _ensureCtx();
    return (_ctx.state === "suspended") ? _ctx.resume() : Promise.resolve();
  }

  /* ── 1. Ambient soundscape ──────────────────────────────────────────────
   *
   *  Layer A — dark pad
   *    Three sine oscillators (110, 110.4, 109.7 Hz — sub-bass register).
   *    Their fractional detune creates a very slow, natural beating that
   *    feels like the house breathing. Low-passed at 500 Hz: warm, no buzz.
   *    A 0.018 Hz LFO (≈55 s cycle) swells volume ±8 %.
   *
   *  Layer B — ghost harmony
   *    Two sines an octave up (220 / 221 Hz), very low gain.
   *    A 0.013 Hz LFO drifts independently for an eerie shimmer.
   *
   *  Layer C — cold wind
   *    White noise looped at 0.12× speed, band-passed 200 Hz then
   *    low-passed 450 Hz — no hiss, just an airy rumble.
   *    A 0.025 Hz swell LFO.
   *
   *  Master gain: 0.18.  Fade-in: 6 s.
   * ─────────────────────────────────────────────────────────────────────── */
  function _startAmbiance() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;
    var sr  = ctx.sampleRate;

    /* Layer A */
    var padBus = ctx.createGain();
    padBus.gain.value = 1;
    [110, 110.4, 109.7].forEach(function (f) {
      var o = ctx.createOscillator();
      o.type = "sine";
      o.frequency.value = f;
      var g = ctx.createGain();
      g.gain.value = 0.3;
      o.connect(g); g.connect(padBus);
      o.start(now);
    });
    var padLP = ctx.createBiquadFilter();
    padLP.type = "lowpass"; padLP.frequency.value = 500; padLP.Q.value = 0.4;
    padBus.connect(padLP);
    var lfoA = ctx.createOscillator();
    lfoA.type = "sine"; lfoA.frequency.value = 0.018;
    var lfoAg = ctx.createGain(); lfoAg.gain.value = 0.08;
    lfoA.connect(lfoAg); lfoA.start(now);
    var padOut = ctx.createGain(); padOut.gain.value = 0.6;
    lfoAg.connect(padOut.gain);
    padLP.connect(padOut);

    /* Layer B */
    var harmBus = ctx.createGain(); harmBus.gain.value = 1;
    [220, 221].forEach(function (f) {
      var o = ctx.createOscillator();
      o.type = "sine"; o.frequency.value = f;
      var g = ctx.createGain(); g.gain.value = 0.18;
      o.connect(g); g.connect(harmBus);
      o.start(now);
    });
    var harmLP = ctx.createBiquadFilter();
    harmLP.type = "lowpass"; harmLP.frequency.value = 600; harmLP.Q.value = 0.3;
    harmBus.connect(harmLP);
    var lfoB = ctx.createOscillator();
    lfoB.type = "sine"; lfoB.frequency.value = 0.013;
    var lfoBg = ctx.createGain(); lfoBg.gain.value = 0.06;
    lfoB.connect(lfoBg); lfoB.start(now);
    var harmOut = ctx.createGain(); harmOut.gain.value = 0.45;
    lfoBg.connect(harmOut.gain);
    harmLP.connect(harmOut);

    /* Layer C */
    var windLen = sr * 4;
    var windBuf = ctx.createBuffer(1, windLen, sr);
    var wd = windBuf.getChannelData(0);
    for (var i = 0; i < windLen; i++) wd[i] = Math.random() * 2 - 1;
    var wind = ctx.createBufferSource();
    wind.buffer = windBuf; wind.loop = true; wind.playbackRate.value = 0.12;
    var windBP = ctx.createBiquadFilter();
    windBP.type = "bandpass"; windBP.frequency.value = 200; windBP.Q.value = 0.5;
    var windLP = ctx.createBiquadFilter();
    windLP.type = "lowpass"; windLP.frequency.value = 450; windLP.Q.value = 0.4;
    wind.connect(windBP); windBP.connect(windLP);
    var lfoC = ctx.createOscillator();
    lfoC.type = "sine"; lfoC.frequency.value = 0.025;
    var lfoCg = ctx.createGain(); lfoCg.gain.value = 0.035;
    lfoC.connect(lfoCg); lfoC.start(now);
    var windOut = ctx.createGain(); windOut.gain.value = 0.14;
    lfoCg.connect(windOut.gain);
    windLP.connect(windOut);
    wind.start(now);

    /* Master */
    var ambi = ctx.createGain();
    ambi.gain.setValueAtTime(0, now);
    ambi.gain.linearRampToValueAtTime(0.18, now + 6); // gentle 6 s fade-in
    padOut.connect(ambi);
    harmOut.connect(ambi);
    windOut.connect(ambi);
    ambi.connect(_masterGain);

    /* Distant night-bird chirps */
    _scheduleChirp();
  }

  /* Sparse FM bird chirp — appears every 20–45 s */
  function _chirp() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;
    var out = ctx.createGain();
    out.gain.setValueAtTime(0, now);
    out.gain.linearRampToValueAtTime(0.45, now + 0.04);
    out.gain.linearRampToValueAtTime(0,    now + 0.55);
    out.connect(_masterGain);

    var car = ctx.createOscillator();
    car.type = "sine";
    car.frequency.setValueAtTime(1380, now);
    car.frequency.exponentialRampToValueAtTime(1050, now + 0.4);
    var mod = ctx.createOscillator();
    mod.type = "sine"; mod.frequency.value = 275;
    var modg = ctx.createGain(); modg.gain.value = 85;
    mod.connect(modg); modg.connect(car.frequency);
    var env = ctx.createGain();
    env.gain.setValueAtTime(0, now);
    env.gain.linearRampToValueAtTime(0.2, now + 0.04);
    env.gain.linearRampToValueAtTime(0,   now + 0.45);
    car.connect(env); env.connect(out);

    car.start(now); car.stop(now + 0.6);
    mod.start(now); mod.stop(now + 0.6);
  }

  function _scheduleChirp() {
    var delay = 20000 + Math.random() * 25000;
    setTimeout(function () {
      if (_ambiStarted) { _chirp(); _scheduleChirp(); }
    }, delay);
  }

  /* ── 2. Ghost — tâche ajoutée ───────────────────────────────────────────
   *  Glissando descendant 320→160 Hz avec vibrato, suivi d'une montée
   *  120→220 Hz — apparition fantomatique douce. Passe-bas 1800 Hz.
   * ─────────────────────────────────────────────────────────────────────── */
  function _ghost() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;

    var lp = ctx.createBiquadFilter();
    lp.type = "lowpass"; lp.frequency.value = 1800; lp.Q.value = 0.6;
    lp.connect(_masterGain);

    function _moan(t0, f0, f1, dur, vol) {
      var o = ctx.createOscillator();
      o.type = "sine";
      o.frequency.setValueAtTime(f0, t0);
      o.frequency.exponentialRampToValueAtTime(f1, t0 + dur);
      /* vibrato */
      var vib = ctx.createOscillator();
      vib.type = "sine"; vib.frequency.value = 5.2;
      var vibg = ctx.createGain(); vibg.gain.value = 7;
      vib.connect(vibg); vibg.connect(o.frequency);
      var env = ctx.createGain();
      env.gain.setValueAtTime(0, t0);
      env.gain.linearRampToValueAtTime(vol,  t0 + dur * 0.15);
      env.gain.setValueAtTime(vol,            t0 + dur * 0.7);
      env.gain.linearRampToValueAtTime(0,     t0 + dur);
      o.connect(env); env.connect(lp);
      vib.start(t0); o.start(t0);
      vib.stop(t0 + dur + 0.05); o.stop(t0 + dur + 0.05);
    }

    _moan(now,        320, 160, 1.2, 0.26);  // descente
    _moan(now + 0.9,  120, 220, 0.9, 0.14);  // remontée subtile
  }

  /* ── 3. Sword — tâche validée ───────────────────────────────────────────
   *  Burst de bruit filtré (impact) + tintement triangle (ring) + whoosh.
   * ─────────────────────────────────────────────────────────────────────── */
  function _sword() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;
    var sr  = ctx.sampleRate;

    /* impact */
    var nb = ctx.createBuffer(1, sr * 0.07, sr);
    var nd = nb.getChannelData(0);
    for (var i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1;
    var ns = ctx.createBufferSource(); ns.buffer = nb;
    var nbp = ctx.createBiquadFilter();
    nbp.type = "bandpass"; nbp.frequency.value = 2200; nbp.Q.value = 0.9;
    var ne = ctx.createGain();
    ne.gain.setValueAtTime(0.85, now);
    ne.gain.exponentialRampToValueAtTime(0.001, now + 0.07);
    ns.connect(nbp); nbp.connect(ne); ne.connect(_masterGain);
    ns.start(now);

    /* ring */
    var ring = ctx.createOscillator();
    ring.type = "triangle";
    ring.frequency.setValueAtTime(1900, now);
    ring.frequency.exponentialRampToValueAtTime(850, now + 0.28);
    var re = ctx.createGain();
    re.gain.setValueAtTime(0.32, now);
    re.gain.exponentialRampToValueAtTime(0.001, now + 0.32);
    ring.connect(re); re.connect(_masterGain);
    ring.start(now); ring.stop(now + 0.33);

    /* whoosh */
    var wb = ctx.createBuffer(1, sr * 0.28, sr);
    var wd2 = wb.getChannelData(0);
    for (var j = 0; j < wd2.length; j++) wd2[j] = Math.random() * 2 - 1;
    var ws = ctx.createBufferSource(); ws.buffer = wb;
    var wlp = ctx.createBiquadFilter();
    wlp.type = "lowpass";
    wlp.frequency.setValueAtTime(700, now + 0.04);
    wlp.frequency.exponentialRampToValueAtTime(70, now + 0.28);
    var we = ctx.createGain();
    we.gain.setValueAtTime(0.13, now + 0.04);
    we.gain.exponentialRampToValueAtTime(0.001, now + 0.28);
    ws.connect(wlp); wlp.connect(we); we.connect(_masterGain);
    ws.start(now + 0.04);
  }

  /* ── 4. Coin — achat boutique ───────────────────────────────────────────
   *  Cascade de 5 micro-impacts métalliques (pièces qui tombent et s'entrechoquent).
   *  Chaque impact = oscillateur triangle haute fréquence + bruit blanc court
   *  filtré passe-bande, décroissance très rapide (~120 ms).
   *  Décalages : 0 / 55 / 105 / 165 / 230 ms — irréguliers pour le naturel.
   *  Fréquences décroissantes (2800 → 2000 Hz) : imite des pièces de tailles
   *  différentes. Tout passe par _masterGain → soumis au Mute global.
   * ─────────────────────────────────────────────────────────────────────── */
  function _coin() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;

    // Each impact: triangle ring + filtered noise transient
    function _impact(t, freq, vol) {
      // Metallic ring
      var o = ctx.createOscillator();
      o.type = "triangle";
      o.frequency.setValueAtTime(freq, t);
      o.frequency.exponentialRampToValueAtTime(freq * 0.68, t + 0.11);
      var hp = ctx.createBiquadFilter();
      hp.type = "highpass"; hp.frequency.value = 1200;
      var eg = ctx.createGain();
      eg.gain.setValueAtTime(0,   t);
      eg.gain.linearRampToValueAtTime(vol,   t + 0.004); // very sharp attack
      eg.gain.exponentialRampToValueAtTime(0.001, t + 0.12); // fast decay
      o.connect(hp); hp.connect(eg); eg.connect(_masterGain);
      o.start(t); o.stop(t + 0.13);

      // Noise click (impact transient)
      var bufLen = Math.floor(ctx.sampleRate * 0.018);
      var buf = ctx.createBuffer(1, bufLen, ctx.sampleRate);
      var bd  = buf.getChannelData(0);
      for (var i = 0; i < bufLen; i++) bd[i] = Math.random() * 2 - 1;
      var ns = ctx.createBufferSource(); ns.buffer = buf;
      var bp = ctx.createBiquadFilter();
      bp.type = "bandpass"; bp.frequency.value = freq * 0.9; bp.Q.value = 1.2;
      var ng = ctx.createGain();
      ng.gain.setValueAtTime(vol * 0.55, t);
      ng.gain.exponentialRampToValueAtTime(0.001, t + 0.018);
      ns.connect(bp); bp.connect(ng); ng.connect(_masterGain);
      ns.start(t);
    }

    // 5 impacts — irregular offsets, slightly descending frequencies
    var hits = [
      { dt: 0.000, freq: 2800, vol: 0.36 },
      { dt: 0.055, freq: 2550, vol: 0.30 },
      { dt: 0.105, freq: 2350, vol: 0.34 },
      { dt: 0.165, freq: 2150, vol: 0.26 },
      { dt: 0.230, freq: 2020, vol: 0.20 },
    ];
    hits.forEach(function (h) { _impact(now + h.dt, h.freq, h.vol); });
  }

  /* ── 5. Place — repaire ajouté ──────────────────────────────────────────
   *  Accord étouffé et mystérieux : deux notes douces montantes (tierce
   *  mineure : 432 → 514 Hz). FM léger pour un timbre de cloche feutrée.
   *  Passe-bas 2000 Hz. Court (< 0.8 s), discret.
   * ─────────────────────────────────────────────────────────────────────── */
  function _place() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;

    function _bell(t0, freq, dur) {
      var car = ctx.createOscillator();
      car.type = "sine"; car.frequency.value = freq;
      var mod = ctx.createOscillator();
      mod.type = "sine"; mod.frequency.value = freq * 2.003;
      var modg = ctx.createGain(); modg.gain.value = 16;
      mod.connect(modg); modg.connect(car.frequency);
      var lp = ctx.createBiquadFilter();
      lp.type = "lowpass"; lp.frequency.value = 2000; lp.Q.value = 0.4;
      var env = ctx.createGain();
      env.gain.setValueAtTime(0, t0);
      env.gain.linearRampToValueAtTime(0.2,  t0 + 0.055);
      env.gain.setValueAtTime(0.2,            t0 + dur * 0.5);
      env.gain.linearRampToValueAtTime(0,     t0 + dur);
      car.connect(lp); lp.connect(env); env.connect(_masterGain);
      car.start(t0); car.stop(t0 + dur + 0.02);
      mod.start(t0); mod.stop(t0 + dur + 0.02);
    }

    _bell(now,        432, 0.42);
    _bell(now + 0.21, 514, 0.46);
  }

  /* ── Mute / unmute ──────────────────────────────────────────────────────── */
  function _applyMute(muted) {
    _muted = muted;
    localStorage.setItem("examorcist_muted", muted ? "1" : "0");
    if (_masterGain && _ctx) {
      _masterGain.gain.cancelScheduledValues(_ctx.currentTime);
      _masterGain.gain.setTargetAtTime(muted ? 0 : 1, _ctx.currentTime, 0.06);
    }
  }

  function _updateBtn(btn) {
    if (!btn) return;
    btn.textContent   = _muted ? "🔊 Unmute" : "🔇 Mute";
    btn.setAttribute("aria-pressed", String(_muted));
    btn.setAttribute("aria-label",   _muted ? "Réactiver le son" : "Couper le son");
  }

  /* ── Public API ─────────────────────────────────────────────────────────── */
  window.SoundEngine = {

    /** Must be called from a user-gesture handler (unblocks autoplay). */
    init: function () {
      _resumeCtx().then(function () {
        if (!_ambiStarted) {
          _ambiStarted = true;
          _startAmbiance();
        }
      });
    },

    ghost: function () {
      _resumeCtx().then(function () {
        if (!_ambiStarted) { _ambiStarted = true; _startAmbiance(); }
        _ghost();
      });
    },

    sword: function () {
      _resumeCtx().then(function () {
        if (!_ambiStarted) { _ambiStarted = true; _startAmbiance(); }
        _sword();
      });
    },

    coin: function () {
      _resumeCtx().then(function () {
        if (!_ambiStarted) { _ambiStarted = true; _startAmbiance(); }
        _coin();
      });
    },

    place: function () {
      _resumeCtx().then(function () {
        if (!_ambiStarted) { _ambiStarted = true; _startAmbiance(); }
        _place();
      });
    },

    toggleMute: function (btn) {
      _resumeCtx().then(function () {
        _applyMute(!_muted);
        _updateBtn(btn);
        if (!_ambiStarted) { _ambiStarted = true; _startAmbiance(); }
      });
    },

    /** Sync button label to stored mute state (call on DOMContentLoaded). */
    syncBtn: function (btn) {
      _updateBtn(btn);
    },
  };

})();

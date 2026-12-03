/**
 * Examorcit — Sound Engine (Web Audio API, no external files)
 *
 * Ambiance : soft night soundscape — silky pad + night breeze + distant birds
 * ghost()  : ghostly moan when a task is added
 * sword()  : blade impact when a task is marked done
 */

(function () {
  "use strict";

  // ---------------------------------------------------------------------------
  // State
  // ---------------------------------------------------------------------------
  let _ctx          = null;
  let _muted        = false;
  let _ambiStarted  = false;
  let _masterGain   = null;

  // ---------------------------------------------------------------------------
  // Context helpers
  // ---------------------------------------------------------------------------
  function _ensureCtx() {
    if (_ctx) return _ctx;
    _ctx = new (window.AudioContext || window.webkitAudioContext)();
    _masterGain = _ctx.createGain();
    _masterGain.gain.value = 1;
    _masterGain.connect(_ctx.destination);
    return _ctx;
  }

  function _resumeCtx() {
    _ensureCtx();
    if (_ctx.state === "suspended") return _ctx.resume();
    return Promise.resolve();
  }

  // ---------------------------------------------------------------------------
  // 1. Night ambiance
  //
  //    Layer A — silky pad
  //      Three sine oscillators at 220, 221.5 and 219 Hz. Their slow natural
  //      beating sounds like a soft chord breathing in the dark.
  //      A 0.02 Hz LFO (one cycle every 50 s) gently swells the volume.
  //      Low-passed at 900 Hz — warm, never buzzy.
  //
  //    Layer B — night breeze
  //      White noise slowed to 0.15× playback rate, band-passed at 300 Hz
  //      then low-passed at 600 Hz. Sounds like wind through leaves, no hiss.
  //      A 0.03 Hz swell LFO makes it gust and fade.
  //
  //    Layer C — distant night birds
  //      Short FM-synthesized chirps scheduled randomly every 15–40 s.
  //      Each call fades in and out to suggest distance.
  //
  //    Master gain: 0.22 — present and pleasant, never fatiguing.
  //    5-second fade-in on start to avoid any click.
  // ---------------------------------------------------------------------------
  function _startAmbiance() {
    const ctx = _ensureCtx();
    const now = ctx.currentTime;
    const sr  = ctx.sampleRate;

    // ── Layer A : silky pad ──────────────────────────────────────────────────
    var padMix = ctx.createGain();
    padMix.gain.value = 0.55;

    [220, 221.5, 219].forEach(function (freq) {
      var o = ctx.createOscillator();
      o.type = "sine";
      o.frequency.value = freq;
      var g = ctx.createGain();
      g.gain.value = 0.33;
      o.connect(g);
      g.connect(padMix);
      o.start(now);
    });

    var padLP = ctx.createBiquadFilter();
    padLP.type = "lowpass";
    padLP.frequency.value = 900;
    padLP.Q.value = 0.3;
    padMix.connect(padLP);

    var padLFO = ctx.createOscillator();
    padLFO.type = "sine";
    padLFO.frequency.value = 0.02;
    var padLFOGain = ctx.createGain();
    padLFOGain.gain.value = 0.06;
    padLFO.connect(padLFOGain);
    padLFO.start(now);

    var padOut = ctx.createGain();
    padOut.gain.value = 0.55;
    padLFOGain.connect(padOut.gain);
    padLP.connect(padOut);

    // ── Layer B : night breeze ───────────────────────────────────────────────
    var breezeLen = sr * 3;
    var breezeBuf = ctx.createBuffer(1, breezeLen, sr);
    var bd = breezeBuf.getChannelData(0);
    for (var i = 0; i < breezeLen; i++) bd[i] = Math.random() * 2 - 1;

    var breeze = ctx.createBufferSource();
    breeze.buffer = breezeBuf;
    breeze.loop = true;
    breeze.playbackRate.value = 0.15;

    var breezeBP = ctx.createBiquadFilter();
    breezeBP.type = "bandpass";
    breezeBP.frequency.value = 300;
    breezeBP.Q.value = 0.6;

    var breezeLP = ctx.createBiquadFilter();
    breezeLP.type = "lowpass";
    breezeLP.frequency.value = 600;
    breezeLP.Q.value = 0.4;

    breeze.connect(breezeBP);
    breezeBP.connect(breezeLP);

    var breezeLFO = ctx.createOscillator();
    breezeLFO.type = "sine";
    breezeLFO.frequency.value = 0.03;
    var breezeLFOGain = ctx.createGain();
    breezeLFOGain.gain.value = 0.04;
    breezeLFO.connect(breezeLFOGain);
    breezeLFO.start(now);

    var breezeOut = ctx.createGain();
    breezeOut.gain.value = 0.18;
    breezeLFOGain.connect(breezeOut.gain);
    breezeLP.connect(breezeOut);
    breeze.start(now);

    // ── Master ambiance gain — 5 s fade in ──────────────────────────────────
    var ambiGain = ctx.createGain();
    ambiGain.gain.setValueAtTime(0, now);
    ambiGain.gain.linearRampToValueAtTime(0.22, now + 5);

    padOut.connect(ambiGain);
    breezeOut.connect(ambiGain);
    ambiGain.connect(_masterGain);

    // ── Layer C : distant night birds ───────────────────────────────────────
    _scheduleNightBird();
  }

  // ---------------------------------------------------------------------------
  // 1b. Distant night bird call
  //     FM-synthesized chirp with a gentle downward sweep and soft envelope.
  //     Occasionally followed by a quieter echo chirp 300–500 ms later.
  // ---------------------------------------------------------------------------
  function _playNightBird() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;

    var birdOut = ctx.createGain();
    birdOut.connect(_masterGain);

    // Main chirp carrier
    var carrier = ctx.createOscillator();
    carrier.type = "sine";
    carrier.frequency.setValueAtTime(1420, now);
    carrier.frequency.exponentialRampToValueAtTime(1100, now + 0.35);

    // FM modulator — natural, slightly hollow timbre
    var mod = ctx.createOscillator();
    mod.type = "sine";
    mod.frequency.value = 280;
    var modDepth = ctx.createGain();
    modDepth.gain.value = 90;
    mod.connect(modDepth);
    modDepth.connect(carrier.frequency);

    var env = ctx.createGain();
    env.gain.setValueAtTime(0,    now);
    env.gain.linearRampToValueAtTime(0.18, now + 0.04);
    env.gain.setValueAtTime(0.18,          now + 0.18);
    env.gain.linearRampToValueAtTime(0,    now + 0.45);

    carrier.connect(env);
    env.connect(birdOut);

    // Fade the call in/out to suggest distance
    birdOut.gain.setValueAtTime(0,    now);
    birdOut.gain.linearRampToValueAtTime(0.55, now + 0.05);
    birdOut.gain.linearRampToValueAtTime(0,    now + 0.5);

    var hasEcho = Math.random() > 0.5;
    var stopAt  = hasEcho ? now + 1.0 : now + 0.55;

    carrier.start(now); carrier.stop(stopAt);
    mod.start(now);     mod.stop(stopAt);

    if (hasEcho) {
      var t2 = now + 0.3 + Math.random() * 0.2;

      var c2 = ctx.createOscillator();
      c2.type = "sine";
      c2.frequency.setValueAtTime(1300, t2);
      c2.frequency.exponentialRampToValueAtTime(1050, t2 + 0.28);

      var m2 = ctx.createOscillator();
      m2.type = "sine";
      m2.frequency.value = 260;
      var md2 = ctx.createGain();
      md2.gain.value = 70;
      m2.connect(md2);
      md2.connect(c2.frequency);

      var e2 = ctx.createGain();
      e2.gain.setValueAtTime(0,    t2);
      e2.gain.linearRampToValueAtTime(0.10, t2 + 0.03);
      e2.gain.linearRampToValueAtTime(0,    t2 + 0.35);

      c2.connect(e2);
      e2.connect(birdOut);
      c2.start(t2); c2.stop(stopAt);
      m2.start(t2); m2.stop(stopAt);
    }
  }

  function _scheduleNightBird() {
    var delay = 15000 + Math.random() * 25000; // 15–40 s between calls
    setTimeout(function () {
      if (_ambiStarted) {
        _playNightBird();
        _scheduleNightBird();
      }
    }, delay);
  }

  // ---------------------------------------------------------------------------
  // 4. Coin tinkle — played when a shop purchase succeeds
  //
  //    Two short metallic pings in quick succession (like two coins clinking).
  //    Each ping is a triangle oscillator with a fast decay and a slight
  //    frequency drop — the characteristic ring of a struck coin.
  // ---------------------------------------------------------------------------
  function _playCoin() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;

    function _ping(startTime, freq) {
      var osc = ctx.createOscillator();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(freq, startTime);
      osc.frequency.exponentialRampToValueAtTime(freq * 0.72, startTime + 0.18);

      // Very light high-pass to reinforce the metallic brightness
      var hp = ctx.createBiquadFilter();
      hp.type = "highpass";
      hp.frequency.value = 800;

      var env = ctx.createGain();
      env.gain.setValueAtTime(0,     startTime);
      env.gain.linearRampToValueAtTime(0.4,  startTime + 0.008); // sharp attack
      env.gain.exponentialRampToValueAtTime(0.001, startTime + 0.28); // fast decay

      osc.connect(hp);
      hp.connect(env);
      env.connect(_masterGain);
      osc.start(startTime);
      osc.stop(startTime + 0.3);
    }

    _ping(now,        2200); // first coin
    _ping(now + 0.09, 2600); // second coin, slightly higher and offset
  }

  // ---------------------------------------------------------------------------
  // 5. Lantern / beacon — played when a new spot (lieu) is added
  //
  //    A soft two-note rising figure (minor third) — mysterious and brief.
  //    Each note is a sine with a gentle attack and release, filtered to stay
  //    warm and low-key.
  // ---------------------------------------------------------------------------
  function _playLantern() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;

    function _note(startTime, freq, duration) {
      var osc = ctx.createOscillator();
      osc.type = "sine";
      osc.frequency.value = freq;

      // Slight FM shimmer — lantern flicker
      var mod = ctx.createOscillator();
      mod.type = "sine";
      mod.frequency.value = freq * 2.01; // near 2nd harmonic for a soft bell tone
      var modDepth = ctx.createGain();
      modDepth.gain.value = 18;
      mod.connect(modDepth);
      modDepth.connect(osc.frequency);

      var lp = ctx.createBiquadFilter();
      lp.type = "lowpass";
      lp.frequency.value = 2200;
      lp.Q.value = 0.5;

      var env = ctx.createGain();
      env.gain.setValueAtTime(0,       startTime);
      env.gain.linearRampToValueAtTime(0.22,  startTime + 0.06);  // soft attack
      env.gain.setValueAtTime(0.22,           startTime + duration * 0.55);
      env.gain.linearRampToValueAtTime(0,     startTime + duration); // release

      osc.connect(lp);
      lp.connect(env);
      env.connect(_masterGain);
      mod.connect(modDepth); // already connected above, just start it

      osc.start(startTime);  osc.stop(startTime + duration + 0.02);
      mod.start(startTime);  mod.stop(startTime + duration + 0.02);
    }

    _note(now,        540, 0.38); // root note
    _note(now + 0.22, 642, 0.42); // minor third up — eerie, hopeful
  }
  // ---------------------------------------------------------------------------
  function _playGhost() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;

    var osc = ctx.createOscillator();
    osc.type = "sine";
    osc.frequency.setValueAtTime(320, now);
    osc.frequency.exponentialRampToValueAtTime(180, now + 1.4);

    var vib = ctx.createOscillator();
    vib.type = "sine";
    vib.frequency.value = 5.5;
    var vibGain = ctx.createGain();
    vibGain.gain.value = 10;
    vib.connect(vibGain);
    vibGain.connect(osc.frequency);

    var osc2 = ctx.createOscillator();
    osc2.type = "sine";
    osc2.frequency.setValueAtTime(640, now);
    osc2.frequency.exponentialRampToValueAtTime(360, now + 1.4);

    var env = ctx.createGain();
    env.gain.setValueAtTime(0,    now);
    env.gain.linearRampToValueAtTime(0.28, now + 0.15);
    env.gain.setValueAtTime(0.28,          now + 0.8);
    env.gain.linearRampToValueAtTime(0,    now + 1.6);

    var env2 = ctx.createGain();
    env2.gain.setValueAtTime(0,    now);
    env2.gain.linearRampToValueAtTime(0.08, now + 0.2);
    env2.gain.linearRampToValueAtTime(0,    now + 1.6);

    osc.connect(env);   env.connect(_masterGain);
    osc2.connect(env2); env2.connect(_masterGain);

    vib.start(now);  vib.stop(now + 1.7);
    osc.start(now);  osc.stop(now + 1.7);
    osc2.start(now); osc2.stop(now + 1.7);
  }

  // ---------------------------------------------------------------------------
  // 3. Sword impact — played when a task is marked done
  // ---------------------------------------------------------------------------
  function _playSword() {
    var ctx = _ensureCtx();
    var now = ctx.currentTime;

    // Impact transient: filtered noise burst
    var bufLen = ctx.sampleRate * 0.08;
    var noiseBuf = ctx.createBuffer(1, bufLen, ctx.sampleRate);
    var nd = noiseBuf.getChannelData(0);
    for (var i = 0; i < bufLen; i++) nd[i] = Math.random() * 2 - 1;

    var noise = ctx.createBufferSource();
    noise.buffer = noiseBuf;

    var bp = ctx.createBiquadFilter();
    bp.type = "bandpass";
    bp.frequency.value = 2000;
    bp.Q.value = 0.8;

    var noiseEnv = ctx.createGain();
    noiseEnv.gain.setValueAtTime(0.9, now);
    noiseEnv.gain.exponentialRampToValueAtTime(0.001, now + 0.08);

    noise.connect(bp);
    bp.connect(noiseEnv);
    noiseEnv.connect(_masterGain);
    noise.start(now);

    // Metallic ring
    var ring = ctx.createOscillator();
    ring.type = "triangle";
    ring.frequency.setValueAtTime(1800, now);
    ring.frequency.exponentialRampToValueAtTime(900, now + 0.25);

    var ringEnv = ctx.createGain();
    ringEnv.gain.setValueAtTime(0.35, now);
    ringEnv.gain.exponentialRampToValueAtTime(0.001, now + 0.35);

    ring.connect(ringEnv);
    ringEnv.connect(_masterGain);
    ring.start(now);
    ring.stop(now + 0.36);

    // Tail whoosh
    var tailBuf = ctx.createBuffer(1, ctx.sampleRate * 0.3, ctx.sampleRate);
    var td = tailBuf.getChannelData(0);
    for (var j = 0; j < td.length; j++) td[j] = Math.random() * 2 - 1;

    var tail = ctx.createBufferSource();
    tail.buffer = tailBuf;

    var lp = ctx.createBiquadFilter();
    lp.type = "lowpass";
    lp.frequency.setValueAtTime(800, now + 0.05);
    lp.frequency.exponentialRampToValueAtTime(80, now + 0.3);

    var tailEnv = ctx.createGain();
    tailEnv.gain.setValueAtTime(0.15, now + 0.05);
    tailEnv.gain.exponentialRampToValueAtTime(0.001, now + 0.3);

    tail.connect(lp);
    lp.connect(tailEnv);
    tailEnv.connect(_masterGain);
    tail.start(now + 0.05);
  }

  // ---------------------------------------------------------------------------
  // Mute toggle
  // ---------------------------------------------------------------------------
  function _toggleMute() {
    _muted = !_muted;
    if (_masterGain) {
      _masterGain.gain.cancelScheduledValues(_ctx.currentTime);
      _masterGain.gain.setTargetAtTime(_muted ? 0 : 1, _ctx.currentTime, 0.08);
    }
    return _muted;
  }

  // Short beep on unmute so the user can confirm audio is live
  function _playUnmuteBeep() {
    var ctx = _ctx;
    var now = ctx.currentTime;
    var osc = ctx.createOscillator();
    osc.type = "sine";
    osc.frequency.value = 880;
    var env = ctx.createGain();
    env.gain.setValueAtTime(0,    now);
    env.gain.linearRampToValueAtTime(0.18, now + 0.01);
    env.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
    osc.connect(env);
    env.connect(_masterGain);
    osc.start(now);
    osc.stop(now + 0.36);
  }

  // ---------------------------------------------------------------------------
  // Public API
  // ---------------------------------------------------------------------------
  window.SoundEngine = {

    init: function () {
      _resumeCtx().then(function () {
        console.log("[SoundEngine] AudioContext state:", _ctx.state);
        if (!_ambiStarted) {
          _ambiStarted = true;
          _startAmbiance();
          console.log("[SoundEngine] Ambiance started.");
        }
      });
    },

    ghost: function () {
      this.init();
      if (!_muted) _playGhost();
    },

    sword: function () {
      this.init();
      _playSword();
    },

    coin: function () {
      this.init();
      _playCoin();
    },

    lantern: function () {
      this.init();
      _playLantern();
    },

    toggleMute: function (btn) {
      _resumeCtx().then(function () {
        var isMuted = _toggleMute();
        if (btn) {
          btn.textContent = isMuted ? "🔊 Unmute" : "🔇 Mute";
          btn.setAttribute("aria-label",  isMuted ? "Réactiver le son" : "Couper le son");
          btn.setAttribute("aria-pressed", String(isMuted));
        }
        if (isMuted) {
          console.log("[SoundEngine] Muted. Context:", _ctx.state);
        } else {
          console.log("[SoundEngine] Unmuted. Context:", _ctx.state);
          _playUnmuteBeep();
          if (!_ambiStarted) {
            _ambiStarted = true;
            _startAmbiance();
            console.log("[SoundEngine] Ambiance started on unmute.");
          }
        }
      });
    },
  };

})();

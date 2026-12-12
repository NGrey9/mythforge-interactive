// Project: 54 — 5-Layer Chest-Mic Spatial Web Audio Engine ($0.00, Zero External Audio Deps)
// Includes: WaveShaper tanh Chest-Mic Soft-Clipper, Procedural ConvolverNode IR Reverb
// ('trench' 0.28s | 'cqb_brick' 0.65s | 'bunker' 1.15s), 5-Layer Historical Gunshots,
// Surface-Aware Tactile Foley, 960kg Seismic Blast + P0 Tinnitus Safe Filter (180 Hz Muffled vs 4.2 kHz).

export class Project54AudioEngine {
  constructor() {
    this.ctx = null;
    this.master = null;
    this.compressor = null;
    this.lowpass = null;
    this.gunBus = null;
    this.chestMicClipper = null;
    this.dcBlocker = null;
    this.foleyBus = null;
    this.foleyReverbSend = null;
    this.ambienceBus = null;
    this.reverbInput = null;
    this.reverbMasterGain = null;
    this.reverbSends = { trench: null, cqb_brick: null, bunker: null };
    this.convolvers = { trench: null, cqb_brick: null, bunker: null };

    this.whiteNoise = null;
    this.pinkNoise = null;
    this.rainGain = null;
    this.rainBodyGain = null;
    this.artilleryTimer = null;

    this.acousticProfile = 'trench'; // 'trench' | 'cqb_brick' | 'bunker'
    this.tinnitusSafeFilter = false;
    this.started = false;
  }

  // Smooth hyperbolic tangent soft-clipping transfer curve recreating chest-mounted mic saturation
  _createTanhCurve(drive = 2.8, samples = 4096) {
    const curve = new Float32Array(samples);
    const norm = Math.tanh(drive);
    for (let i = 0; i < samples; i++) {
      const x = (i * 2) / (samples - 1) - 1;
      curve[i] = Math.tanh(drive * x) / norm;
    }
    return curve;
  }

  // Generate stereo white & Paul Kellet pink noise buffers once on startup
  _generateNoiseBuffers() {
    const sr = this.ctx.sampleRate;
    const len = Math.floor(sr * 2.5);

    this.whiteNoise = this.ctx.createBuffer(2, len, sr);
    this.pinkNoise = this.ctx.createBuffer(2, len, sr);

    for (let ch = 0; ch < 2; ch++) {
      const wData = this.whiteNoise.getChannelData(ch);
      const pData = this.pinkNoise.getChannelData(ch);
      let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
      for (let i = 0; i < len; i++) {
        const w = Math.random() * 2 - 1;
        wData[i] = w;
        b0 = 0.99886 * b0 + w * 0.0555179;
        b1 = 0.99332 * b1 + w * 0.0750759;
        b2 = 0.96900 * b2 + w * 0.1538520;
        b3 = 0.86650 * b3 + w * 0.3104856;
        b4 = 0.55000 * b4 + w * 0.5329522;
        b5 = -0.7616 * b5 - w * 0.0168980;
        pData[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11;
        b6 = w * 0.115926;
      }
    }
  }

  // Procedural Stereo Impulse Response generator tailored for each historical space
  _buildImpulseResponse(profile) {
    const sr = this.ctx.sampleRate;
    let duration = 0.28;
    let decayPow = 2.8;
    let lpAlpha = 0.22; // Lower = darker mud absorption
    let earlyTaps = [];
    let modalFreqs = [];

    if (profile === 'trench') {
      // Damped 0.28s muddy Hill A1 earth trench (wet red clay absorbs highs)
      duration = 0.28;
      decayPow = 3.2;
      lpAlpha = 0.20;
      earlyTaps = [
        { ms: 9, amp: 0.24, pan: -0.4 },
        { ms: 18, amp: 0.18, pan: 0.45 },
        { ms: 31, amp: 0.12, pan: -0.25 },
      ];
    } else if (profile === 'cqb_brick') {
      // Crisp 0.65s Hanoi 1946 colonial plaster/brick room & narrow alley slapback
      duration = 0.65;
      decayPow = 2.35;
      lpAlpha = 0.68;
      earlyTaps = [
        { ms: 12, amp: 0.52, pan: -0.65 },
        { ms: 24, amp: 0.46, pan: 0.68 },
        { ms: 39, amp: 0.36, pan: -0.52 },
        { ms: 58, amp: 0.28, pan: 0.44 },
        { ms: 84, amp: 0.20, pan: -0.30 },
      ];
    } else {
      // Resonant 1.15s Hầm Ngầm underground brick/concrete command bunker
      duration = 1.15;
      decayPow = 1.95;
      lpAlpha = 0.54;
      earlyTaps = [
        { ms: 7, amp: 0.62, pan: -0.70 },
        { ms: 14, amp: 0.56, pan: 0.72 },
        { ms: 23, amp: 0.44, pan: -0.55 },
        { ms: 35, amp: 0.38, pan: 0.58 },
        { ms: 52, amp: 0.30, pan: -0.38 },
      ];
      modalFreqs = [295, 580];
    }

    const len = Math.max(1, Math.floor(sr * duration));
    const buffer = this.ctx.createBuffer(2, len, sr);

    for (let ch = 0; ch < 2; ch++) {
      const data = buffer.getChannelData(ch);
      let prev = 0;
      for (let i = 0; i < len; i++) {
        const tNorm = i / len;
        const env = Math.pow(1.0 - tNorm, decayPow);
        let sample = (Math.random() * 2 - 1) * env;

        // Progressive high-frequency air/wall absorption over decay tail
        const dynAlpha = Math.max(0.05, lpAlpha * (1.0 - tNorm * 0.78));
        prev = prev + dynAlpha * (sample - prev);
        sample = prev;

        // Subtle standing-wave masonry resonance inside Hầm Ngầm
        if (modalFreqs.length > 0) {
          const sec = i / sr;
          const resEnv = Math.exp(-sec * 5.2) * 0.14;
          sample += Math.sin(2 * Math.PI * modalFreqs[0] * sec + ch * 0.7) * resEnv;
          sample += Math.sin(2 * Math.PI * modalFreqs[1] * sec + ch * 1.4) * (resEnv * 0.55);
        }
        data[i] = sample * 0.62;
      }

      // Inject crisp stereo early reflections (slapback)
      for (const tap of earlyTaps) {
        const idx = Math.floor((tap.ms / 1000) * sr);
        if (idx < len - 12) {
          const chScale = ch === 0 ? (1.0 - Math.max(0, tap.pan) * 0.5) : (1.0 - Math.max(0, -tap.pan) * 0.5);
          const sign = (ch === 0 ? 1 : -1) * (tap.ms % 2 === 0 ? 1 : -1);
          data[idx] += sign * tap.amp * chScale;
          data[idx + 2] += sign * tap.amp * chScale * 0.45;
          data[idx + 5] -= sign * tap.amp * chScale * 0.22;
        }
      }
    }
    return buffer;
  }

  ensureStarted() {
    if (this.started && this.ctx) {
      if (this.ctx.state === 'suspended') {
        this.ctx.resume().catch(() => {});
      }
      return;
    }

    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;

    try {
      this.ctx = new AudioCtx();
    } catch {
      return;
    }

    // Master chain: masterLowpass (for Tinnitus) -> DynamicsCompressor -> masterGain -> destination
    this.lowpass = this.ctx.createBiquadFilter();
    this.lowpass.type = 'lowpass';
    this.lowpass.frequency.value = 18000;
    this.lowpass.Q.value = 0.72;

    this.compressor = this.ctx.createDynamicsCompressor();
    this.compressor.threshold.value = -8;
    this.compressor.knee.value = 14;
    this.compressor.ratio.value = 8;
    this.compressor.attack.value = 0.002;
    this.compressor.release.value = 0.14;

    this.master = this.ctx.createGain();
    this.master.gain.value = 0.80;

    this.lowpass.connect(this.compressor);
    this.compressor.connect(this.master);
    this.master.connect(this.ctx.destination);

    // Master Gunfire Bus with Chest-Mic Dynamic Soft-Clipper (smooth tanh curve + 28 Hz DC blocker)
    this.gunBus = this.ctx.createGain();
    this.gunBus.gain.value = 1.0;

    this.chestMicClipper = this.ctx.createWaveShaper();
    this.chestMicClipper.curve = this._createTanhCurve(2.8, 4096);
    this.chestMicClipper.oversample = '2x';

    this.dcBlocker = this.ctx.createBiquadFilter();
    this.dcBlocker.type = 'highpass';
    this.dcBlocker.frequency.value = 28;

    this.gunBus.connect(this.chestMicClipper);
    this.chestMicClipper.connect(this.dcBlocker);
    this.dcBlocker.connect(this.lowpass);

    // Procedural ConvolverNode Reverb Bank (3 parallel cached IRs for click-free profile switching)
    this.reverbInput = this.ctx.createGain();
    this.reverbInput.gain.value = 1.0;

    this.reverbMasterGain = this.ctx.createGain();
    this.reverbMasterGain.gain.value = 0.68;
    this.reverbMasterGain.connect(this.lowpass);

    for (const profile of ['trench', 'cqb_brick', 'bunker']) {
      const sendGain = this.ctx.createGain();
      sendGain.gain.value = profile === this.acousticProfile ? 1.0 : 0.0;
      const conv = this.ctx.createConvolver();
      conv.normalize = true;
      conv.buffer = this._buildImpulseResponse(profile);
      this.reverbInput.connect(sendGain);
      sendGain.connect(conv);
      conv.connect(this.reverbMasterGain);
      this.reverbSends[profile] = sendGain;
      this.convolvers[profile] = conv;
    }

    // Foley & Spatial Effects Bus
    this.foleyBus = this.ctx.createGain();
    this.foleyBus.gain.value = 1.0;
    this.foleyBus.connect(this.lowpass);

    this.foleyReverbSend = this.ctx.createGain();
    this.foleyReverbSend.gain.value = 0.24;
    this.foleyBus.connect(this.foleyReverbSend);
    this.foleyReverbSend.connect(this.reverbInput);

    // Ambience Bus (ducked briefly by Chest-Mic AGC on loud nearby shots)
    this.ambienceBus = this.ctx.createGain();
    this.ambienceBus.gain.value = 1.0;
    this.ambienceBus.connect(this.lowpass);

    this._generateNoiseBuffers();
    this._startAmbienceBed();
    this.setAcousticProfile(this.acousticProfile);
    this.started = true;
  }

  setAcousticProfile(profile) {
    const valid = profile === 'cqb_brick' || profile === 'bunker' ? profile : 'trench';
    this.acousticProfile = valid;
    if (!this.ctx || !this.reverbSends.trench) return;

    const now = this.ctx.currentTime;
    for (const key of ['trench', 'cqb_brick', 'bunker']) {
      const target = key === valid ? 1.0 : 0.0;
      this.reverbSends[key].gain.setTargetAtTime(target, now, 0.06);
    }

    // Subtle rain & foley-reverb adaptation across muddy trench vs brick street vs deep bunker
    if (this.rainGain && this.rainBodyGain) {
      const rainTarget = valid === 'bunker' ? 0.016 : valid === 'cqb_brick' ? 0.042 : 0.058;
      const bodyTarget = valid === 'bunker' ? 0.020 : valid === 'cqb_brick' ? 0.032 : 0.044;
      this.rainGain.gain.setTargetAtTime(rainTarget, now, 0.18);
      this.rainBodyGain.gain.setTargetAtTime(bodyTarget, now, 0.18);
    }
    if (this.foleyReverbSend) {
      const foleyWet = valid === 'bunker' ? 0.56 : valid === 'cqb_brick' ? 0.36 : 0.18;
      this.foleyReverbSend.gain.setTargetAtTime(foleyWet, now, 0.12);
    }
  }

  _startAmbienceBed() {
    if (!this.ctx || !this.whiteNoise || !this.pinkNoise) return;

    // 1. Continuous gentle monsoon rain shimmer (stereo)
    const rainSrc = this.ctx.createBufferSource();
    rainSrc.buffer = this.whiteNoise;
    rainSrc.loop = true;

    const rainBp = this.ctx.createBiquadFilter();
    rainBp.type = 'bandpass';
    rainBp.frequency.value = 1480;
    rainBp.Q.value = 0.55;

    this.rainGain = this.ctx.createGain();
    this.rainGain.gain.value = 0.055;

    rainSrc.connect(rainBp);
    rainBp.connect(this.rainGain);
    this.rainGain.connect(this.ambienceBus);
    rainSrc.start();

    // 2. Soft low-mid rain patter on wet mud / clay tiles
    const patterSrc = this.ctx.createBufferSource();
    patterSrc.buffer = this.pinkNoise;
    patterSrc.loop = true;

    const patterBp = this.ctx.createBiquadFilter();
    patterBp.type = 'bandpass';
    patterBp.frequency.value = 460;
    patterBp.Q.value = 0.8;

    this.rainBodyGain = this.ctx.createGain();
    this.rainBodyGain.gain.value = 0.042;

    patterSrc.connect(patterBp);
    patterBp.connect(this.rainBodyGain);
    this.rainBodyGain.connect(this.ambienceBus);
    patterSrc.start();

    // 3. Distant low rolling valley/horizon rumble bed (LFO modulated)
    const rumbleSrc = this.ctx.createBufferSource();
    rumbleSrc.buffer = this.pinkNoise;
    rumbleSrc.loop = true;

    const rumbleLp = this.ctx.createBiquadFilter();
    rumbleLp.type = 'lowpass';
    rumbleLp.frequency.value = 115;

    const rumbleGain = this.ctx.createGain();
    rumbleGain.gain.value = 0.065;

    const lfo = this.ctx.createOscillator();
    lfo.type = 'sine';
    lfo.frequency.value = 0.16;
    const lfoGain = this.ctx.createGain();
    lfoGain.gain.value = 0.025;
    lfo.connect(lfoGain);
    lfoGain.connect(rumbleGain.gain);

    rumbleSrc.connect(rumbleLp);
    rumbleLp.connect(rumbleGain);
    rumbleGain.connect(this.ambienceBus);
    rumbleSrc.start();
    lfo.start();

    // 4. Periodic distant 105mm artillery thumps rolling across the horizon
    const scheduleDistantArtillery = () => {
      const delayMs = 4800 + Math.random() * 5800;
      this.artilleryTimer = window.setTimeout(() => {
        if (this.ctx && this.ctx.state === 'running') {
          this._playDistantArtilleryThump();
        }
        scheduleDistantArtillery();
      }, delayMs);
    };
    scheduleDistantArtillery();
  }

  _playDistantArtilleryThump() {
    if (!this.ctx || !this.pinkNoise) return;
    const now = this.ctx.currentTime;
    const dur = 1.1 + Math.random() * 0.9;

    const src = this.ctx.createBufferSource();
    src.buffer = this.pinkNoise;
    src.loop = true;

    const lp = this.ctx.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.setValueAtTime(160 + Math.random() * 70, now);
    lp.frequency.exponentialRampToValueAtTime(52, now + dur);

    const g = this.ctx.createGain();
    const peak = (this.acousticProfile === 'bunker' ? 0.08 : 0.14) * (0.7 + Math.random() * 0.5);
    g.gain.setValueAtTime(0.0008, now);
    g.gain.linearRampToValueAtTime(peak, now + 0.09);
    g.gain.exponentialRampToValueAtTime(0.0008, now + dur);

    src.connect(lp);
    lp.connect(g);
    g.connect(this.ambienceBus);
    src.start(now, Math.random() * 1.0, dur + 0.05);
  }

  // Brief Chest-Mic AGC ambience compression dip right after loud nearby weapons fire
  _duckAmbienceForChestMic(floorGain = 0.42, recoverSec = 0.28) {
    if (!this.ctx || !this.ambienceBus) return;
    const now = this.ctx.currentTime;
    this.ambienceBus.gain.cancelScheduledValues(now);
    this.ambienceBus.gain.setValueAtTime(Math.max(0.05, this.ambienceBus.gain.value), now);
    this.ambienceBus.gain.linearRampToValueAtTime(floorGain, now + 0.008);
    this.ambienceBus.gain.exponentialRampToValueAtTime(1.0, now + recoverSec);
  }

  // Helper: quick filtered noise burst with random start offset for organic non-repetitive transients
  _playNoiseBurst({
    atTime,
    duration,
    buffer = this.whiteNoise,
    filterType = 'bandpass',
    freqStart = 1800,
    freqEnd = null,
    q = 1.2,
    gainPeak = 0.4,
    attack = 0.003,
    target = null,
    reverbSend = 0,
  }) {
    if (!this.ctx || !buffer) return;
    const dest = target || this.foleyBus;
    const src = this.ctx.createBufferSource();
    src.buffer = buffer;
    src.loop = true;

    const flt = this.ctx.createBiquadFilter();
    flt.type = filterType;
    flt.frequency.setValueAtTime(Math.max(25, freqStart), atTime);
    if (freqEnd !== null) {
      flt.frequency.exponentialRampToValueAtTime(Math.max(25, freqEnd), atTime + duration);
    }
    flt.Q.value = q;

    const atk = Math.min(attack, duration * 0.45);
    const g = this.ctx.createGain();
    g.gain.setValueAtTime(0.0005, atTime);
    g.gain.linearRampToValueAtTime(Math.max(0.001, gainPeak), atTime + atk);
    g.gain.exponentialRampToValueAtTime(0.0005, atTime + duration);

    src.connect(flt);
    flt.connect(g);
    g.connect(dest);

    if (reverbSend > 0 && this.reverbInput) {
      const rv = this.ctx.createGain();
      rv.gain.value = reverbSend;
      g.connect(rv);
      rv.connect(this.reverbInput);
    }

    const offset = Math.random() * Math.max(0.1, buffer.duration - 0.2);
    src.start(atTime, offset, duration + 0.04);
  }

  // Helper: short metallic clack / resonant transient
  _playMetalPing(atTime, freq = 2400, amp = 0.16, dur = 0.055, q = 7.0, target = null) {
    this._playNoiseBurst({
      atTime,
      duration: dur,
      buffer: this.whiteNoise,
      filterType: 'bandpass',
      freqStart: freq,
      q,
      gainPeak: amp,
      attack: 0.002,
      target: target || this.foleyBus,
    });
  }

  // ============================================================================
  // 5-LAYER HISTORICAL GUNSHOTS (Chest-Mic Soft-Clipper + Convolver IR Reverb)
  // ============================================================================
  playGunshot(weaponId, isIndoor = false) {
    this.ensureStarted();
    if (!this.ctx) return;

    if (weaponId === 'WPN_BomBaCang') {
      this._playBomBaCangDetonation(isIndoor);
      return;
    }

    const now = this.ctx.currentTime;
    const indoor = Boolean(isIndoor) || this.acousticProfile === 'bunker';
    const jitter = 0.94 + Math.random() * 0.12;

    // Distinct acoustic profiles for every 1946–1954 firearm
    const presets = {
      WPN_MosinM44: {
        // Thunderous 7.62×54mmR carbine crack + heavy chest thump
        crackFreq: 920, crackDur: 0.24, crackDrive: indoor ? 1.75 : 1.40,
        thumpStart: 158, thumpEnd: 36, thumpDur: 0.23, thumpAmp: 1.08, thumpType: 'triangle',
        mechFreq: 2550, mechAmp: 0.28, woodFreq: 380,
        tailDur: indoor ? 0.78 : 1.85, tailLp: indoor ? 2900 : 940, tailAmp: indoor ? 0.56 : 0.34,
        revSend: indoor ? 0.92 : 0.42, duckFloor: indoor ? 0.32 : 0.55,
      },
      WPN_MAT49: {
        // Punchy 9×19mm French SMG metallic open-bolt clack
        crackFreq: 1580, crackDur: 0.105, crackDrive: indoor ? 1.25 : 0.92,
        thumpStart: 185, thumpEnd: 58, thumpDur: 0.09, thumpAmp: 0.58, thumpType: 'triangle',
        mechFreq: 2450, mechAmp: 0.34, openBoltDelay: 0.030,
        tailDur: indoor ? 0.52 : 0.78, tailLp: indoor ? 2500 : 1020, tailAmp: indoor ? 0.40 : 0.22,
        revSend: indoor ? 0.72 : 0.32, duckFloor: indoor ? 0.50 : 0.72,
      },
      WPN_PPSh41: {
        // Rapid 900 RPM 7.62×25mm Tokarev high-velocity rip + faint drum resonance
        crackFreq: 1920, crackDur: 0.082, crackDrive: indoor ? 1.32 : 1.02,
        thumpStart: 170, thumpEnd: 52, thumpDur: 0.075, thumpAmp: 0.54, thumpType: 'triangle',
        mechFreq: 3250, mechAmp: 0.30, drumRingFreq: 1120,
        tailDur: indoor ? 0.55 : 0.92, tailLp: indoor ? 2800 : 1180, tailAmp: indoor ? 0.42 : 0.24,
        revSend: indoor ? 0.75 : 0.35, duckFloor: indoor ? 0.48 : 0.68,
      },
      WPN_StenMkII: {
        // Hollow tubular receiver bolt slam (1946 Hanoi guerrilla icon)
        crackFreq: 1320, crackDur: 0.115, crackDrive: indoor ? 1.22 : 0.90,
        thumpStart: 162, thumpEnd: 56, thumpDur: 0.095, thumpAmp: 0.55, thumpType: 'triangle',
        mechFreq: 1980, mechAmp: 0.36, tubeFreq: 760,
        tailDur: indoor ? 0.56 : 0.84, tailLp: indoor ? 2400 : 980, tailAmp: indoor ? 0.42 : 0.23,
        revSend: indoor ? 0.74 : 0.34, duckFloor: indoor ? 0.48 : 0.70,
      },
      WPN_MAS36: {
        // Sharp high-velocity 7.5×54mm French defender rifle crack
        crackFreq: 1380, crackDur: 0.19, crackDrive: indoor ? 1.48 : 1.18,
        thumpStart: 148, thumpEnd: 40, thumpDur: 0.18, thumpAmp: 0.82, thumpType: 'triangle',
        mechFreq: 2950, mechAmp: 0.22,
        tailDur: indoor ? 0.72 : 1.65, tailLp: indoor ? 2700 : 1080, tailAmp: indoor ? 0.48 : 0.28,
        revSend: indoor ? 0.84 : 0.38, duckFloor: indoor ? 0.42 : 0.65,
      },
    };

    const p = presets[weaponId] || presets.WPN_MAT49;

    // LAYER 1: Mechanical Core (firing pin / stamped open-bolt / hollow Sten tube / PPSh drum)
    this._playMetalPing(now, p.mechFreq * jitter, p.mechAmp, 0.032, 5.5, this.gunBus);
    if (p.woodFreq) {
      this._playNoiseBurst({
        atTime: now, duration: 0.045, buffer: this.pinkNoise,
        filterType: 'bandpass', freqStart: p.woodFreq * jitter, q: 4.0,
        gainPeak: 0.35, target: this.gunBus,
      });
    }
    if (p.openBoltDelay) {
      // MAT-49 signature secondary open-bolt metallic clack
      this._playMetalPing(now + p.openBoltDelay, 2150 * jitter, 0.24, 0.036, 6.5, this.foleyBus);
    }
    if (p.drumRingFreq) {
      // PPSh-41 71-round steel drum housing harmonic resonance
      const drumOsc = this.ctx.createOscillator();
      drumOsc.type = 'sine';
      drumOsc.frequency.setValueAtTime(p.drumRingFreq * jitter, now);
      const dg = this.ctx.createGain();
      dg.gain.setValueAtTime(0.065, now);
      dg.gain.exponentialRampToValueAtTime(0.0005, now + 0.048);
      drumOsc.connect(dg);
      dg.connect(this.foleyBus);
      drumOsc.start(now);
      drumOsc.stop(now + 0.055);
    }
    if (p.tubeFreq) {
      // Sten Mk II signature hollow tubular bolt-slam & return-spring ping
      const tubeOsc = this.ctx.createOscillator();
      tubeOsc.type = 'triangle';
      tubeOsc.frequency.setValueAtTime(p.tubeFreq * jitter, now);
      tubeOsc.frequency.exponentialRampToValueAtTime(p.tubeFreq * 0.72, now + 0.075);
      const tg = this.ctx.createGain();
      tg.gain.setValueAtTime(0.24, now);
      tg.gain.exponentialRampToValueAtTime(0.0005, now + 0.08);
      tubeOsc.connect(tg);
      tg.connect(this.gunBus);
      tubeOsc.start(now);
      tubeOsc.stop(now + 0.09);

      this._playMetalPing(now + 0.022, 1860 * jitter, 0.22, 0.05, 11.0, this.foleyBus);
    }

    // LAYER 2: Muzzle Transient Crack (routed hot into Chest-Mic WaveShaper Soft-Clipper!)
    this._playNoiseBurst({
      atTime: now,
      duration: p.crackDur,
      buffer: this.whiteNoise,
      filterType: 'highpass',
      freqStart: p.crackFreq * jitter,
      q: 0.9,
      gainPeak: p.crackDrive,
      attack: 0.0015,
      target: this.gunBus,
      reverbSend: p.revSend,
    });
    // Mid-pressure bite (1.2-3.2 kHz body punch into chest mic)
    this._playNoiseBurst({
      atTime: now,
      duration: p.crackDur * 0.72,
      buffer: this.pinkNoise,
      filterType: 'bandpass',
      freqStart: 1650 * jitter,
      freqEnd: 520,
      q: 0.85,
      gainPeak: p.crackDrive * 0.72,
      attack: 0.002,
      target: this.gunBus,
    });

    // LAYER 3: Indoor / Alley Slapback Early Reflection Tap
    if (indoor || this.acousticProfile === 'cqb_brick') {
      const slapDelay = this.acousticProfile === 'bunker' ? 0.018 : 0.032;
      this._playNoiseBurst({
        atTime: now + slapDelay,
        duration: 0.14,
        buffer: this.whiteNoise,
        filterType: 'bandpass',
        freqStart: 1550 * jitter,
        freqEnd: 620,
        q: 1.4,
        gainPeak: indoor ? 0.44 : 0.28,
        attack: 0.004,
        target: this.gunBus,
        reverbSend: 0.65,
      });
    }

    // LAYER 4: Exterior Valley / Colonial Street Rolling Tail
    this._playNoiseBurst({
      atTime: now + 0.018,
      duration: p.tailDur,
      buffer: this.pinkNoise,
      filterType: 'lowpass',
      freqStart: p.tailLp,
      freqEnd: 190,
      q: 0.7,
      gainPeak: p.tailAmp,
      attack: 0.025,
      target: this.lowpass,
      reverbSend: indoor ? 0.45 : 0.25,
    });

    // LAYER 5: Chest-Mounted Mic Sub-Bass Body Thump (36-185 Hz)
    const sub = this.ctx.createOscillator();
    sub.type = p.thumpType;
    sub.frequency.setValueAtTime(p.thumpStart * jitter, now);
    sub.frequency.exponentialRampToValueAtTime(p.thumpEnd, now + p.thumpDur);

    const subGain = this.ctx.createGain();
    subGain.gain.setValueAtTime(p.thumpAmp, now);
    subGain.gain.exponentialRampToValueAtTime(0.0008, now + p.thumpDur + 0.02);

    sub.connect(subGain);
    subGain.connect(this.gunBus);
    sub.start(now);
    sub.stop(now + p.thumpDur + 0.04);

    // Chest-Mic AGC ambience dip
    this._duckAmbienceForChestMic(p.duckFloor, indoor ? 0.34 : 0.22);
  }

  // Specialized 5-Layer WPN_BomBaCang: Metallic Armor-Piercing Shaped-Charge Detonation
  _playBomBaCangDetonation(isIndoor = false) {
    const now = this.ctx.currentTime;

    // Layer 1: Violent steel-on-armor 3-prong impact & shaped-charge hull puncture clang
    const clangFreqs = [395, 742, 1290, 2180];
    for (let i = 0; i < clangFreqs.length; i++) {
      const osc = this.ctx.createOscillator();
      osc.type = i % 2 === 0 ? 'triangle' : 'sawtooth';
      osc.frequency.setValueAtTime(clangFreqs[i], now);
      osc.frequency.exponentialRampToValueAtTime(clangFreqs[i] * 0.86, now + 0.32);

      const bp = this.ctx.createBiquadFilter();
      bp.type = 'bandpass';
      bp.frequency.value = clangFreqs[i];
      bp.Q.value = 6.0;

      const g = this.ctx.createGain();
      g.gain.setValueAtTime(0.32 / (i * 0.55 + 1), now);
      g.gain.exponentialRampToValueAtTime(0.0006, now + 0.35);

      osc.connect(bp);
      bp.connect(g);
      g.connect(this.gunBus);
      osc.start(now);
      osc.stop(now + 0.38);
    }

    // Layer 2: Shaped-charge directional HE crack slamming the Chest-Mic Clipper
    this._playNoiseBurst({
      atTime: now + 0.012,
      duration: 0.45,
      buffer: this.whiteNoise,
      filterType: 'highpass',
      freqStart: 620,
      q: 0.8,
      gainPeak: 1.9,
      attack: 0.002,
      target: this.gunBus,
      reverbSend: 0.95,
    });

    // Layer 3 & 4: Rolling Hanoi colonial street blast tail + flying steel shrapnel whiz
    this._playNoiseBurst({
      atTime: now + 0.02,
      duration: 1.95,
      buffer: this.pinkNoise,
      filterType: 'lowpass',
      freqStart: isIndoor ? 2400 : 1750,
      freqEnd: 165,
      q: 0.8,
      gainPeak: 1.15,
      attack: 0.015,
      target: this.gunBus,
      reverbSend: 0.88,
    });
    // Shrapnel zing
    this._playNoiseBurst({
      atTime: now + 0.07,
      duration: 0.24,
      buffer: this.whiteNoise,
      filterType: 'bandpass',
      freqStart: 3600,
      freqEnd: 920,
      q: 5.5,
      gainPeak: 0.34,
      target: this.foleyBus,
    });

    // Layer 5: Massive 35 Hz armor-shattering shockwave
    const sub = this.ctx.createOscillator();
    sub.type = 'sine';
    sub.frequency.setValueAtTime(84, now + 0.01);
    sub.frequency.exponentialRampToValueAtTime(30, now + 1.15);
    const sg = this.ctx.createGain();
    sg.gain.setValueAtTime(1.05, now + 0.01);
    sg.gain.exponentialRampToValueAtTime(0.0008, now + 1.35);
    sub.connect(sg);
    sg.connect(this.compressor);
    sub.start(now + 0.01);
    sub.stop(now + 1.40);

    // Close-range ear concussion recovery (1.8s, strictly respecting tinnitusSafeFilter)
    this._applyTinnitusDip(1.8, false);
    this._duckAmbienceForChestMic(0.18, 1.4);
  }

  // ============================================================================
  // TACTILE WEAPON & FIELD FOLEY
  // ============================================================================
  playBoltCycle() {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    const j = 0.95 + Math.random() * 0.10;

    // 1. Lift bolt handle up (unlock lug knock)
    this._playMetalPing(now, 1950 * j, 0.20, 0.042, 6.0);
    // 2. Pull steel bolt rearward (slide friction + ejector stop)
    this._playNoiseBurst({
      atTime: now + 0.11, duration: 0.11, buffer: this.whiteNoise,
      filterType: 'bandpass', freqStart: 2700 * j, freqEnd: 1900, q: 4.2, gainPeak: 0.14,
    });
    this._playMetalPing(now + 0.21, 2650 * j, 0.19, 0.038, 7.5);
    // 3. Push bolt forward chambering 7.62×54mmR brass round
    this._playNoiseBurst({
      atTime: now + 0.34, duration: 0.10, buffer: this.whiteNoise,
      filterType: 'bandpass', freqStart: 2100 * j, freqEnd: 2850, q: 4.0, gainPeak: 0.15,
    });
    // 4. Slam bolt handle down into battery + stock wood thud
    this._playMetalPing(now + 0.45, 1620 * j, 0.24, 0.048, 5.2);
    this._playNoiseBurst({
      atTime: now + 0.455, duration: 0.055, buffer: this.pinkNoise,
      filterType: 'bandpass', freqStart: 360, q: 3.0, gainPeak: 0.22,
    });
  }

  playShellClink() {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    const isMud = this.acousticProfile === 'trench';
    const basePitch = (isMud ? 0.88 : 1.0) * (0.93 + Math.random() * 0.14);
    const bounces = isMud ? [0.0, 0.095] : [0.0, 0.085, 0.155];

    bounces.forEach((delay, idx) => {
      const t = now + delay;
      const ampScale = Math.pow(0.58, idx) * (isMud ? 0.55 : 1.0);
      const freqs = [4650 * basePitch, 6280 * basePitch];
      for (const f of freqs) {
        const osc = this.ctx.createOscillator();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(f + idx * 140, t);
        const g = this.ctx.createGain();
        g.gain.setValueAtTime(0.055 * ampScale, t);
        g.gain.exponentialRampToValueAtTime(0.0004, t + (isMud ? 0.032 : 0.068));
        osc.connect(g);
        g.connect(this.foleyBus);
        osc.start(t);
        osc.stop(t + 0.075);
      }
      if (isMud) {
        this._playNoiseBurst({
          atTime: t, duration: 0.035, buffer: this.pinkNoise,
          filterType: 'bandpass', freqStart: 780, q: 2.2, gainPeak: 0.08 * ampScale,
        });
      }
    });
  }

  playMagCheck() {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;

    // Subtle canvas sleeve brush
    this._playNoiseBurst({
      atTime: now, duration: 0.14, buffer: this.pinkNoise,
      filterType: 'bandpass', freqStart: 620, freqEnd: 420, q: 1.4, gainPeak: 0.12, attack: 0.025,
    });
    // Steel mag-catch / bolt peek click
    this._playMetalPing(now + 0.05, 2650, 0.18, 0.042, 7.0);
    // Gentle inspection slide & reseat click
    this._playMetalPing(now + 0.21, 1980, 0.14, 0.048, 6.0);
    this._playMetalPing(now + 0.34, 1520, 0.16, 0.050, 5.0);
  }

  playReload() {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;

    // 1. Release catch & withdraw empty mag / open bolt
    this._playMetalPing(now, 2420, 0.22, 0.045, 6.5);
    this._playNoiseBurst({
      atTime: now + 0.06, duration: 0.11, buffer: this.whiteNoise,
      filterType: 'bandpass', freqStart: 1850, freqEnd: 1200, q: 3.5, gainPeak: 0.14,
    });

    // 2. Canvas ammunition pouch rustle
    this._playNoiseBurst({
      atTime: now + 0.26, duration: 0.20, buffer: this.pinkNoise,
      filterType: 'bandpass', freqStart: 740, freqEnd: 520, q: 1.2, gainPeak: 0.16, attack: 0.03,
    });

    // 3. Insert fresh magazine / brass stripper clip
    this._playNoiseBurst({
      atTime: now + 0.56, duration: 0.13, buffer: this.whiteNoise,
      filterType: 'bandpass', freqStart: 1700, freqEnd: 2650, q: 4.5, gainPeak: 0.16,
    });
    this._playMetalPing(now + 0.70, 1480, 0.26, 0.055, 4.8);
    // Solid seating thump
    this._playNoiseBurst({
      atTime: now + 0.71, duration: 0.07, buffer: this.pinkNoise,
      filterType: 'lowpass', freqStart: 420, gainPeak: 0.26,
    });

    // 4. Charging handle / bolt slap into battery
    this._playMetalPing(now + 0.96, 2250, 0.20, 0.040, 6.5);
    this._playMetalPing(now + 1.07, 2750, 0.24, 0.052, 5.5);
  }

  playBandage() {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;

    // 1. Crisp tear of 1954 waxed field-dressing packet
    this._playNoiseBurst({
      atTime: now, duration: 0.16, buffer: this.whiteNoise,
      filterType: 'bandpass', freqStart: 2400, freqEnd: 1350, q: 1.8, gainPeak: 0.20, attack: 0.015,
    });

    // 2. Rhythmic gauze-wrap cloth swishes around arm/torso
    const wraps = [0.24, 0.64, 1.04];
    wraps.forEach((delay, idx) => {
      this._playNoiseBurst({
        atTime: now + delay,
        duration: 0.26,
        buffer: this.pinkNoise,
        filterType: 'bandpass',
        freqStart: 780 - idx * 60,
        freqEnd: 460,
        q: 1.5,
        gainPeak: 0.19,
        attack: 0.045,
      });
    });

    // 3. Subtle steadying breath exhale
    this._playNoiseBurst({
      atTime: now + 1.15, duration: 0.42, buffer: this.pinkNoise,
      filterType: 'bandpass', freqStart: 420, freqEnd: 290, q: 1.6, gainPeak: 0.08, attack: 0.08,
    });
  }

  playFootstep(surface = 'mud', isProne = false) {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    const surf = String(surface || 'mud').toLowerCase();
    const j = 0.90 + Math.random() * 0.20;

    // 360-deg Prone crawl: soft cloth rub + subtle mud/grit texture
    if (isProne) {
      this._playNoiseBurst({
        atTime: now,
        duration: 0.17,
        buffer: this.pinkNoise,
        filterType: 'bandpass',
        freqStart: 440 * j,
        freqEnd: 260,
        q: 1.2,
        gainPeak: 0.16,
        attack: 0.035,
      });
      if (surf.includes('mud') || surf.includes('clay') || surf.includes('sandbag')) {
        // Soft wet mud press during trench crawl
        this._playNoiseBurst({
          atTime: now + 0.04, duration: 0.11, buffer: this.whiteNoise,
          filterType: 'bandpass', freqStart: 460 * j, freqEnd: 980, q: 2.8, gainPeak: 0.09, attack: 0.02,
        });
      } else {
        // Subtle gritty plaster/cobble cloth scrape
        this._playNoiseBurst({
          atTime: now + 0.03, duration: 0.10, buffer: this.whiteNoise,
          filterType: 'bandpass', freqStart: 1600 * j, freqEnd: 900, q: 2.0, gainPeak: 0.065, attack: 0.02,
        });
      }
      return;
    }

    // Standing / crouching boot & rubber-sandal steps by surface
    if (surf.includes('cobble') || surf.includes('stone') || surf.includes('brick') || surf.includes('concrete') || surf.includes('tile')) {
      // Hanoi 1946 wet cobblestone / colonial plaster bootstep
      this._playNoiseBurst({
        atTime: now, duration: 0.048, buffer: this.whiteNoise,
        filterType: 'bandpass', freqStart: 1950 * j, freqEnd: 980, q: 2.4, gainPeak: 0.24, attack: 0.002,
        reverbSend: 0.35,
      });
      // Heel impact weight
      this._playNoiseBurst({
        atTime: now, duration: 0.065, buffer: this.pinkNoise,
        filterType: 'lowpass', freqStart: 260 * j, gainPeak: 0.24, attack: 0.003,
      });
      // Wet cobblestone puddle splash
      this._playNoiseBurst({
        atTime: now + 0.015, duration: 0.075, buffer: this.whiteNoise,
        filterType: 'highpass', freqStart: 2900 * j, gainPeak: 0.10, attack: 0.008,
      });
    } else if (surf.includes('wood') || surf.includes('timber') || surf.includes('plank')) {
      // Hollow trench duckboard / colonial floorboard thud
      this._playNoiseBurst({
        atTime: now, duration: 0.075, buffer: this.pinkNoise,
        filterType: 'bandpass', freqStart: 245 * j, q: 3.2, gainPeak: 0.30, attack: 0.004,
      });
      this._playNoiseBurst({
        atTime: now + 0.008, duration: 0.045, buffer: this.whiteNoise,
        filterType: 'bandpass', freqStart: 1250 * j, q: 2.0, gainPeak: 0.13, attack: 0.003,
      });
    } else if (surf.includes('iron') || surf.includes('metal') || surf.includes('armor')) {
      // Corrugated tin / steel clank
      this._playMetalPing(now, 620 * j, 0.22, 0.09, 6.0);
      this._playMetalPing(now + 0.01, 1780 * j, 0.16, 0.06, 8.0);
    } else {
      // Hill A1 wet red-clay mud squelch (dép cao su / boot suction)
      const thud = this.ctx.createOscillator();
      thud.type = 'sine';
      thud.frequency.setValueAtTime(118 * j, now);
      thud.frequency.exponentialRampToValueAtTime(46, now + 0.075);
      const tg = this.ctx.createGain();
      tg.gain.setValueAtTime(0.24, now);
      tg.gain.exponentialRampToValueAtTime(0.0008, now + 0.085);
      thud.connect(tg);
      tg.connect(this.foleyBus);
      thud.start(now);
      thud.stop(now + 0.09);

      // Wet sticky mud squelch sweep upward
      this._playNoiseBurst({
        atTime: now + 0.018, duration: 0.115, buffer: this.whiteNoise,
        filterType: 'bandpass', freqStart: 390 * j, freqEnd: 1320 * j, q: 3.4, gainPeak: 0.20, attack: 0.014,
      });
      // Rainwater splash droplets
      this._playNoiseBurst({
        atTime: now + 0.035, duration: 0.070, buffer: this.whiteNoise,
        filterType: 'highpass', freqStart: 2700 * j, gainPeak: 0.09, attack: 0.010,
      });
    }
  }

  // Hanoi 1946 Wall-Breaching ("Đục tường thông nhà"): explosive thump + crumbling brick + timber collapse
  playWallBreach() {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;

    // 1. Breaching impact / sledge & charge shock
    const sub = this.ctx.createOscillator();
    sub.type = 'triangle';
    sub.frequency.setValueAtTime(112, now);
    sub.frequency.exponentialRampToValueAtTime(32, now + 0.42);
    const sg = this.ctx.createGain();
    sg.gain.setValueAtTime(0.88, now);
    sg.gain.exponentialRampToValueAtTime(0.0008, now + 0.48);
    sub.connect(sg);
    sg.connect(this.gunBus);
    sub.start(now);
    sub.stop(now + 0.50);

    this._playNoiseBurst({
      atTime: now, duration: 0.34, buffer: this.whiteNoise,
      filterType: 'lowpass', freqStart: 1850, freqEnd: 320, q: 0.9, gainPeak: 1.25,
      target: this.gunBus, reverbSend: 0.88,
    });

    // 2. Splintering colonial timber lath & beams
    for (let i = 0; i < 4; i++) {
      const t = now + 0.04 + i * 0.065 + Math.random() * 0.03;
      this._playNoiseBurst({
        atTime: t, duration: 0.075, buffer: this.whiteNoise,
        filterType: 'bandpass', freqStart: 1150 + Math.random() * 900, freqEnd: 480, q: 3.8,
        gainPeak: 0.32, target: this.foleyBus, reverbSend: 0.55,
      });
    }

    // 3. Cascading crumbling bricks & tumbling masonry rubble
    for (let i = 0; i < 9; i++) {
      const t = now + 0.12 + i * 0.11 + Math.random() * 0.07;
      const decay = 1.0 - i / 11;
      this._playNoiseBurst({
        atTime: t, duration: 0.11 + Math.random() * 0.08, buffer: this.pinkNoise,
        filterType: 'bandpass', freqStart: 260 + Math.random() * 580, freqEnd: 160, q: 1.8,
        gainPeak: 0.42 * decay, attack: 0.005, target: this.foleyBus, reverbSend: 0.65,
      });
    }

    // 4. Settling lime-plaster & brick dust cloud hiss
    this._playNoiseBurst({
      atTime: now + 0.16, duration: 1.45, buffer: this.whiteNoise,
      filterType: 'bandpass', freqStart: 1950, freqEnd: 560, q: 0.75,
      gainPeak: 0.24, attack: 0.09, target: this.foleyBus, reverbSend: 0.50,
    });

    this._duckAmbienceForChestMic(0.40, 0.65);
  }

  // ============================================================================
  // DETONATION (960 KG TNT SEISMIC SHOCK / GRENADE) + P0 TINNITUS SAFE FILTER
  // ============================================================================
  _applyTinnitusDip(durationSec = 4.5, isMassive = true) {
    if (!this.ctx || !this.lowpass) return;
    const now = this.ctx.currentTime;
    const safeMode = Boolean(this.tinnitusSafeFilter);

    this.lowpass.frequency.cancelScheduledValues(now);
    this.lowpass.frequency.setValueAtTime(Math.max(120, this.lowpass.frequency.value), now);

    if (safeMode) {
      // P0 Accessibility Safe Mode: 180 Hz warm muffled filter + gentle sub-rumble, ZERO 4.2 kHz ring!
      const safeCut = isMassive ? 180 : 340;
      this.lowpass.frequency.exponentialRampToValueAtTime(safeCut, now + 0.06);
      this.lowpass.frequency.setValueAtTime(safeCut, now + (isMassive ? 0.55 : 0.20));
      this.lowpass.frequency.exponentialRampToValueAtTime(18000, now + durationSec);

      if (isMassive) {
        const rumble = this.ctx.createOscillator();
        rumble.type = 'sine';
        rumble.frequency.setValueAtTime(58, now + 0.05);
        rumble.frequency.exponentialRampToValueAtTime(42, now + durationSec);
        const rg = this.ctx.createGain();
        rg.gain.setValueAtTime(0.0005, now);
        rg.gain.linearRampToValueAtTime(0.18, now + 0.18);
        rg.gain.exponentialRampToValueAtTime(0.0005, now + durationSec);
        rumble.connect(rg);
        rg.connect(this.compressor);
        rumble.start(now);
        rumble.stop(now + durationSec + 0.08);
      }
    } else {
      // Authentic Mode: 520 Hz muffled recovery + capped 4.2 kHz tinnitus ring
      const authCut = isMassive ? 520 : 980;
      this.lowpass.frequency.exponentialRampToValueAtTime(authCut, now + 0.06);
      this.lowpass.frequency.setValueAtTime(authCut, now + (isMassive ? 0.42 : 0.15));
      this.lowpass.frequency.exponentialRampToValueAtTime(18000, now + durationSec);

      if (isMassive) {
        const ring = this.ctx.createOscillator();
        ring.type = 'sine';
        ring.frequency.setValueAtTime(4200, now);
        const rg = this.ctx.createGain();
        rg.gain.setValueAtTime(0.0004, now);
        rg.gain.linearRampToValueAtTime(0.072, now + 0.24);
        rg.gain.exponentialRampToValueAtTime(0.0004, now + durationSec);
        ring.connect(rg);
        rg.connect(this.master);
        ring.start(now);
        ring.stop(now + durationSec + 0.08);
      }
    }
  }

  playDetonation(isMassive960kg = true) {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;

    // 1. Deep 35 Hz Seismic Underground Shockwave
    const sub = this.ctx.createOscillator();
    sub.type = 'sine';
    if (isMassive960kg) {
      sub.frequency.setValueAtTime(52, now);
      sub.frequency.exponentialRampToValueAtTime(35, now + 0.35);
      sub.frequency.exponentialRampToValueAtTime(22, now + 2.35);
    } else {
      sub.frequency.setValueAtTime(96, now);
      sub.frequency.exponentialRampToValueAtTime(35, now + 0.72);
    }

    const sg = this.ctx.createGain();
    sg.gain.setValueAtTime(isMassive960kg ? 1.05 : 0.78, now);
    sg.gain.exponentialRampToValueAtTime(0.0008, now + (isMassive960kg ? 2.55 : 0.88));
    sub.connect(sg);
    sg.connect(this.compressor);
    sub.start(now);
    sub.stop(now + (isMassive960kg ? 2.65 : 0.92));

    // Secondary seismic harmonic chest rattle for 960kg TNT
    if (isMassive960kg) {
      const sub2 = this.ctx.createOscillator();
      sub2.type = 'triangle';
      sub2.frequency.setValueAtTime(74, now + 0.04);
      sub2.frequency.exponentialRampToValueAtTime(31, now + 1.55);
      const s2lp = this.ctx.createBiquadFilter();
      s2lp.type = 'lowpass';
      s2lp.frequency.value = 145;
      const s2g = this.ctx.createGain();
      s2g.gain.setValueAtTime(0.58, now + 0.04);
      s2g.gain.exponentialRampToValueAtTime(0.0008, now + 1.65);
      sub2.connect(s2lp);
      s2lp.connect(s2g);
      s2g.connect(this.compressor);
      sub2.start(now + 0.04);
      sub2.stop(now + 1.72);
    }

    // 2. Concussive HE / Earth-Eruption Blast Wave (saturating Chest-Mic Clipper!)
    this._playNoiseBurst({
      atTime: now,
      duration: isMassive960kg ? 2.55 : 0.92,
      buffer: this.pinkNoise,
      filterType: 'lowpass',
      freqStart: isMassive960kg ? 1850 : 1650,
      freqEnd: 175,
      q: 0.75,
      gainPeak: isMassive960kg ? 1.75 : 1.30,
      attack: 0.004,
      target: this.gunBus,
      reverbSend: 0.95,
    });

    // High-SPL pressure tear
    this._playNoiseBurst({
      atTime: now,
      duration: isMassive960kg ? 0.55 : 0.24,
      buffer: this.whiteNoise,
      filterType: 'highpass',
      freqStart: 680,
      gainPeak: isMassive960kg ? 1.45 : 1.05,
      attack: 0.002,
      target: this.gunBus,
    });

    // 3. Cascading Mud, Red Clay & Timber Debris Rain
    const chunkCount = isMassive960kg ? 12 : 5;
    for (let i = 0; i < chunkCount; i++) {
      const dt = (isMassive960kg ? 0.45 : 0.18) + Math.random() * (isMassive960kg ? 2.6 : 0.85);
      this._playNoiseBurst({
        atTime: now + dt,
        duration: 0.065 + Math.random() * 0.06,
        buffer: this.pinkNoise,
        filterType: 'bandpass',
        freqStart: 320 + Math.random() * 880,
        q: 2.0,
        gainPeak: 0.16 + Math.random() * 0.16,
        target: this.foleyBus,
      });
    }

    // 4. Ear Recovery / Tinnitus Snapshot (4.5s for 960kg TNT; 1.15s brief dip for close grenade)
    if (isMassive960kg) {
      this._applyTinnitusDip(4.5, true);
      this._duckAmbienceForChestMic(0.15, 2.2);
    } else {
      this._applyTinnitusDip(1.15, false);
      this._duckAmbienceForChestMic(0.45, 0.75);
    }
  }

  // ============================================================================
  // SUPERSONIC BULLET SNAP + WHIZ & DIEGETIC BALLISTIC HIT CONFIRMATION
  // ============================================================================
  playSupersonicWhiz() {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;

    let outNode = this.foleyBus;
    if (typeof this.ctx.createStereoPanner === 'function') {
      const panner = this.ctx.createStereoPanner();
      panner.pan.value = (Math.random() < 0.5 ? -1 : 1) * (0.35 + Math.random() * 0.55);
      panner.connect(this.foleyBus);
      outNode = panner;
    }

    // Sharp ballistic bow-shock whip crack (>343 m/s)
    this._playNoiseBurst({
      atTime: now,
      duration: 0.038,
      buffer: this.whiteNoise,
      filterType: 'highpass',
      freqStart: 2700,
      gainPeak: 0.55,
      attack: 0.001,
      target: outNode,
    });

    // Doppler air-rip whiz sweep
    this._playNoiseBurst({
      atTime: now + 0.008,
      duration: 0.095,
      buffer: this.whiteNoise,
      filterType: 'bandpass',
      freqStart: 5600,
      freqEnd: 880,
      q: 3.8,
      gainPeak: 0.44,
      attack: 0.004,
      target: outNode,
    });

    // Delayed distant enemy muzzle pop (~80ms crack-before-boom)
    this._playNoiseBurst({
      atTime: now + 0.082,
      duration: 0.14,
      buffer: this.pinkNoise,
      filterType: 'lowpass',
      freqStart: 640,
      freqEnd: 220,
      gainPeak: 0.22,
      attack: 0.008,
      target: outNode,
      reverbSend: 0.40,
    });
  }

  // Grounded physical ballistic impact confirmation (ZERO arcade beep!)
  playHitConfirm(isKill = false) {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;

    // Heavy wet cloth/body ballistic thump
    const thud = this.ctx.createOscillator();
    thud.type = 'sine';
    thud.frequency.setValueAtTime(isKill ? 142 : 165, now);
    thud.frequency.exponentialRampToValueAtTime(isKill ? 42 : 62, now + (isKill ? 0.095 : 0.065));

    const tg = this.ctx.createGain();
    tg.gain.setValueAtTime(isKill ? 0.42 : 0.28, now);
    tg.gain.exponentialRampToValueAtTime(0.0008, now + (isKill ? 0.11 : 0.075));

    thud.connect(tg);
    tg.connect(this.foleyBus);
    thud.start(now);
    thud.stop(now + 0.12);

    // Cloth / webbing puncture slap
    this._playNoiseBurst({
      atTime: now,
      duration: 0.055,
      buffer: this.pinkNoise,
      filterType: 'bandpass',
      freqStart: isKill ? 980 : 1240,
      freqEnd: 420,
      q: 1.8,
      gainPeak: isKill ? 0.30 : 0.22,
      attack: 0.002,
      target: this.foleyBus,
    });

    // Subtle M1 helmet / gear clatter on neutralize
    if (isKill) {
      this._playMetalPing(now + 0.045, 2150, 0.15, 0.055, 8.5, this.foleyBus);
      this._playNoiseBurst({
        atTime: now + 0.08,
        duration: 0.14,
        buffer: this.pinkNoise,
        filterType: 'lowpass',
        freqStart: 320,
        gainPeak: 0.20,
        attack: 0.012,
        target: this.foleyBus,
      });
    }
  }
}

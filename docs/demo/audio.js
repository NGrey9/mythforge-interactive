// 5-Layer Procedural Web Audio Engine (Zero external audio deps, $0, includes Tinnitus Safe Filter)
export class Project54AudioEngine {
  constructor() {
    this.ctx = null;
    this.master = null;
    this.lowpass = null;
    this.noiseBuffer = null;
    this.rainNode = null;
    this.tinnitusSafeFilter = false;
    this.started = false;
  }

  ensureStarted() {
    if (this.started && this.ctx) {
      if (this.ctx.state === 'suspended') this.ctx.resume();
      return;
    }
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    this.ctx = new AudioCtx();
    this.lowpass = this.ctx.createBiquadFilter();
    this.lowpass.type = 'lowpass';
    this.lowpass.frequency.value = 18000;

    this.master = this.ctx.createGain();
    this.master.gain.value = 0.72;

    this.lowpass.connect(this.master);
    this.master.connect(this.ctx.destination);

    // Pre-generate 2s white noise buffer
    const len = this.ctx.sampleRate * 2;
    this.noiseBuffer = this.ctx.createBuffer(1, len, this.ctx.sampleRate);
    const data = this.noiseBuffer.getChannelData(0);
    for (let i = 0; i < len; i++) data[i] = Math.random() * 2 - 1;

    this.startMonsoonRainBed();
    this.started = true;
  }

  startMonsoonRainBed() {
    if (!this.ctx) return;
    const src = this.ctx.createBufferSource();
    src.buffer = this.noiseBuffer;
    src.loop = true;

    const bp = this.ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.value = 1350;
    bp.Q.value = 0.55;

    const g = this.ctx.createGain();
    g.gain.value = 0.055;

    src.connect(bp);
    bp.connect(g);
    g.connect(this.lowpass);
    src.start();
    this.rainNode = src;
  }

  // 5-Layer Gunshot: Mechanical + Transient Crack + Indoor Slapback + Valley Tail + Sub-Bass Thump
  playGunshot(weaponId, isIndoor = false) {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    const isHeavyRifle = weaponId === 'WPN_MosinM44';

    // Layer 1 & 2: Muzzle Transient Crack
    const crack = this.ctx.createBufferSource();
    crack.buffer = this.noiseBuffer;
    const hp = this.ctx.createBiquadFilter();
    hp.type = 'highpass';
    hp.frequency.value = isHeavyRifle ? 950 : 1400;
    const cg = this.ctx.createGain();
    cg.gain.setValueAtTime(isHeavyRifle ? 0.95 : 0.62, now);
    cg.gain.exponentialRampToValueAtTime(0.001, now + (isHeavyRifle ? 0.22 : 0.11));
    crack.connect(hp); hp.connect(cg); cg.connect(this.lowpass);
    crack.start(now); crack.stop(now + 0.25);

    // Layer 5: Chest-Mounted Mic Sub-Bass Thump (45-120 Hz)
    const osc = this.ctx.createOscillator();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(isHeavyRifle ? 145 : 175, now);
    osc.frequency.exponentialRampToValueAtTime(36, now + (isHeavyRifle ? 0.19 : 0.10));
    const og = this.ctx.createGain();
    og.gain.setValueAtTime(isHeavyRifle ? 0.85 : 0.45, now);
    og.gain.exponentialRampToValueAtTime(0.001, now + (isHeavyRifle ? 0.22 : 0.12));
    osc.connect(og); og.connect(this.lowpass);
    osc.start(now); osc.stop(now + 0.24);

    // Layer 3 & 4: Indoor Slapback vs Exterior Valley Tail
    const tail = this.ctx.createBufferSource();
    tail.buffer = this.noiseBuffer;
    const lp = this.ctx.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = isIndoor ? 2800 : 880;
    const tg = this.ctx.createGain();
    const tailDur = isIndoor ? 0.65 : (isHeavyRifle ? 1.45 : 0.75);
    tg.gain.setValueAtTime(0.001, now);
    tg.gain.linearRampToValueAtTime(isIndoor ? 0.48 : 0.26, now + 0.035);
    tg.gain.exponentialRampToValueAtTime(0.001, now + tailDur);
    tail.connect(lp); lp.connect(tg); tg.connect(this.lowpass);
    tail.start(now + 0.02); tail.stop(now + tailDur + 0.05);

    // Bolt cycle mechanical clack for Mosin-Nagant M44
    if (isHeavyRifle) {
      this.playMetalClack(now + 0.36, 2200, 0.16);
      this.playMetalClack(now + 0.68, 1750, 0.20);
    }
  }

  playMetalClack(atTime, freq = 2400, amp = 0.15) {
    if (!this.ctx) return;
    const src = this.ctx.createBufferSource();
    src.buffer = this.noiseBuffer;
    const bp = this.ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.value = freq;
    bp.Q.value = 6.0;
    const g = this.ctx.createGain();
    g.gain.setValueAtTime(amp, atTime);
    g.gain.exponentialRampToValueAtTime(0.001, atTime + 0.055);
    src.connect(bp); bp.connect(g); g.connect(this.lowpass);
    src.start(atTime); src.stop(atTime + 0.06);
  }

  playMagCheck() {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    this.playMetalClack(now, 2600, 0.18);
    this.playMetalClack(now + 0.16, 1950, 0.12);
  }

  playSupersonicWhiz() {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    const src = this.ctx.createBufferSource();
    src.buffer = this.noiseBuffer;
    const bp = this.ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.setValueAtTime(5400, now);
    bp.frequency.exponentialRampToValueAtTime(900, now + 0.09);
    bp.Q.value = 3.5;
    const g = this.ctx.createGain();
    g.gain.setValueAtTime(0.42, now);
    g.gain.exponentialRampToValueAtTime(0.001, now + 0.10);
    src.connect(bp); bp.connect(g); g.connect(this.lowpass);
    src.start(now); src.stop(now + 0.11);
  }

  // 960 kg TNT Underground Detonation + 4.5s Tinnitus (with Safe Filter!)
  playDetonation(isMassive960kg = true) {
    this.ensureStarted();
    if (!this.ctx) return;
    const now = this.ctx.currentTime;

    // Sub-bass earth tremor
    const sub = this.ctx.createOscillator();
    sub.type = 'sine';
    sub.frequency.setValueAtTime(isMassive960kg ? 62 : 95, now);
    sub.frequency.exponentialRampToValueAtTime(22, now + (isMassive960kg ? 2.1 : 0.7));
    const sg = this.ctx.createGain();
    sg.gain.setValueAtTime(isMassive960kg ? 1.0 : 0.75, now);
    sg.gain.exponentialRampToValueAtTime(0.001, now + (isMassive960kg ? 2.4 : 0.85));
    sub.connect(sg); sg.connect(this.master);
    sub.start(now); sub.stop(now + 2.5);

    // Debris & blast noise
    const blast = this.ctx.createBufferSource();
    blast.buffer = this.noiseBuffer;
    const blp = this.ctx.createBiquadFilter();
    blp.type = 'lowpass';
    blp.frequency.setValueAtTime(1600, now);
    blp.frequency.exponentialRampToValueAtTime(220, now + (isMassive960kg ? 2.2 : 0.8));
    const bg = this.ctx.createGain();
    bg.gain.setValueAtTime(0.95, now);
    bg.gain.exponentialRampToValueAtTime(0.001, now + (isMassive960kg ? 2.4 : 0.9));
    blast.connect(blp); blp.connect(bg); bg.connect(this.master);
    blast.start(now); blast.stop(now + 2.5);

    // Tinnitus 4.5s filter recovery
    if (isMassive960kg) {
      this.lowpass.frequency.cancelScheduledValues(now);
      this.lowpass.frequency.setValueAtTime(480, now + 0.08);
      this.lowpass.frequency.exponentialRampToValueAtTime(18000, now + 4.6);

      if (!this.tinnitusSafeFilter) {
        const ring = this.ctx.createOscillator();
        ring.type = 'sine';
        ring.frequency.value = 4150;
        const rg = this.ctx.createGain();
        rg.gain.setValueAtTime(0.001, now);
        rg.gain.linearRampToValueAtTime(0.085, now + 0.25);
        rg.gain.exponentialRampToValueAtTime(0.0008, now + 4.5);
        ring.connect(rg); rg.connect(this.master);
        ring.start(now); ring.stop(now + 4.6);
      }
    }
  }
}

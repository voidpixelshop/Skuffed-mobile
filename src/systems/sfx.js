// Sound: real files from public/assets/audio when present, synth blips otherwise.
import { SOUNDS } from '../data/assets.js';

let actx = null;
let sm = null;              // Phaser's global sound manager
const takes = {};           // sound name -> number of loaded takes
const loops = {};           // sound name -> playing loop instance
const lastAt = {};          // throttle for rapid sounds
export const volume = { master: 1, sfx: 1, music: 1 };

export function initAudio() {
  if (sm?.context?.state === 'suspended') sm.context.resume();
  if (actx) { if (actx.state === 'suspended') actx.resume(); return; }
  try { actx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { actx = null; }
}

// Called by the boot scene once audio files are in the cache.
export function attachSounds(game) {
  sm = game.sound;
  for (const name of Object.keys(SOUNDS)) {
    let n = 0;
    while (game.cache.audio.exists(`${name}#${n}`)) n++;
    if (n) takes[name] = n;
  }
}
export const hasSoundFile = (name) => !!takes[name];

const SYNTH = {
  pistol:  ['square',   420, 140, 0.05, 0.025],
  scatter: ['sawtooth', 220, 60,  0.12, 0.05],
  hit:     ['triangle', 180, 90,  0.06, 0.035],
  die:     ['sawtooth', 140, 35,  0.22, 0.05],
  hurt:    ['sawtooth', 110, 60,  0.18, 0.08],
  pickup:  ['sine',     520, 1250, 0.2, 0.08],
  door:    ['triangle', 220, 440, 0.3,  0.08],
  radio:   ['square',   900, 700, 0.06, 0.02],
  win:     ['sine',     440, 880, 0.6,  0.1],
  page:    ['triangle', 300, 520, 0.08, 0.04],
};
function synth(kind) {
  const p = SYNTH[kind];
  if (!actx || !p) return;
  try {
    const t = actx.currentTime, o = actx.createOscillator(), g = actx.createGain();
    o.connect(g); g.connect(actx.destination);
    o.type = p[0]; o.frequency.setValueAtTime(p[1], t);
    o.frequency.exponentialRampToValueAtTime(p[2], t + p[3]);
    g.gain.setValueAtTime(p[4] * volume.master * volume.sfx, t); g.gain.exponentialRampToValueAtTime(0.0001, t + p[3]);
    o.start(t); o.stop(t + p[3] + 0.02);
  } catch (e) { /* ignore */ }
}

const isMusic = (name) => name.startsWith('music') || name === 'ambience';

// Play a one-shot. `gain` scales it (e.g. by distance).
export function sfx(name, gain = 1) {
  const s = SOUNDS[name];
  if (!s) return;
  const now = performance.now();
  if ((name === 'pistol' || name === 'scatter' || name === 'hit' || name === 'footstep') && now - (lastAt[name] || 0) < 45) return;
  lastAt[name] = now;
  if (sm && takes[name]) {
    const k = `${name}#${(Math.random() * takes[name]) | 0}`;
    const vol = s.volume * gain * volume.master * (isMusic(name) ? volume.music : volume.sfx);
    try { sm.play(k, { volume: vol, detune: s.vary ? (Math.random() * 2 - 1) * s.vary : 0 }); } catch (e) { /* ignore */ }
    return;
  }
  if (s.synth) synth(s.synth);
}

// Start or stop a looping sound (music, ambience, hack hum). Silent if no file.
export function loop(name, on = true) {
  const s = SOUNDS[name];
  if (!on) { if (loops[name]) { loops[name].stop(); loops[name].destroy(); delete loops[name]; } return; }
  if (loops[name] || !sm || !takes[name]) return;
  try {
    const inst = sm.add(`${name}#0`, { loop: true, volume: s.volume * volume.master * (isMusic(name) ? volume.music : volume.sfx) });
    inst.play();
    loops[name] = inst;
  } catch (e) { /* ignore */ }
}
export function stopAllLoops() { for (const n of Object.keys(loops)) loop(n, false); }

// Music: one track at a time, crossfaded. A track that is faded out is paused,
// so coming back to it (calm -> combat -> calm) carries on where it left off.
const tracks = {};          // music name -> sound instance
let current = null;
function fadeTo(inst, to, secs, done) {
  const from = inst.volume, t0 = performance.now(), id = (inst._fadeId = (inst._fadeId || 0) + 1);
  const step = () => {
    if (inst._fadeId !== id || !inst.manager) return;
    const k = Math.min(1, (performance.now() - t0) / (secs * 1000));
    inst.setVolume(from + (to - from) * k);
    if (k < 1) requestAnimationFrame(step); else if (done) done();
  };
  step();
}
export function music(name, secs = 1.5) {
  if (name === current) return;
  const prev = current;
  current = name;
  if (prev && tracks[prev]) { const p = tracks[prev]; fadeTo(p, 0, secs, () => { if (current !== prev && p.isPlaying) p.pause(); }); }
  if (!name || !sm || !takes[name]) return;
  try {
    let inst = tracks[name];
    if (!inst) { inst = tracks[name] = sm.add(`${name}#0`, { loop: true, volume: 0 }); inst.play(); }
    else if (inst.isPaused) inst.resume();
    else if (!inst.isPlaying) inst.play();
    fadeTo(inst, SOUNDS[name].volume * volume.master * volume.music, secs);
  } catch (e) { /* ignore */ }
}
// Restart music after the first tap (browsers block sound until then).
export function kickMusic() { const n = current; current = null; if (n) music(n, 0.6); }

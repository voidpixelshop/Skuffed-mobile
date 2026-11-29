// Tiny synth blips (no audio files). Starts on the first user gesture.
let actx = null, last = 0;
export function initAudio() {
  if (actx) { if (actx.state === 'suspended') actx.resume(); return; }
  try { actx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { actx = null; }
}
const P = {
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
export function sfx(kind) {
  if (!actx) return;
  const now = performance.now();
  if ((kind === 'pistol' || kind === 'scatter' || kind === 'hit') && now - last < 45) return;
  if (kind === 'pistol' || kind === 'scatter' || kind === 'hit') last = now;
  try {
    const p = P[kind], t = actx.currentTime, o = actx.createOscillator(), g = actx.createGain();
    o.connect(g); g.connect(actx.destination);
    o.type = p[0]; o.frequency.setValueAtTime(p[1], t);
    o.frequency.exponentialRampToValueAtTime(p[2], t + p[3]);
    g.gain.setValueAtTime(p[4], t); g.gain.exponentialRampToValueAtTime(0.0001, t + p[3]);
    o.start(t); o.stop(t + p[3] + 0.02);
  } catch (e) { /* ignore */ }
}

// Talking-face box (comm-screen style): the speaker waist-up in a small framed square, with scanlines
// and a flicker when the line opens.
//  - With talking sheets (talk/<who>_<gesture>.png + talk/<who>.json, tools/blender/render_talker.py):
//    the line's gesture loops while they speak, the mouth follows the letters, they blink, and they
//    settle into the idle loop when done.
//  - Otherwise the still portrait (portraits/<who>.png) with a small bob while speaking.
import { mouthAt, gestureOf, speakTime } from './talk.js';

// BootScene calls this once the sheets have loaded: names the frames inside each sheet
export function registerTalkFrames(scene, who) {
  const meta = scene.cache.json.get('talkmeta_' + who);
  if (!meta) return;
  for (const [g, G] of Object.entries(meta.gestures)) {
    const key = `talk_${who}_${g}`;
    if (!scene.textures.exists(key)) continue;
    const tex = scene.textures.get(key);
    G.base.forEach(([x, y], i) => tex.add('b' + i, 0, x, y, meta.size, meta.size));
    for (const [shape, cells] of Object.entries(G.shapes)) cells.forEach((c, i) => { if (c) tex.add(shape + i, 0, c[0], c[1], c[4], c[5]); });
  }
}

export function makeFaceBox(scene, depth = 0) {
  const img = scene.add.image(0, 0, '__DEFAULT').setVisible(false).setDepth(depth).setOrigin(0, 0);
  const mouth = scene.add.image(0, 0, '__DEFAULT').setVisible(false).setDepth(depth + 0.002).setOrigin(0, 0);
  const eyes = scene.add.image(0, 0, '__DEFAULT').setVisible(false).setDepth(depth + 0.003).setOrigin(0, 0);
  const over = scene.add.graphics().setDepth(depth + 0.01);
  const blinkSeed = Math.random() * 3;
  const meta = (who) => scene.cache.json.get('talkmeta_' + who);
  const animated = (who) => { const m = meta(who); return !!(m && scene.textures.exists(`talk_${who}_idle`)); };
  return {
    img, over,
    has: (who) => animated(who) || scene.textures.exists('face_' + who),
    hide() { img.setVisible(false); mouth.setVisible(false); eyes.setVisible(false); over.clear(); },
    // g: background graphics; x,y top-left; s size; t seconds since the line opened; line {who, text, gesture}
    // returns false when there is nothing to show for this speaker
    draw(g, who, x, y, s, col, a, t, line) {
      over.clear();
      let al = a;
      if (t < 0.28) al *= (Math.floor(t * 40) % 3 === 0) ? 0.35 : 1;      // power-on flicker
      if (animated(who)) {
        const m = meta(who), speaking = t < speakTime(line.text);
        let gname = speaking ? gestureOf(line) : 'idle';
        if (!m.gestures[gname] || !scene.textures.exists(`talk_${who}_${gname}`)) gname = 'idle';
        const G = m.gestures[gname], key = `talk_${who}_${gname}`;
        const fi = Math.floor(t * Math.max(G.fps, 3)) % G.n;   // at least 3 fps so slow clips still move
        const k = (s - 4) / m.size, ox = x + 2, oy = y + 2;
        g.fillStyle(0x05080a, 0.9 * a).fillRect(x, y, s, s);
        g.fillStyle(col, 0.18 * a).fillRect(x, y, s, s);
        img.setVisible(true).setOrigin(0, 0).setTexture(key, 'b' + fi).setAlpha(al).setPosition(ox, oy).setScale(k);
        const shape = speaking ? mouthAt(line.text, t) : null;
        const cell = shape && G.shapes[shape] && G.shapes[shape][fi];
        if (cell) mouth.setVisible(true).setTexture(key, shape + fi).setAlpha(al).setPosition(ox + cell[2] * k, oy + cell[3] * k).setScale(k);
        else mouth.setVisible(false);
        const bc = G.shapes.blink && G.shapes.blink[fi];
        const blinking = ((t + blinkSeed) % 3.4) < 0.13;
        if (bc && blinking) eyes.setVisible(true).setTexture(key, 'blink' + fi).setAlpha(al).setPosition(ox + bc[2] * k, oy + bc[3] * k).setScale(k);
        else eyes.setVisible(false);
      } else if (scene.textures.exists('face_' + who)) {
        mouth.setVisible(false); eyes.setVisible(false);
        g.fillStyle(0x05080a, 0.9 * a).fillRect(x, y, s, s);
        g.fillStyle(col, 0.18 * a).fillRect(x, y, s, s);
        const talking = t < speakTime(line.text);
        const bob = talking ? Math.abs(Math.sin(t * 18)) : 0;
        const src = scene.textures.get('face_' + who).getSourceImage();
        const k = (s - 4) / Math.max(src.width, src.height);
        img.setVisible(true).setTexture('face_' + who).setAlpha(al).setOrigin(0.5, 1)
          .setPosition(x + s / 2, y + s - 2 + bob * 1.5).setScale(k, k * (1 + bob * 0.02));
      } else { this.hide(); return false; }
      for (let yy = y + 1; yy < y + s; yy += 3) over.fillStyle(0x000000, 0.13 * a).fillRect(x, yy, s, 1);   // scanlines
      over.lineStyle(2, col, 0.9 * a).strokeRect(x, y, s, s);
      over.fillStyle(col, 0.9 * a).fillRect(x, y, 6, 6).fillRect(x + s - 6, y + s - 6, 6, 6);          // corner ticks
      return true;
    },
  };
}

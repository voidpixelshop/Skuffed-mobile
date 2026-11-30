import Phaser from 'phaser';
import { CUTSCENES } from '../data/map1.js';
import { updateSave } from '../systems/save.js';
import { initAudio, sfx, music } from '../systems/sfx.js';
import { clamp } from '../systems/physics.js';
import { panelMedia } from '../data/assets.js';
import { makeFaceBox } from '../systems/facebox.js';
import { speakTime } from '../systems/talk.js';

const FACECOL = { MAYA: 0x5fd0ff, ROOK: 0x9fe36b, VALE: 0xff6b6b, PRIYA: 0x7fe3d6 };

const FONT = 'system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
const SPEAKER = { MAYA: '#5fd0ff', ROOK: '#9fe36b', VALE: '#ff6b6b', PRIYA: '#7fe3d6' };
const CPS = 42; // caption typing speed, characters per second

// Motion-comic player: still panels drawn in code, light motion, typed captions.
export default class CutsceneScene extends Phaser.Scene {
  constructor() { super('Cutscene'); }

  init(data) {
    this.key = data.key;
    this.next = data.next;
    this.nextData = data.nextData || {};
    this.script = CUTSCENES[this.key];
  }

  create() {
    music('music_cutscene');
    this.g = this.add.graphics();
    this.art = [];
    this.box = this.add.graphics().setDepth(5);
    const res = Math.min(window.devicePixelRatio || 1, 2);
    this.tWho = this.add.text(0, 0, '', { fontFamily: FONT, fontSize: '13px', fontStyle: 'bold', color: '#fff' }).setDepth(6).setResolution(res);
    this.tBody = this.add.text(0, 0, '', { fontFamily: FONT, fontSize: '18px', color: '#f2f5ef', lineSpacing: 4 }).setDepth(6).setResolution(res);
    this.tHint = this.add.text(0, 0, 'tap to continue ▸', { fontFamily: FONT, fontSize: '12px', color: '#9aa79a' }).setOrigin(1, 1).setDepth(6).setResolution(res);
    this.tCount = this.add.text(0, 0, '', { fontFamily: FONT, fontSize: '12px', fontStyle: 'bold', color: '#9aa79a' }).setDepth(6).setResolution(res);
    this.skip = this.add.text(0, 0, 'SKIP ▸▸', { fontFamily: FONT, fontSize: '14px', fontStyle: 'bold', color: '#e8efe8', backgroundColor: '#00000099', padding: { x: 12, y: 8 } })
      .setOrigin(1, 0).setDepth(7).setResolution(res).setInteractive({ useHandCursor: true });
    this.skip.on('pointerdown', (p, lx, ly, ev) => { ev.stopPropagation(); this.finish(); });
    this.input.on('pointerdown', () => { initAudio(); this.advance(); });
    this.input.keyboard.on('keydown-SPACE', () => this.advance());
    this.input.keyboard.on('keydown-ENTER', () => this.advance());
    this.input.keyboard.on('keydown-ESC', () => this.finish());
    this.face = makeFaceBox(this, 5.5);
    this.idx = -1;
    this.done = false;
    this.show(0);
  }

  show(i) {
    this.idx = i;
    this.pt = 0; this.typed = 0; this.waitT = 0;
    for (const a of this.art) a.destroy();
    this.art = [];
    this.stopMedia();
    this.panel = this.script.panels[i];
    // Rendered media for this panel (from Blender etc.) replaces the drawn art.
    const m = panelMedia(this.key, i + 1), key = 'cs_' + m.id;
    this.mediaDone = true; this.voiceDur = 0; this.mediaIsVideo = false;
    if (m.video && this.cache.video.exists(key)) {
      this.media = this.add.video(0, 0, key).setDepth(1);
      this.media.play(false);
      this.mediaDone = false; this.mediaIsVideo = true;
      this.media.once('complete', () => { this.mediaDone = true; });
    } else if (this.textures.exists(key)) {
      this.media = this.add.image(0, 0, key).setDepth(1);
    }
    if (this.cache.audio.exists('vo_' + m.id)) {
      this.voice = this.sound.add('vo_' + m.id);
      this.voice.play();
      this.voiceDur = this.voice.duration || 0;
      this.mediaDone = false;
      this.voice.once('complete', () => { this.mediaDone = true; });
    }
    this.cameras.main.fadeIn(260, 0, 0, 0);
    sfx('page');
  }

  stopMedia() {
    if (this.media) { if (this.media.stop) this.media.stop(); this.media.destroy(); this.media = null; }
    if (this.voice) { this.voice.stop(); this.voice.destroy(); this.voice = null; }
  }

  advance() {
    if (this.done) return;
    const full = this.panel.text.length;
    if (this.typed < full) { this.typed = full; return; }
    if (this.idx + 1 < this.script.panels.length) this.show(this.idx + 1);
    else this.finish();
  }

  finish() {
    if (this.done) return;
    this.done = true;
    this.stopMedia();
    if (this.key === 'intro') updateSave((s) => { s.introSeen = true; });
    this.cameras.main.fadeOut(250, 0, 0, 0);
    this.cameras.main.once('camerafadeoutcomplete', () => this.scene.start(this.next, this.nextData));
  }

  // text helper for words inside the art (destroyed on panel change)
  word(x, y, s, size, color, opts = {}) {
    const t = this.add.text(x, y, s, { fontFamily: opts.mono ? '"Courier New",ui-monospace,monospace' : FONT, fontSize: size + 'px', fontStyle: opts.bold === false ? 'normal' : 'bold', color, align: 'center' })
      .setOrigin(opts.ox ?? 0.5, opts.oy ?? 0.5).setDepth(2).setResolution(Math.min(window.devicePixelRatio || 1, 2));
    this.art.push(t);
    return t;
  }

  update(_, dms) {
    const dt = Math.min(0.05, dms / 1000);
    this.pt += dt;
    const W = this.scale.width, H = this.scale.height;
    const capH = clamp(H * 0.24, 110, 170);
    const artH = H - capH;
    const g = this.g.clear();
    g.fillStyle(0x07090b).fillRect(0, 0, W, H);
    if (this.media) {
      // cover-fit the render into the art area
      const iw = this.media.width || 1, ih = this.media.height || 1;
      this.media.setPosition(W / 2, artH / 2).setScale(Math.max(W / iw, artH / ih));
    } else {
      if (this.art.length === 0) this.setupArt(W, artH);
      this.drawArt(g, this.panel.art, W, artH, this.pt);
    }

    // caption
    const P = this.panel;
    const cps = this.voiceDur > 0 ? P.text.length / Math.max(0.5, this.voiceDur * 0.85) : CPS; // subtitles keep pace with the voice
    this.typed = Math.min(P.text.length, this.typed + cps * dt);
    const b = this.box.clear();
    b.fillStyle(0x07090b).fillRect(0, 0, W, 3).fillRect(0, 0, 3, artH).fillRect(W - 3, 0, 3, artH); // comic gutter
    b.lineStyle(2, 0xe8efe8, 0.25).strokeRect(10, 10, W - 20, artH - 14);
    b.fillStyle(0x0b0e10).fillRect(0, artH, W, capH);
    b.lineStyle(2, 0x9fe36b, 0.5).lineBetween(0, artH, W, artH);
    const padX = Math.max(18, (W - 760) / 2);
    const fs = Math.min(capH - 28, 140);
    // a rendered video panel shows the speaker itself, so the face box is only for drawn / still panels
    const hasFace = !!P.who && !this.mediaIsVideo && this.face.draw(b, P.who, padX, artH + 14, fs, FACECOL[P.who] || 0xffffff, 1, this.pt, P);
    if (!hasFace) this.face.hide();
    const tx = hasFace ? padX + fs + 16 : padX;
    this.tWho.setText(P.who ? P.who : 'CAPTION').setColor(SPEAKER[P.who] || '#ffd65a').setPosition(tx, artH + 16);
    this.tBody.setText(P.text.slice(0, Math.floor(this.typed))).setWordWrapWidth(W - padX - tx).setPosition(tx, artH + 38)
      .setFontStyle(P.who ? 'normal' : 'italic');
    const doneTyping = this.typed >= P.text.length;
    this.tHint.setPosition(W - padX, H - 12).setAlpha(doneTyping ? 0.5 + 0.5 * Math.sin(this.pt * 5) : 0);
    this.tCount.setPosition(tx, H - 26).setText(`${this.script.name.toUpperCase()} · ${this.idx + 1}/${this.script.panels.length}`);
    this.skip.setPosition(W - 16, 16);
    if (doneTyping && this.mediaDone && (!P.who || this.pt > speakTime(P.text))) { this.waitT += dt; if (this.waitT > (this.voiceDur || this.media ? 1.2 : 4.5)) this.advance(); }
  }

  // one-time text inside a panel
  setupArt(W, H) {
    const a = this.panel.art, s = Math.min(W, H) / 400;
    if (a === 'monitor') {
      this.word(W / 2 - Math.min(W * 0.36, 300) + 14, H * 0.16 + 14, 'CAM 04 · FLOOR 12', 12 * s, '#b8ffd0', { ox: 0, oy: 0, mono: true });
      this.recWord = this.word(W / 2 + Math.min(W * 0.36, 300) - 14, H * 0.16 + 14, '● REC', 12 * s, '#ff5a5a', { ox: 1, oy: 0, mono: true });
    } else if (a === 'badge') {
      const bw = Math.min(W * 0.42, 240 * s), bx = W / 2 - bw / 2, by = H * 0.28;
      this.word(W / 2, by + bw * 0.12, 'VALE DYNAMICS', 13 * s, '#1d3557');
      this.word(bx + bw * 0.62, by + bw * 0.5, 'D. PARK\nACCOUNTS', 12 * s, '#222222');
      this.word(W / 2, by + bw * 0.9, 'EMPLOYEE OF THE MONTH', 10 * s, '#b8860b');
    } else if (a === 'title') {
      this.word(W / 2, H * 0.42, 'MAP 1', 26 * s, '#9fe36b');
      this.word(W / 2, H * 0.58, 'THE CORPORATE\nOFFICE', 34 * s, '#e8efe8');
    } else if (a === 'terminal') {
      const lines = ['> AUTH LEVEL 4 ... OK', '> OPEN /lazarus/phase3', '', 'PROJECT LAZARUS', 'PHASE 3: WORKFORCE CONTINUITY', 'STATUS: ROLLOUT IN PROGRESS', 'SITES: 1 OF 214'];
      this.termLines = lines.map((l, i) => this.word(W * 0.14, H * 0.2 + i * 22 * s, '', 15 * s, i >= 3 ? '#5fffb0' : '#3fae6a', { ox: 0, oy: 0, mono: true }));
      this.termText = lines;
    } else if (a === 'vale') {
      this.recWord = this.word(W * 0.2 + 12, H * 0.14 + 10, '● REC  VIDEO LOG 0117', 12 * s, '#ff5a5a', { ox: 0, oy: 0, mono: true });
    } else if (a === 'stairs') {
      this.word(W * 0.78, H * 0.16, 'EXIT', 18 * s, '#5fff9a');
      this.word(W * 0.78, H * 0.16 + 24 * s, 'B2 · PARKING', 11 * s, '#9fe36b');
    } else if (a === 'city') {
      this.word(W * 0.5, H * 0.08 + 6, 'OUTBREAK · LIVE', 13 * s, '#ff8a8a', { oy: 0 });
    }
    if (this.art.length === 0) this.art.push(this.add.text(0, 0, '')); // marks setup as done
  }

  drawArt(g, art, W, H, t) {
    const s = Math.min(W, H) / 400;
    const lerpC = (c1, c2, f) => { const a = Phaser.Display.Color.ValueToColor(c1), b = Phaser.Display.Color.ValueToColor(c2); const r = Phaser.Display.Color.Interpolate.ColorWithColor(a, b, 100, Math.round(f * 100)); return Phaser.Display.Color.GetColor(r.r, r.g, r.b); };
    const bands = (c1, c2) => { for (let i = 0; i < 12; i++) g.fillStyle(lerpC(c1, c2, i / 11)).fillRect(0, (H * i) / 12, W, H / 12 + 1); };
    const silhouette = (x, y, sc, col = 0x050607) => {
      g.fillStyle(col).fillCircle(x, y - 46 * sc, 16 * sc);
      g.fillEllipse(x, y + 4 * sc, 70 * sc, 90 * sc);
    };
    switch (art) {
      case 'tower': {
        bands(0x0a1020, 0x2a2440);
        const drift = t * 6;
        const tw = Math.min(W * 0.34, 260 * s), tx = W / 2 - tw / 2 - drift * 0.3, ty = H * 0.14;
        g.fillStyle(0x0d0f16).fillRect(tx - tw * 0.9, H * 0.55, tw * 0.6, H).fillRect(tx + tw * 1.3, H * 0.48, tw * 0.5, H);
        g.fillStyle(0x151824).fillRect(tx, ty, tw, H);
        const rows = 16, cols = 7, cw = tw / cols, rh = (H - ty) / rows;
        for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
          const lit = r === 5;
          const flick = lit ? (Math.sin(t * 13 + c) > -0.6 ? 1 : 0.4) : 0.18;
          g.fillStyle(lit ? 0xffd97a : 0x2b3350, flick).fillRect(tx + c * cw + cw * 0.18, ty + r * rh + rh * 0.25, cw * 0.64, rh * 0.5);
        }
        g.fillStyle(0x9aa0b0).fillRect(tx + tw * 0.48, ty - 30 * s, 3, 30 * s);
        g.fillStyle(0xff4a4a, 0.5 + 0.5 * Math.sin(t * 4)).fillCircle(tx + tw * 0.48 + 1.5, ty - 30 * s, 4);
        g.lineStyle(1.5, 0x9db4ff, 0.35);
        for (let i = 0; i < 90; i++) {
          const x = (i * 97.3 + t * 70) % (W + 40) - 20, y = (i * 53.7 + t * 820) % (H + 40) - 20;
          g.lineBetween(x, y, x - 5, y + 16);
        }
        if (t % 5 > 4.85) g.fillStyle(0xffffff, 0.25).fillRect(0, 0, W, H);
        break; }
      case 'desk': {
        bands(0x0b1018, 0x121820);
        const mw = Math.min(W * 0.2, 130 * s), mh = mw * 0.62, my = H * 0.2;
        for (let i = -1; i <= 1; i++) {
          const x = W / 2 + i * (mw + 14) - mw / 2, fl = 0.6 + 0.4 * Math.sin(t * (9 + i * 3) + i);
          g.fillStyle(0x1a1f28).fillRect(x - 6, my - 6, mw + 12, mh + 12);
          g.fillStyle(0x2ad0ff, 0.25 * fl).fillRect(x - 20, my - 20, mw + 40, mh + 40);
          g.fillStyle(i === 0 ? 0x3d6a54 : 0x2d4f6a, fl).fillRect(x, my, mw, mh);
          g.fillStyle(0x0b1018, 0.4);
          for (let k = 0; k < mh; k += 4) g.fillRect(x, my + k, mw, 1);
        }
        g.fillStyle(0x3a2c20).fillRect(0, H * 0.62, W, H * 0.4);
        g.fillStyle(0x222222).fillRect(W * 0.62, H * 0.56, 34 * s, 50 * s);
        g.fillStyle(0xff3030, Math.sin(t * 8) > 0 ? 1 : 0.2).fillCircle(W * 0.62 + 10 * s, H * 0.56 + 8 * s, 4 * s);
        silhouette(W * 0.3, H * 0.9, 1.9 * s);
        break; }
      case 'monitor': {
        g.fillStyle(0x07090b).fillRect(0, 0, W, H);
        const mw = Math.min(W * 0.72, 600), mh = H * 0.7, mx = W / 2 - mw / 2, my = H * 0.16;
        g.fillStyle(0x1a1f28).fillRoundedRect(mx - 14, my - 14, mw + 28, mh + 28, 10);
        g.fillStyle(0x0f2a22).fillRect(mx, my, mw, mh);
        for (let r = 0; r < 3; r++) {
          const yy = my + mh * (0.38 + r * 0.22);
          g.fillStyle(0x1d4a3a).fillRect(mx + mw * 0.06, yy, mw * 0.88, 10 * s);
          for (let c = 0; c < 6; c++) {
            const xx = mx + mw * (0.12 + c * 0.155), rise = clamp((t - (r * 0.4 + c * 0.15)) * 1.4, 0, 1);
            const hy = yy - 14 * s - rise * 18 * s;
            g.fillStyle(0x0a1a14).fillEllipse(xx, hy + 18 * s, 22 * s, 26 * s).fillCircle(xx, hy, 9 * s);
            if (rise > 0.6) g.fillStyle(0xffffff).fillCircle(xx - 3 * s, hy - 1, 1.6 * s).fillCircle(xx + 3 * s, hy - 1, 1.6 * s);
          }
        }
        g.fillStyle(0x9fffcf, 0.06);
        for (let k = 0; k < mh; k += 3) g.fillRect(mx, my + k, mw, 1);
        g.fillStyle(0xffffff, 0.05).fillRect(mx, my + ((t * 120) % mh), mw, 14);
        if (this.recWord) this.recWord.setAlpha(Math.sin(t * 5) > 0 ? 1 : 0.2);
        break; }
      case 'badge': {
        bands(0x3e5a36, 0x22331e);
        g.lineStyle(3, 0x2a3f24, 0.6);
        for (let i = 0; i < 7; i++) { const x = W * (0.1 + i * 0.14); g.lineBetween(x, 0, x + 30 * Math.sin(i), H); }
        const bw = Math.min(W * 0.42, 240 * s), bx = W / 2 - bw / 2, by = H * 0.28, sway = Math.sin(t * 1.6) * 4;
        g.fillStyle(0x1d3557).fillRect(W / 2 - 8 + sway - 50, 0, 10, by + 4).fillRect(W / 2 - 8 + sway + 50, 0, 10, by + 4);
        g.fillStyle(0xf4f1e8).fillRoundedRect(bx + sway, by, bw, bw * 1.0, 8);
        g.fillStyle(0x1d3557).fillRect(bx + sway, by + bw * 0.2, bw, 4);
        g.fillStyle(0x8a9097).fillRect(bx + bw * 0.1 + sway, by + bw * 0.3, bw * 0.32, bw * 0.4);
        g.fillStyle(0xd7b48a).fillCircle(bx + bw * 0.26 + sway, by + bw * 0.45, bw * 0.09);
        g.fillStyle(0x7a1010, 0.85).fillCircle(bx + bw * 0.8 + sway, by + bw * 0.78, bw * 0.08).fillCircle(bx + bw * 0.72 + sway, by + bw * 0.9, bw * 0.04).fillCircle(bx + bw * 0.12 + sway, by + bw * 0.95, bw * 0.05);
        break; }
      case 'title': {
        bands(0x2a0a0a, 0x07090b);
        const fl = Math.sin(t * 30) > 0.3 && t < 0.6 ? 1 : 0;
        silhouette(W * 0.18, H * 0.95, 2.4 * s);
        g.fillStyle(0x050607).fillRect(W * 0.18, H * 0.62, 110 * s, 22 * s);
        g.fillStyle(0x1d1f23).fillRect(W * 0.18 + 90 * s, H * 0.6, 60 * s, 18 * s);
        if (fl) g.fillStyle(0xfff2a8).fillCircle(W * 0.18 + 160 * s, H * 0.61, 14 * s);
        g.lineStyle(2, 0x9fe36b, 0.4).lineBetween(W * 0.3, H * 0.5, W * 0.7, H * 0.5);
        break; }
      case 'terminal': {
        g.fillStyle(0x020604).fillRect(0, 0, W, H);
        g.fillStyle(0x0a1f14).fillRoundedRect(W * 0.08, H * 0.1, W * 0.84, H * 0.8, 16);
        let budget = t * 40;
        this.termLines?.forEach((tl, i) => {
          const full = this.termText[i], n = Math.max(0, Math.min(full.length, Math.floor(budget)));
          budget -= full.length + 4;
          tl.setText(full.slice(0, n) + (n < full.length && n > 0 && Math.sin(t * 10) > 0 ? '█' : ''));
        });
        g.fillStyle(0x5fffb0, 0.04);
        for (let k = 0; k < H; k += 3) g.fillRect(0, k, W, 1);
        break; }
      case 'vale': {
        g.fillStyle(0x07090b).fillRect(0, 0, W, H);
        const fx = W * 0.2, fy = H * 0.14, fw = W * 0.6, fh = H * 0.76;
        g.fillStyle(0x24272c).fillRoundedRect(fx - 12, fy - 12, fw + 24, fh + 24, 12);
        g.fillStyle(0x2b3a4a).fillRect(fx, fy, fw, fh);
        const cx = fx + fw / 2, bs = Math.min(fw, fh) / 260;
        g.fillStyle(0x15171c).fillTriangle(cx - 110 * bs, fy + fh, cx + 110 * bs, fy + fh, cx, fy + fh * 0.48);
        g.fillStyle(0x15171c).fillRect(cx - 110 * bs, fy + fh * 0.72, 220 * bs, fh * 0.3);
        g.fillStyle(0xf2f2f2).fillTriangle(cx - 26 * bs, fy + fh * 0.6, cx + 26 * bs, fy + fh * 0.6, cx, fy + fh * 0.86);
        g.fillStyle(0xa01818).fillTriangle(cx - 8 * bs, fy + fh * 0.62, cx + 8 * bs, fy + fh * 0.62, cx, fy + fh * 0.84);
        g.fillStyle(0xc9d1b8).fillCircle(cx, fy + fh * 0.4, 44 * bs);
        g.fillStyle(0x6b6f5e).fillCircle(cx - 15 * bs, fy + fh * 0.37, 6 * bs).fillCircle(cx + 15 * bs, fy + fh * 0.37, 6 * bs);
        g.fillStyle(0xffffff).fillCircle(cx - 15 * bs, fy + fh * 0.37, 2 * bs).fillCircle(cx + 15 * bs, fy + fh * 0.37, 2 * bs);
        g.lineStyle(3 * bs, 0x3a1010); g.beginPath(); g.arc(cx, fy + fh * 0.42, 22 * bs, 0.2, Math.PI - 0.2); g.strokePath();
        g.fillStyle(0xffffff, 0.06);
        for (let k = 0; k < fh; k += 3) g.fillRect(fx, fy + k, fw, 1);
        if (Math.sin(t * 2.3) > 0.92) g.fillStyle(0xffffff, 0.15).fillRect(fx, fy + ((t * 300) % fh), fw, 20);
        if (this.recWord) this.recWord.setAlpha(Math.sin(t * 5) > 0 ? 1 : 0.2);
        break; }
      case 'city': {
        g.fillStyle(0x0b0f14).fillRect(0, 0, W, H);
        g.lineStyle(1, 0x1f2a36);
        for (let x = 0; x < W; x += 34 * s) g.lineBetween(x, 0, x, H);
        for (let y = 0; y < H; y += 34 * s) g.lineBetween(0, y, W, y);
        g.lineStyle(10 * s, 0x10283a).lineBetween(0, H * 0.75, W, H * 0.55);
        const ox = W * 0.42, oy = H * 0.48;
        g.fillStyle(0xffffff).fillRect(ox - 6, oy - 6, 12, 12);
        for (let i = 0; i < 160; i++) {
          const a = i * 2.399, r = Math.sqrt(i) * 22 * s, x = ox + Math.cos(a) * r * 1.4, y = oy + Math.sin(a) * r;
          const appear = r / (60 * s);
          if (t > appear && x > 12 && x < W - 12 && y > 12 && y < H - 12) {
            const k = clamp((t - appear) * 3, 0, 1);
            g.fillStyle(0xff3b3b, 0.35 + 0.5 * k).fillCircle(x, y, (2 + 2 * k) * s);
          }
        }
        break; }
      case 'stairs': {
        bands(0x1a0b0b, 0x0b0607);
        const pulse = 0.35 + 0.25 * Math.sin(t * 3);
        g.fillStyle(0xff2020, pulse * 0.4).fillCircle(W * 0.5, 0, W * 0.5);
        const steps = 9, sw = W / steps, sh = H * 0.06;
        g.fillStyle(0x2a2224);
        for (let i = 0; i < steps; i++) g.fillRect(i * sw, H * 0.35 + i * sh, sw + 1, H);
        g.lineStyle(2, 0x4a3a3c);
        for (let i = 0; i < steps; i++) g.lineBetween(i * sw, H * 0.35 + i * sh, (i + 1) * sw, H * 0.35 + i * sh);
        g.lineStyle(4, 0x6a5a5c).lineBetween(0, H * 0.28, W, H * 0.28 + steps * sh);
        const walk = (t * 0.06) % 0.2;
        silhouette(W * (0.38 + walk), H * 0.35 + (4.4 + walk * 9) * sh - 8, 1.1 * s);
        silhouette(W * (0.26 + walk), H * 0.35 + (3.3 + walk * 9) * sh - 8, 0.95 * s, 0x0a1514);
        g.fillStyle(0x0d2b14).fillRect(W * 0.78 - 40 * s, H * 0.16 - 18 * s, 80 * s, 50 * s);
        break; }
    }
  }
}

import Phaser from 'phaser';
import { makeTextures } from '../systems/textures.js';
import { attachSounds } from '../systems/sfx.js';
import { SOUNDS, soundFiles, PLAYER_SPRITE, hasAsset, ASSET_BASE, panelMedia, walkFrames, zombieLooks, SURFACES, surfaceFile, PRIYA_SPRITE, framesOf, PICKUP_ART, pickupFile, portraitFile, MOVE_DIRS, PLAYER_MOVE, talkFiles } from '../data/assets.js';
import { CUTSCENES } from '../data/map1.js';
import { registerTalkFrames } from '../systems/facebox.js';

const SPEAKERS = ['ROOK', 'MAYA', 'PRIYA', 'VALE'];

// Loads whatever real assets exist in public/assets, then bakes the code-drawn
// fallbacks and opens the menu.
export default class BootScene extends Phaser.Scene {
  constructor() { super('Boot'); }

  preload() {
    const W = this.scale.width, H = this.scale.height;
    const bar = this.add.graphics();
    const txt = this.add.text(W / 2, H / 2 - 24, 'LOADING', { fontFamily: 'system-ui,sans-serif', fontSize: '14px', fontStyle: 'bold', color: '#9fe36b' }).setOrigin(0.5);
    this.load.on('progress', (v) => {
      bar.clear().fillStyle(0x1b261b).fillRect(W / 2 - 120, H / 2, 240, 8).fillStyle(0x9fe36b).fillRect(W / 2 - 120, H / 2, 240 * v, 8);
    });
    this.load.on('loaderror', (file) => console.warn('[assets] could not load', file.src));

    for (const name of Object.keys(SOUNDS)) for (const f of soundFiles(name)) this.load.audio(f.key, f.url);
    if (hasAsset(PLAYER_SPRITE.file)) this.load.image('player_render', ASSET_BASE + PLAYER_SPRITE.file);
    walkFrames().forEach((f, i) => this.load.image(`player_walk_${i}`, ASSET_BASE + f));
    for (const a of ['idle', 'walk']) framesOf(PRIYA_SPRITE[a]).forEach((f, i) => this.load.image(`priya_${a}_${i}`, ASSET_BASE + f));
    for (const d of MOVE_DIRS) {   // 8-way move frames for Rook and the armed follower
      framesOf(`${PLAYER_MOVE.prefix}${d}_`).forEach((f, i) => this.load.image(`player_move_${d}_${i}`, ASSET_BASE + f));
      framesOf(`${PRIYA_SPRITE.armed}${d}_`).forEach((f, i) => this.load.image(`priya_armed_${d}_${i}`, ASSET_BASE + f));
    }
    framesOf(`${PRIYA_SPRITE.armed}idle_`).forEach((f, i) => this.load.image(`priya_armed_idle_${i}`, ASSET_BASE + f));
    for (const t of Object.keys(PICKUP_ART.width)) { const f = pickupFile(t); if (f) this.load.image('pkimg_' + t, f); }
    for (const w of SPEAKERS) {
      const f = portraitFile(w); if (f) this.load.image('face_' + w, f);
      const tf = talkFiles(w);
      if (tf) { this.load.json('talkmeta_' + w, tf.json); for (const [g, url] of Object.entries(tf.sheets)) this.load.image(`talk_${w}_${g}`, url); }
    }
    for (const k of Object.keys(SURFACES)) { const f = surfaceFile(k); if (f) this.load.image('tex_' + k, f); }
    for (const looks of Object.values(zombieLooks())) for (const l of looks) for (const a of ['walk', 'die']) l[a].forEach((f, i) => this.load.image(`zs_${l.id}_${a}_${i}`, ASSET_BASE + f));

    for (const [script, cs] of Object.entries(CUTSCENES)) {
      cs.panels.forEach((_, i) => {
        const m = panelMedia(script, i + 1);
        if (m.video) this.load.video('cs_' + m.id, m.video, false);
        else if (m.image) this.load.image('cs_' + m.id, m.image);
        if (m.voice) this.load.audio('vo_' + m.id, m.voice);
      });
    }
    this.load.once('complete', () => { bar.destroy(); txt.destroy(); });
  }

  create() {
    makeTextures(this);
    for (const w of SPEAKERS) registerTalkFrames(this, w);
    attachSounds(this.game);
    this.scene.start('Menu');
  }
}

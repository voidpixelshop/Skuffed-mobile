import Phaser from 'phaser';
import { loadSave } from '../systems/save.js';
import { initAudio, loop } from '../systems/sfx.js';
import { label, button } from '../systems/ui.js';
import { STORY_FILES } from '../data/map1.js';

export default class MenuScene extends Phaser.Scene {
  constructor() { super('Menu'); }

  create() {
    this.g = this.add.graphics();
    this.t = 0;
    this.build();
    this.scale.on('resize', this.build, this);
    loop('music_menu');
    this.input.once('pointerdown', () => { initAudio(); loop('music_menu'); });
    this.events.once('shutdown', () => { this.scale.off('resize', this.build, this); loop('music_menu', false); });
  }

  build() {
    if (this.ui) this.ui.forEach((o) => o.destroy());
    const W = this.scale.width, H = this.scale.height, s = loadSave();
    const cx = W / 2, small = H < 520;
    let y = H * (small ? 0.14 : 0.2);
    const title = label(this, cx, y, 'REANIMATED DEATH', Math.round(Math.min(64, W / 11)), '#9fe36b').setStroke('#1d2a14', 8);
    y += small ? 44 : 60;
    const sub = label(this, cx, y, 'MAP 1 · THE CORPORATE OFFICE', 18, '#e8efe8');
    y += 30;
    const stars = s.stars.map1 || 0;
    const stats = label(this, cx, y,
      `${'★'.repeat(stars)}${'☆'.repeat(3 - stars)}   ⚙ ${s.scrap} scrap   ✉ ${s.files.length}/${STORY_FILES.length} files${s.survivors.includes('priya') ? '   ♥ Priya rescued' : ''}`,
      14, '#ffd65a');
    y += small ? 50 : 70;
    const play = button(this, cx, y, 240, s.introSeen ? 'PLAY' : 'START', () => {
      initAudio();
      if (s.introSeen) this.scene.start('Game');
      else this.scene.start('Cutscene', { key: 'intro', next: 'Game' });
    });
    y += 70;
    const intro = button(this, cx, y, 240, 'WATCH INTRO', () => { initAudio(); this.scene.start('Cutscene', { key: 'intro', next: 'Menu' }); }, 'ghost');
    y += small ? 50 : 64;
    const help = label(this, cx, y, 'Mobile: left thumb moves, right thumb aims and fires.\nDesktop: WASD to move, mouse to aim, hold click or Space to shoot.', 12, '#7f8d7c', { fontStyle: 'normal' });
    this.ui = [title, sub, stats, play, intro, help];
  }

  update(_, dms) {
    this.t += dms / 1000;
    const W = this.scale.width, H = this.scale.height, g = this.g.clear();
    g.fillStyle(0x070a08).fillRect(0, 0, W, H);
    g.fillStyle(0x14281a, 0.6).fillCircle(W / 2, H * 0.45, Math.max(W, H) * 0.45);
    // drifting silhouettes of the horde at the bottom
    for (let i = 0; i < 14; i++) {
      const x = ((i * 137 + this.t * (14 + (i % 3) * 6)) % (W + 120)) - 60, y = H - 30 - (i % 4) * 14;
      const b = Math.sin(this.t * 3 + i) * 2;
      g.fillStyle(0x0d1a11).fillCircle(x, y - 34 + b, 10).fillEllipse(x, y, 30, 46);
      g.fillStyle(0xff3b2f, 0.6).fillCircle(x + 3, y - 35 + b, 1.5);
    }
  }
}

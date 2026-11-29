import Phaser from 'phaser';
import { label, button, showRewardedAd } from '../systems/ui.js';
import { updateSave } from '../systems/save.js';
import { sfx, music } from '../systems/sfx.js';

const fmt = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;

// Map Complete (after the outro) or You Died (over the paused game).
export default class ResultsScene extends Phaser.Scene {
  constructor() { super('Results'); }
  init(data) { this.d = data; }

  create() {
    this.cameras.main.fadeIn(200);
    if (this.d.mode !== 'dead') { music(null, 0.8); sfx('music_win'); }
    if (this.d.mode === 'dead') this.buildDead(); else this.buildWin();
  }

  backdrop(alpha) {
    const W = this.scale.width, H = this.scale.height;
    this.add.rectangle(0, 0, W, H, 0x050806, alpha).setOrigin(0).setInteractive();
  }

  buildDead() {
    const W = this.scale.width, H = this.scale.height, d = this.d, cx = W / 2;
    this.backdrop(0.82);
    let y = H * 0.24;
    label(this, cx, y, 'YOU DIED', Math.round(Math.min(60, W / 9)), '#e35b5b').setStroke('#2a1010', 8);
    y += 56;
    label(this, cx, y, `Zombies killed: ${d.kills}`, 16, '#c8d2c6');
    y += 26;
    label(this, cx, y, `Scrap collected: ${d.scrap}. Give up now and keep ${d.kept}.`, 15, '#ffd65a', { wordWrap: { width: W - 40 } });
    y += 64;
    const game = this.scene.get('Game');
    if (d.canRevive) {
      button(this, cx, y, 280, '▶ WATCH AD TO REVIVE', () => {
        showRewardedAd(this, () => { this.scene.stop(); game.revive(); });
      }, 'ad');
      y += 70;
    }
    button(this, cx, y, 280, `TAKE ${d.kept} SCRAP & RETRY`, () => {
      game.bankDeath();
      this.scene.stop('Hud'); this.scene.stop('Game');
      this.scene.start('Game');
    }, d.canRevive ? 'ghost' : 'primary');
    y += 70;
    button(this, cx, y, 280, 'MENU', () => {
      game.bankDeath();
      this.scene.stop('Hud'); this.scene.stop('Game');
      this.scene.start('Menu');
    }, 'ghost');
  }

  buildWin() {
    const W = this.scale.width, H = this.scale.height, d = this.d, cx = W / 2;
    this.add.rectangle(0, 0, W, H, 0x07100a).setOrigin(0);
    const small = H < 640;
    let y = H * (small ? 0.08 : 0.12);
    label(this, cx, y, 'MAP COMPLETE', Math.round(Math.min(54, W / 10)), '#9fe36b').setStroke('#1d2a14', 8);
    y += small ? 40 : 50;
    label(this, cx, y, 'The Corporate Office', 18);
    y += small ? 46 : 60;

    // stars pop in one by one
    const earnedStars = [true, d.hp50, d.underPar];
    const why = ['Map cleared', '50+ HP left', `Under ${fmt(d.par)}`];
    earnedStars.forEach((on, i) => {
      const x = cx + (i - 1) * 90;
      const st = label(this, x, y, '★', 54, on ? '#ffd65a' : '#3a443c').setScale(0);
      label(this, x, y + 38, why[i], 11, on ? '#e8efe8' : '#6c776c');
      this.tweens.add({ targets: st, scale: 1, duration: 320, delay: 300 + i * 260, ease: 'Back.Out', onStart: () => on && sfx('pickup') });
    });
    y += small ? 76 : 90;

    const rows = [
      ['Zombies killed', `${d.kills} · ${d.killScrap}`],
      ['Map clear bonus', `${d.bonus}`],
      ['Health bonus', `${d.hpLeft}`],
      ['Time', fmt(d.time)],
      ['Story files', `${d.files}/${d.filesTotal}`],
      ['Priya', d.rescued ? 'Rescued' : 'Left behind'],
    ];
    rows.forEach(([k, v], i) => {
      this.add.text(cx - 130, y + i * 22, k, { fontFamily: 'system-ui,sans-serif', fontSize: '15px', color: '#c8d2c6' }).setResolution(2);
      this.add.text(cx + 130, y + i * 22, v, { fontFamily: 'system-ui,sans-serif', fontSize: '15px', fontStyle: 'bold', color: '#ffd65a' }).setOrigin(1, 0).setResolution(2);
    });
    y += rows.length * 22 + (small ? 14 : 24);
    label(this, cx, y, 'Scrap earned', 14, '#c8d2c6');
    y += 34;
    this.tEarned = label(this, cx, y, String(d.earned), 46, '#ffd65a');
    y += small ? 50 : 62;

    let doubled = false;
    const ad = button(this, cx, y, 280, '▶ WATCH AD FOR 2x SCRAP', () => {
      if (doubled) return;
      ad.setEnabled(false);
      showRewardedAd(this, () => {
        doubled = true;
        updateSave((s) => { s.scrap += d.earned; });
        this.tEarned.setText(String(d.earned * 2));
        ad.setLabel('✔ 2x SCRAP CLAIMED');
        sfx('reward');
      });
    }, 'ad');
    y += 66;
    button(this, cx - 74, y, 140, 'PLAY AGAIN', () => this.scene.start('Game'), 'ghost');
    button(this, cx + 74, y, 140, 'MENU', () => this.scene.start('Menu'), 'ghost');
  }
}

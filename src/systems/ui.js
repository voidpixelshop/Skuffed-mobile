// Small UI helpers shared by the menu and results screens.
import { sfx } from './sfx.js';

export const FONT = 'system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
export const RES = () => Math.min(window.devicePixelRatio || 1, 2);

export function label(scene, x, y, text, size, color = '#e8efe8', style = {}) {
  return scene.add.text(x, y, text, { fontFamily: FONT, fontSize: size + 'px', fontStyle: 'bold', color, align: 'center', ...style })
    .setOrigin(0.5).setResolution(RES());
}

// A rounded button with a 3D lip. Returns a container with setLabel/setEnabled.
export function button(scene, x, y, w, text, onClick, look = 'primary') {
  const L = {
    primary: [0x9fe36b, 0x4c7a2c, '#0c130a'],
    ad:      [0xffcc33, 0xa07a10, '#1a1300'],
    ghost:   [0x2b3530, 0x141a17, '#d9e5d4'],
    danger:  [0xe35b5b, 0x7a2626, '#1a0505'],
  }[look];
  const h = 52;
  const c = scene.add.container(x, y);
  const g = scene.add.graphics();
  const t = scene.add.text(0, 0, text, { fontFamily: FONT, fontSize: '17px', fontStyle: 'bold', color: L[2] }).setOrigin(0.5).setResolution(RES());
  let enabled = true, pressed = false;
  const draw = () => {
    g.clear();
    const dy = pressed ? 2 : 0;
    g.fillStyle(L[1], enabled ? 1 : 0.5).fillRoundedRect(-w / 2, -h / 2 + 4, w, h, 12);
    g.fillStyle(L[0], enabled ? 1 : 0.5).fillRoundedRect(-w / 2, -h / 2 + dy, w, h, 12);
    t.setY(dy).setAlpha(enabled ? 1 : 0.6);
  };
  draw();
  c.add([g, t]);
  c.setSize(w, h + 4).setInteractive({ useHandCursor: true });
  c.on('pointerdown', () => { if (enabled) { pressed = true; draw(); } });
  c.on('pointerout', () => { pressed = false; draw(); });
  c.on('pointerup', () => { if (!enabled || !pressed) return; pressed = false; draw(); sfx('ui'); onClick(); });
  c.setLabel = (s) => { t.setText(s); return c; };
  c.setEnabled = (v) => { enabled = v; draw(); return c; };
  return c;
}

// Placeholder rewarded ad. Swap for the real SDK (e.g. AdMob rewarded) and
// call onReward from its reward callback.
export function showRewardedAd(scene, onReward) {
  if (typeof window.showRewardedAd === 'function') { window.showRewardedAd(onReward); return; }
  const W = scene.scale.width, H = scene.scale.height;
  const c = scene.add.container(0, 0).setDepth(100);
  const dim = scene.add.rectangle(0, 0, W, H, 0x000000, 0.85).setOrigin(0).setInteractive();
  const bw = Math.min(340, W * 0.86), bh = Math.min(bw * 1.33, H * 0.7);
  const box = scene.add.graphics();
  box.fillGradientStyle(0x3a2b66, 0x3a2b66, 0x0f4a5c, 0x0f4a5c, 1).fillRoundedRect(W / 2 - bw / 2, H / 2 - bh / 2, bw, bh, 16);
  const a = label(scene, W / 2, H / 2 - bh * 0.3, 'ADVERTISEMENT', 12, '#ccffdd');
  const b = label(scene, W / 2, H / 2 - bh * 0.12, 'Your ad here', 22);
  const n = label(scene, W / 2, H / 2 + bh * 0.08, '5', 56);
  const d = label(scene, W / 2, H / 2 + bh * 0.3, 'Reward in progress…', 12, '#ccffdd');
  c.add([dim, box, a, b, n, d]);
  let left = 5;
  scene.time.addEvent({ delay: 1000, repeat: 4, callback: () => {
    left--; n.setText(String(left));
    if (left <= 0) { c.destroy(); onReward(); }
  } });
}

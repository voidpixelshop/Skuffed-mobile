// Talking-face box (comm-screen style): the speaker's rendered portrait in a small framed square,
// with scanlines, a flicker when the line opens and a little bob while the line is being "spoken".
// Portrait textures are face_<WHO> (loaded in BootScene from portraits/<who>.png).
export function makeFaceBox(scene, depth = 0) {
  const img = scene.add.image(0, 0, '__DEFAULT').setVisible(false).setDepth(depth);
  const over = scene.add.graphics().setDepth(depth + 0.01);
  return {
    img, over,
    hide() { img.setVisible(false); over.clear(); },
    // g: background graphics; x,y top-left; s size; t seconds since the line started; talking: mouth moving
    // returns false when there is no portrait for this speaker (caller draws its own fallback)
    draw(g, who, x, y, s, col, a, t, talking) {
      over.clear();
      const key = 'face_' + who;
      if (!scene.textures.exists(key)) { img.setVisible(false); return false; }
      let al = a;
      if (t < 0.28) al *= (Math.floor(t * 40) % 3 === 0) ? 0.35 : 1;          // power-on flicker
      g.fillStyle(0x05080a, 0.9 * a).fillRect(x, y, s, s);
      g.fillStyle(col, 0.18 * a).fillRect(x, y, s, s);                       // tinted screen glow
      const bob = talking ? Math.abs(Math.sin(t * 18)) : 0;
      const src = scene.textures.get(key).getSourceImage();
      const k = (s - 4) / Math.max(src.width, src.height);
      img.setVisible(true).setTexture(key).setAlpha(al).setOrigin(0.5, 1)
        .setPosition(x + s / 2, y + s - 2 + bob * 1.5).setScale(k, k * (1 + bob * 0.02));
      for (let yy = y + 1; yy < y + s; yy += 3) over.fillStyle(0x000000, 0.13 * a).fillRect(x, yy, s, 1);   // scanlines
      over.lineStyle(2, col, 0.9 * a).strokeRect(x, y, s, s);
      over.fillStyle(col, 0.9 * a).fillRect(x, y, 6, 6).fillRect(x + s - 6, y + s - 6, 6, 6);          // corner ticks
      return true;
    },
  };
}

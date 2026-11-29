// Every sprite is drawn in code at boot and baked into a texture.
// Characters face right (angle 0); the game rotates them.

const ZLOOK = {
  walker: { r: 15, skin: 0x5f8f4e, dark: 0x3b5e30, shirt: 0x5e6878 },
  runner: { r: 13, skin: 0x9aa95a, dark: 0x5d6930, shirt: 0x7a5e5e },
  brute:  { r: 24, skin: 0x4e6e5a, dark: 0x2c4334, shirt: 0x5b4a3a },
};

export function makeTextures(scene) {
  const g = scene.make.graphics({ x: 0, y: 0, add: false });
  const bake = (key, w, h, draw) => { g.clear(); draw(g); g.generateTexture(key, w, h); };

  // zombies
  for (const [type, z] of Object.entries(ZLOOK)) {
    const r = z.r, S = r * 4, c = S / 2;
    bake('z_' + type, S, S, (g) => {
      g.fillStyle(0x000000, 0.3).fillEllipse(c + 3, c + 4, r * 2.1, r * 1.9);
      g.fillStyle(z.dark);
      g.fillRect(c + r * 0.1, c - r * 0.85, r * 1.45, r * 0.42);   // arms reaching forward
      g.fillRect(c + r * 0.1, c + r * 0.43, r * 1.45, r * 0.42);
      g.fillCircle(c + r * 1.55, c - r * 0.64, r * 0.24);
      g.fillCircle(c + r * 1.55, c + r * 0.64, r * 0.24);
      g.fillEllipse(c, c, r * 1.6, r * 2);                          // shoulders
      g.fillStyle(z.shirt).fillEllipse(c - 2, c, r * 1.2, r * 1.7); // torn office shirt
      g.fillStyle(0xc9c9c0).fillRect(c - r * 0.15, c - r * 0.1, r * 0.3, r * 0.2); // badge
      g.fillStyle(z.skin).fillCircle(c + r * 0.25, c, r * 0.55);   // head
      g.fillStyle(0xff3b2f).fillCircle(c + r * 0.55, c - r * 0.2, 2).fillCircle(c + r * 0.55, c + r * 0.2, 2);
    });
  }

  // Rook (normal + rapid-fire vest)
  for (const [key, vest] of [['player', 0x33598c], ['player_rapid', 0xd9862b]]) {
    bake(key, 96, 96, (g) => {
      const c = 48;
      g.fillStyle(0x000000, 0.35).fillEllipse(c + 3, c + 4, 34, 32);
      g.fillStyle(0x1d1f23).fillRect(c + 8, c + 2, 22, 7);          // gun
      g.fillStyle(0x3a3e46).fillRect(c + 8, c + 3, 10, 5);
      g.fillStyle(0xd7a77c).fillCircle(c + 14, c + 6, 4.5).fillCircle(c + 10, c - 6, 4.5);
      g.fillStyle(vest).fillEllipse(c, c, 24, 32);
      g.fillStyle(0x26324a).fillRect(c - 7, c - 10, 9, 20);
      g.fillStyle(0xe0b48a).fillCircle(c + 2, c, 8);
      g.fillStyle(0x3b2a1c).slice(c - 1, c, 8, Math.PI * 0.5, Math.PI * 1.5).fillPath();
    });
  }

  // Priya (IT tech, teal hoodie, lanyard)
  bake('priya', 64, 64, (g) => {
    const c = 32;
    g.fillStyle(0x000000, 0.3).fillEllipse(c + 3, c + 4, 30, 28);
    g.fillStyle(0x2a9d8f).fillEllipse(c, c, 22, 28);
    g.fillStyle(0xf2f2f2).fillRect(c - 2, c + 4, 6, 8);
    g.fillStyle(0xc68b59).fillCircle(c + 2, c, 7);
    g.fillStyle(0x1b1b1b).slice(c, c, 8, Math.PI * 0.45, Math.PI * 1.55).fillPath();
  });

  // particles + glow
  bake('px', 4, 4, (g) => g.fillStyle(0xffffff).fillRect(0, 0, 4, 4));
  bake('glow', 128, 128, (g) => {
    for (let i = 16; i >= 1; i--) g.fillStyle(0xffffff, 0.035).fillCircle(64, 64, i * 4);
  });

  // pickups (48x48, centred)
  bake('pk_keycard', 48, 48, (g) => {
    g.fillStyle(0xe8fbff).fillRoundedRect(8, 13, 32, 22, 4);
    g.fillStyle(0x20c4d8).fillRect(8, 19, 32, 5);
    g.fillStyle(0xf2c94c).fillRect(13, 27, 8, 6);
  });
  bake('pk_health', 48, 48, (g) => {
    g.fillStyle(0xf4f4f4).fillRoundedRect(9, 12, 30, 24, 4);
    g.fillStyle(0xe53935).fillRect(20.5, 15, 7, 18).fillRect(15, 20.5, 18, 7);
  });
  bake('pk_rapid', 48, 48, (g) => {
    g.fillStyle(0x2a2016).fillCircle(24, 24, 15);
    g.lineStyle(3, 0xffab2e).strokeCircle(24, 24, 15);
    g.fillStyle(0xffd34d).fillPoints([{ x: 27, y: 13 }, { x: 18, y: 26 }, { x: 24, y: 26 }, { x: 21, y: 35 }, { x: 31, y: 21 }, { x: 25, y: 21 }], true);
  });
  bake('pk_scatter', 48, 48, (g) => {
    g.fillStyle(0x5a3a22).fillRect(4, 20, 12, 9);
    g.fillStyle(0x2b2d33).fillRect(15, 19, 26, 10);
    g.fillStyle(0x4a4d55).fillRect(20, 28, 12, 4);
    g.fillStyle(0xc9a2ff).fillCircle(44, 18, 2).fillCircle(44, 24, 2).fillCircle(44, 30, 2);
  });
  bake('pk_file', 48, 48, (g) => {
    g.fillStyle(0xd9c58a).fillRect(10, 12, 28, 26);
    g.fillStyle(0xc4ae6e).fillRect(10, 9, 12, 5);
    g.fillStyle(0xfdfbf3).fillRect(13, 15, 22, 20);
    g.fillStyle(0x8a8f99).fillRect(16, 19, 16, 2).fillRect(16, 24, 12, 2).fillRect(16, 29, 14, 2);
    g.fillStyle(0xc0392b).fillRect(28, 32, 7, 4);
  });
  g.destroy();
}

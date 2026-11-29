// Shared input state. The HUD scene writes it (touch sticks, mouse),
// the game scene reads it alongside the keyboard.
export const STICK_R = 62;

const stick = () => ({ id: null, ox: 0, oy: 0, dx: 0, dy: 0, mag: 0 });
export const input = {
  isTouch: false,
  left: stick(),
  right: stick(),
  mouse: { x: 0, y: 0, down: false, active: false },
  locked: false, // true while a popup (story file) is open
};

export function moveStick(s, x, y) {
  let dx = x - s.ox, dy = y - s.oy;
  const d = Math.hypot(dx, dy);
  if (d > STICK_R) { s.ox = x - (dx / d) * STICK_R; s.oy = y - (dy / d) * STICK_R; dx = x - s.ox; dy = y - s.oy; }
  const dd = Math.hypot(dx, dy) || 1, m = Math.min(1, dd / STICK_R);
  s.mag = m; s.dx = (dx / dd) * m; s.dy = (dy / dd) * m;
}

export function releaseAll() {
  for (const s of [input.left, input.right]) { s.id = null; s.dx = s.dy = s.mag = 0; }
  input.mouse.down = false;
}

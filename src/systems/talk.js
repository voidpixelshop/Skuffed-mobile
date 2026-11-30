// Lip sync + gestures for the talking-face box.
// The mouth follows the line's letters at SPEAK_CPS (slower than the caption typing, so it reads as
// speech rather than flicker). Gestures come from the line's `gesture` tag, else a guess from its words.

export const SPEAK_CPS = 15;
export const GESTURES = ['idle', 'talk', 'nod', 'shake', 'shrug', 'point', 'angry'];

// mouth shape for the letter being "spoken" (shapes rendered by tools/blender/render_talker.py)
const MOUTH = {};
for (const c of 'a') MOUTH[c] = 'open';
for (const c of 'hkgqr') MOUTH[c] = 'open';
for (const c of 'eiy') MOUTH[c] = 'wide';
for (const c of 'ouw') MOUTH[c] = 'round';
for (const c of 'fvsztdcjxln') MOUTH[c] = 'teeth';
for (const c of 'mbp') MOUTH[c] = 'press';

export function mouthAt(text, t) {
  const i = Math.floor(t * SPEAK_CPS);
  if (i >= text.length) return null;                  // finished speaking
  const c = text[i].toLowerCase();
  if (MOUTH[c]) return MOUTH[c];
  return null;                                        // space / punctuation: mouth at rest
}

export const speakTime = (text) => text.length / SPEAK_CPS;

// a gesture for an untagged line
export function guessGesture(text) {
  const s = text.toLowerCase();
  if (/\b(no|not|isn't|won't|can't|don't|never|nobody)\b/.test(s)) return 'shake';
  if (/\b(yes|yeah|ok|okay|got it|right)\b/.test(s)) return 'nod';
  if (/\?$/.test(s.trim())) return 'shrug';
  if (/\b(get to|go|move|there|this way|west|east|north|south|that's your)\b/.test(s)) return 'point';
  if (/!/.test(s)) return 'angry';
  return 'talk';
}

export const gestureOf = (line) => (line.gesture && GESTURES.includes(line.gesture) ? line.gesture : guessGesture(line.text || ''));

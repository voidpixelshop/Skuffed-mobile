# Reanimated Death

Mobile twin-stick zombie shooter built with [Phaser 3](https://phaser.io) and Vite.

## Run it

```bash
npm install
npm run dev      # local server with hot reload (add --host to test on a phone on the same Wi-Fi)
npm run build    # writes one self-contained file: dist/index.html
```

`dist/index.html` has the whole game (and Phaser) inlined, so it opens straight from disk.

## Controls

- Mobile: left thumb moves, right thumb aims and fires automatically.
- Desktop: WASD or arrows to move, mouse to aim, hold click or Space to fire.

## Layout

| Path | What it holds |
| --- | --- |
| `src/data/map1.js` | Map 1 layout, spawns, pickups, story files, radio lines and cutscene scripts |
| `src/systems/balance.js` | Weapons, zombie stats and economy numbers from the design plan |
| `src/scenes/GameScene.js` | World, combat, zombies, Priya, terminal hack, death/revive |
| `src/scenes/HudScene.js` | Touch sticks, HUD, minimap, objective arrow, radio barks, file reader |
| `src/scenes/CutsceneScene.js` | Motion-comic player and the code-drawn panels |
| `src/scenes/MenuScene.js`, `ResultsScene.js` | Menu, Map Complete (stars, 2x scrap ad), You Died (revive ad) |
| `src/systems/ui.js` | Buttons and the placeholder rewarded ad (`window.showRewardedAd` hook) |
| `legacy/prototype-v1.html` | The original single-file canvas prototype |

All art is drawn in code at boot (`src/systems/textures.js`); there are no asset files yet.

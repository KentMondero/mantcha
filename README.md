# MantCHA

A top-down study-desk typing game built with **Python** and **Pygame**. Type the word on each ant to squish it before the swarm reaches your matcha. Graphics and audio are procedural: no image or sound files are needed.

## Game Modes
- **Story Mode (20 levels + ending):** A visual-novel intro opens the run. Each level has an ant quota, then a **Giant Boss Ant** with a **countdown timer**. Beat the boss to earn Matcha Coins and open the **Upgrade Shop**. Beating the Level 20 Final Boss (the Queen Ant) plays the **Victory cutscene**, then the **End Credits** with your final stats.
- **Endless Mode:** The classic infinite survival mode, with a boss every 5th wave. Chase score and WPM.

## Ants
| Ant | Notes |
|---|---|
| Worker | Basic marcher |
| Scout | Faster (from level 2) |
| Tank | 2 HP: type 2 words (from level 3) |
| Exploding | Glowing fuse. Squishing it blasts every nearby ant, with chain bonus points. Exploders caught in the blast also explode. |
| Thief | Fast mini-ant that arrives in pairs (Story level 8+, Endless wave 6+). Steals 3 coins if it reaches the mug. |
| Boss | Type the paragraph on the monitor. Each gold keyword deals 1 HP. It has several HP bars and marches in step with its timer. |

## Typing Skills (F1 / F2 / F3)
| Key | Skill | Effect | Unlocks |
|---|---|---|---|
| F1 | Matcha Splash | Slows all ants by 50% for 5s. It also slows the boss timer. | Level 1 |
| F2 | Espresso Shot | Squishes the ant closest to the mug. On a boss it deals 1 HP and the cooldown doubles. | Level 3 |
| F3 | Sugar Shield | Blocks the next mug breach within 8s | Level 5 |

Cooldown gauges are drawn on the F1 to F3 keycaps of the desk keyboard.

## Upgrade Shop (between Story levels 1 to 19)
Matcha Refill (+1 life), Bigger Cup (+1 max life), Skill Cooldown (-12% per tier), Blast Radius (+25px and +1 coin per blast kill), Boss Timer Boost (+5s per tier), Coin & Score Multiplier (+0.2x per tier).

## Streak Pop-ups
You get a banner every 5 streak: 5, 10 (ON FIRE), 15 (UNSTOPPABLE), 20 (MATCHA MASTER), and 25+ (GODLIKE). Banners show over the keyboard, so the word pills stay readable.

## Settings (saved to `mantcha_settings.json`)
- Word category: Networking, UI/UX, Graphic Design, Programming, Database (Query), Computer (General)
- SFX and BGM mute (separate toggles)
- HUD toggles: ACC/WPM display, streak pop-ups, screen shake

High scores are saved per category and per mode in `highscore.json`.

## Controls
- **Menu:** `←/→` or `1`/`2` picks the mode, `ENTER` starts, `S` opens Settings, `M` mutes.
- **Cutscenes:** `ENTER`/`SPACE`/click shows the rest of the line or goes to the next one. `ESC` or `[SKIP]` skips the cutscene.
- **Gameplay:** type letters (`BACKSPACE` deletes, `ENTER` submits). `F1` to `F3` use skills, `ESC` pauses, `CTRL+M` toggles audio.
- **Shop:** `1` to `6` buys, `↑/↓ + ENTER` selects, `SPACE` goes to the next level.
- **Game Over (Story):** `ENTER`/`R` retries the level from its checkpoint, `N` starts a new run, `Q` returns to the menu.
- **Credits:** `ENTER`/`ESC` returns to the menu.

To put your name in the credits, set `CREDITS_AUTHOR` in `settings.py`.

## Setup & Run
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Tests
```bash
python -m unittest test_antswarm -v
```
The tests run headless, using SDL dummy video and audio drivers.

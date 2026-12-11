# MantCHA

A top-down study-desk typing game built with **Python** and **Pygame**. Type the word on each ant to squish it before the swarm reaches your matcha. Graphics and audio are procedural: no image or sound files are needed.

## Game Modes
- **Story Mode (20 levels + ending):** A visual-novel intro opens the run. Each level has an ant quota, then a **Giant Boss Ant** with a **countdown timer**. Beat the boss to earn Matcha Coins and open the **Upgrade Shop**. Beating the Level 20 Final Boss (the Queen Ant) plays the **Victory cutscene**, then the **End Credits** with your final stats.
- **Endless Mode:** Seamless infinite survival with no wave pop-ups or level-clear screens. Waves roll over quietly (watch the `WAVE` number on the Notepad) while speed and spawn rate keep climbing. A boss arrives every 5th wave.

## First Run, Mouse & Touch
- **How to Play:** shown automatically before your very first run, then never again (`has_seen_tutorial` in `settings_config.json`). You can reopen it any time from the Main Menu or the Pause screen.
- **Everything is clickable/tappable:** menu modes, Start, How to Play, Settings, category cards, theme swatches, toggles, pause buttons, shop rows, Retry / Switch Bank / Main Menu. Buttons highlight on hover.
- **88-key TKL keyboard:** the function row with PRT/SCR/PAU, the full number row, QWERTY, the nav cluster (INS/HOME/PGUP/DEL/END/PGDN) and inverted-T arrows. During play, clicking or tapping `A–Z`, `0–9`, `BKSP`, `ENTER`, `SPACE`, `.`, `F1–F3` or `ESC` does exactly what the physical key does. Keycaps animate only during gameplay.
- **Strict mistypes:** a wrong letter wipes the word you were typing back to empty, resets your streak, flashes the keys crimson and plays the error thud.
- **Keyboard themes** (Settings): Classic, Matcha Latte, Midnight Carbon, Retro Cyber, Sakura Desk, with a live preview.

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

## Settings (saved to `settings_config.json`; an old `mantcha_settings.json` is migrated automatically)
- Word category: Networking, UI/UX, Graphic Design, Programming, Database (Query), Computer (General)
- SFX and BGM mute (separate toggles)
- HUD toggles: ACC/WPM display, streak pop-ups, screen shake
- Keyboard color theme
- Display: windowed or fullscreen (`fullscreen` in `settings_config.json`)

High scores are saved per category and per mode in `highscore.json`.

## Controls
- **Menu:** PLAY (`ENTER`/`SPACE`) opens Mode Select, `H` opens How to Play, `S` opens Settings, `M` mutes.
- **Mode Select:** `←/→` or `1`/`2` picks Story or Endless, `ENTER`/`SPACE` or START launches, `ESC` or BACK returns to the menu.
- **Display (any screen):** `F11` or `Alt+Enter` toggles fullscreen. The window can also be resized freely; the game keeps its 3:2 shape with black bars, and clicks/taps stay accurate.
- **Settings:** `1–6` picks the word bank, `T` cycles keyboard themes, `↑/↓` + `ENTER` toggles, `ESC` saves and goes back.
- **Cutscenes:** `ENTER`/`SPACE`/click shows the rest of the line or goes to the next one. `ESC` or `[SKIP]` skips the cutscene.
- **Gameplay:** type letters (`BACKSPACE` deletes, `ENTER` submits). `F1` to `F3` use skills, `ESC` pauses, `CTRL+M` toggles audio.
- **Shop:** `1` to `6` buys, `↑/↓ + ENTER` selects, `SPACE` goes to the next level.
- **Pause:** `ESC` resumes, `R` retries, `H` opens How to Play, `S` opens Settings, `Q` quits to the menu.
- **Game Over:** `SPACE` retries (in Story it restarts the current level from its checkpoint), `B` switches the word bank, `N` starts a new Story run, `Q`/`ESC` returns to the menu.
- **Credits:** `SPACE` starts a new Story run, `B` switches the word bank, `ENTER`/`ESC` returns to the menu.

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
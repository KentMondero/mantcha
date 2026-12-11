import pygame

# Window & Timing
WIDTH = 960
HEIGHT = 640
FPS = 60
TITLE = "MantCHA"
CREDITS_AUTHOR = "Mondero, Kent Benedict M."   # Developer / Author shown in End Credits
HIGHSCORE_FILE = "highscore.json"
SETTINGS_FILE = "settings_config.json"
LEGACY_SETTINGS_FILE = "mantcha_settings.json"  # migrated on first load
ASSETS_SFX_DIR = "assets/sfx"

# Gameplay Constants
STARTING_LIVES = 5
MUG_CENTER = (865, 118)
MUG_RADIUS = 56
ANT_BREACH_X = 805
SPAWN_X = -65
PLAYFIELD_Y_RANGE = (192, 315)
BOSS_INTERVAL = 5          # Endless Mode: boss every 5th wave
BOSS_Y = 290.0
BOSS_START_X = 50.0

# Game Modes
MODE_STORY = "STORY"
MODE_ENDLESS = "ENDLESS"
MODE_LABELS = {MODE_STORY: "Story Mode", MODE_ENDLESS: "Endless Mode"}
STORY_LEVELS = 20
BOSS_HP_PER_BAR = 3

# Boss Countdown Timer (seconds = chars / cps + slack + upgrade bonus)
BOSS_TIMER_SLACK = 10.0
BOSS_TIMER_BASE_CPS = 2.4
BOSS_TIMER_CPS_PER_LEVEL = 0.07
BOSS_TIMER_UPGRADE_SECS = 5.0
BOSS_SHIELD_GRACE = 6.0

# Active Typing Skills (F1 / F2 / F3)
SKILLS = [
    {"key": "splash", "name": "MATCHA SPLASH", "short": "SPLASH", "desc": "Slow all ants 50% for 5s",
     "cooldown": 18.0, "unlock": 1, "color": (108, 158, 72)},
    {"key": "espresso", "name": "ESPRESSO SHOT", "short": "ESPRESSO", "desc": "Squish ant closest to mug",
     "cooldown": 12.0, "unlock": 3, "color": (122, 76, 46)},
    {"key": "shield", "name": "SUGAR SHIELD", "short": "SHIELD", "desc": "Block next breach for 8s",
     "cooldown": 24.0, "unlock": 5, "color": (90, 168, 214)},
]
SLOW_DURATION = 5.0
SLOW_FACTOR = 0.5
SHIELD_DURATION = 8.0
COOLDOWN_REDUCTION_PER_TIER = 0.12

# Exploding Ant AoE
BLAST_BASE_RADIUS = 110.0
BLAST_RADIUS_PER_TIER = 25.0
BLAST_CHAIN_BONUS = 75

# Upgrade Shop (Story levels 1-19). costs[i] = price of tier i+1
SHOP_ITEMS = [
    {"key": "refill", "name": "Matcha Refill", "desc": "Heal +1 life", "costs": [15], "consumable": True},
    {"key": "max_lives", "name": "Bigger Cup", "desc": "+1 max life (and heal 1)", "costs": [40, 70, 110]},
    {"key": "cooldown", "name": "Skill Cooldown", "desc": "-12% F1-F3 recharge / tier", "costs": [30, 50, 80, 120]},
    {"key": "blast", "name": "Blast Radius", "desc": "+25px AoE, +1 coin per blast kill", "costs": [25, 45, 70, 100]},
    {"key": "boss_time", "name": "Boss Timer Boost", "desc": "+5s boss countdown / tier", "costs": [30, 55, 85, 120]},
    {"key": "multiplier", "name": "Coin & Score Mult", "desc": "+0.2x base gain / tier", "costs": [40, 70, 110, 160, 220]},
]

# Streak milestone pop-ups (every 5 streak)
STREAK_STEP = 5
STREAK_LABELS = {5: "5 STREAK!", 10: "10 STREAK! ON FIRE!", 15: "15 STREAK! UNSTOPPABLE!",
                 20: "20 STREAK! MATCHA MASTER!"}
STREAK_POPUP_DURATION = 1.6
STREAK_POPUP_Y = 432

# Default persisted user settings
DEFAULT_SETTINGS = {
    "category": "NETWORKING",
    "mode": MODE_STORY,
    "sfx_muted": False,
    "bgm_muted": False,
    "show_metrics": True,
    "streak_popups": True,
    "screen_shake": True,
    "keyboard_theme": "classic",
    "fullscreen": False,
    "has_seen_tutorial": False,
}

# Six Curated Tech & IT Categories
CATEGORIES = [
    "NETWORKING",
    "UI_UX",
    "GRAPHIC_DESIGN",
    "PROGRAMMING",
    "DATABASE",
    "COMPUTER",
]

CATEGORY_LABELS = {
    "NETWORKING": "Networking",
    "UI_UX": "UI/UX",
    "GRAPHIC_DESIGN": "Graphic Design",
    "PROGRAMMING": "Programming",
    "DATABASE": "Database (Query)",
    "COMPUTER": "Computer (General)",
}

CATEGORY_COLORS = {
    "NETWORKING": (42, 134, 168),
    "UI_UX": (156, 82, 168),
    "GRAPHIC_DESIGN": (214, 96, 78),
    "PROGRAMMING": (46, 154, 108),
    "DATABASE": (204, 132, 38),
    "COMPUTER": (84, 104, 148),
}

# Color Palette - Top-Down Wooden Desk
DESK_BASE = (145, 98, 56)
DESK_GRAIN_DARK = (126, 82, 43)
DESK_GRAIN_LIGHT = (162, 113, 68)
DESK_SHADOW = (96, 60, 30)

# Notepad (Top-Left)
NOTEPAD_PAPER = (252, 243, 176)
NOTEPAD_HEADER = (212, 86, 68)
NOTEPAD_LINE = (176, 204, 224)
NOTEPAD_MARGIN = (228, 128, 128)
INK_DARK = (38, 36, 44)
INK_MUTED = (95, 92, 102)

# Boss Mini-Monitor (Top-Center between Notepad and Matcha Mug)
BOSS_SCREEN_RECT = (298, 14, 494, 158)
MONITOR_BEZEL = (46, 48, 56)
MONITOR_BEZEL_EDGE = (28, 30, 36)
MONITOR_CRT_BG = (22, 34, 28)
MONITOR_TEXT_UNTYPED = (188, 212, 196)
MONITOR_TEXT_TYPED = (102, 238, 142)
MONITOR_KEYWORD = (255, 214, 78)
MONITOR_KEYWORD_DONE = (94, 255, 178)

# Matcha Latte Mug (Top-Right)
MUG_CERAMIC = (245, 242, 235)
MUG_RIM = (255, 254, 250)
MUG_INTERIOR = (220, 214, 202)
MATCHA_BASE = (108, 158, 72)
MATCHA_DEEP = (82, 128, 54)
MATCHA_SWIRL = (146, 192, 104)
MATCHA_FOAM = (226, 240, 204)

# Mechanical Keyboard
KB_CHASSIS = (48, 50, 58)
KB_CHASSIS_EDGE = (30, 32, 38)
KEY_FACE = (232, 228, 216)
KEY_BEVEL = (176, 170, 156)
KEY_MOD_FACE = (196, 192, 182)
KEY_MOD_BEVEL = (142, 138, 128)
KEY_ACTIVE_FACE = (255, 212, 82)
KEY_ACTIVE_BEVEL = (204, 152, 32)
KEY_VALID_FACE = (118, 224, 142)
KEY_INVALID_FACE = (238, 104, 104)
KEY_TEXT = (42, 44, 52)

# Feedback & UI Overlays
INPUT_VALID = (58, 178, 92)
INPUT_INVALID = (212, 68, 68)
OVERLAY_DIM = (22, 18, 15, 198)
PANEL_BG = (250, 245, 232)
ACCENT_AMBER = (226, 148, 42)
ACCENT_TEAL = (44, 142, 148)
BOSS_CRIMSON = (198, 54, 54)

# VN Cutscene palette
VN_BOX_BG = (252, 248, 236)
VN_BOX_EDGE = (44, 72, 140)
UNIFORM_BLUE = (38, 78, 158)
UNIFORM_BLUE_DARK = (26, 54, 116)
UNIFORM_COLLAR = (246, 246, 250)
SKIN = (238, 196, 160)
SKIN_SHADE = (214, 168, 132)
HAIR = (34, 26, 24)
COIN_GOLD = (240, 190, 58)

# Global ant walking-speed multiplier (1.0 = original pace). Lower = slower, calmer ants.
# The Giant Boss is excluded: its position is driven by the boss countdown timer.
ANT_SPEED_SCALE = 0.6

# Ant Archetypes
ANT_TYPES = {
    "worker": {
        "scale": 1.0,
        "speed": 43.0,
        "points": 100,
        "hp": 1,
        "coins": 1,
        "body_color": (44, 28, 22),
        "accent_color": (78, 48, 36),
    },
    "scout": {
        "scale": 0.80,
        "speed": 66.0,
        "points": 150,
        "hp": 1,
        "coins": 1,
        "body_color": (132, 44, 28),
        "accent_color": (182, 68, 42),
    },
    "tank": {
        "scale": 1.38,
        "speed": 29.0,
        "points": 260,
        "hp": 2,
        "coins": 2,
        "body_color": (28, 26, 36),
        "accent_color": (74, 70, 96),
    },
    "exploder": {
        "scale": 1.12,
        "speed": 38.0,
        "points": 180,
        "hp": 1,
        "coins": 2,
        "body_color": (58, 34, 20),
        "accent_color": (255, 128, 28),
    },
    "thief": {
        "scale": 0.62,
        "speed": 90.0,
        "points": 120,
        "hp": 1,
        "coins": 1,
        "body_color": (64, 36, 92),
        "accent_color": (128, 86, 176),
    },
    "boss": {
        "scale": 2.35,
        "speed": 14.5,
        "points": 1200,
        "hp": 3,
        "coins": 10,
        "body_color": (72, 18, 24),
        "accent_color": (156, 36, 48),
    },
}

# ----------------------------------------------------------------------
# 88-Key Tenkeyless (TKL) Mechanical Keyboard
# Each key: (key_id, label, pygame_code | None, x_units, row, width_units, char)
#   x_units / width_units sit on an 18.5u grid (15u main block + 0.5u gap + 3u nav cluster)
#   row 0 = function row, rows 1-5 = main block; `char` = what a click types (None = no text)
# ----------------------------------------------------------------------
KB_RECT = (20, 344, 920, 274)
KB_GRID_UNITS = 18.5
KB_NAV_X = 15.5


def _build_tkl_layout() -> list[tuple]:
    keys: list[tuple] = []

    def row(r: int, items: list[tuple], x0: float = 0.0):
        x = x0
        for item in items:
            kid, label, code, w = item[:4]
            ch = item[4] if len(item) > 4 else None
            if kid is None:  # spacer
                x += w
                continue
            keys.append((kid, label, code, x, r, w, ch))
            x += w

    # Row 0: ESC + F1-F12 (F1-F3 widened for skill labels) + PRT / SCR / PAU
    row(0, [
        ("ESC", "ESC", pygame.K_ESCAPE, 1.0), (None, "", None, 0.25),
        ("F1", "F1", pygame.K_F1, 1.25), ("F2", "F2", pygame.K_F2, 1.25), ("F3", "F3", pygame.K_F3, 1.25),
        ("F4", "F4", pygame.K_F4, 1.0), (None, "", None, 0.5),
        ("F5", "F5", pygame.K_F5, 1.0), ("F6", "F6", pygame.K_F6, 1.0), ("F7", "F7", pygame.K_F7, 1.0),
        ("F8", "F8", pygame.K_F8, 1.0), (None, "", None, 0.5),
        ("F9", "F9", pygame.K_F9, 1.0), ("F10", "F10", pygame.K_F10, 1.0), ("F11", "F11", pygame.K_F11, 1.0),
        ("F12", "F12", pygame.K_F12, 1.0),
    ])
    row(0, [("PRT", "PRT", pygame.K_PRINTSCREEN, 1.0), ("SCR", "SCR", pygame.K_SCROLLLOCK, 1.0),
            ("PAU", "PAU", pygame.K_PAUSE, 1.0)], KB_NAV_X)

    # Row 1: number row + INS / HOME / PGUP
    nums = [(d, d, getattr(pygame, f"K_{d}"), 1.0, d) for d in "1234567890"]
    row(1, [("GRAVE", "~", pygame.K_BACKQUOTE, 1.0)] + nums + [
        ("MINUS", "-", pygame.K_MINUS, 1.0), ("EQUALS", "=", pygame.K_EQUALS, 1.0),
        ("BKSP", "BKSP", pygame.K_BACKSPACE, 2.0),
    ])
    row(1, [("INS", "INS", pygame.K_INSERT, 1.0), ("HOME", "HOME", pygame.K_HOME, 1.0),
            ("PGUP", "PGUP", pygame.K_PAGEUP, 1.0)], KB_NAV_X)

    def letters(chars):
        return [(c, c, getattr(pygame, f"K_{c.lower()}"), 1.0, c) for c in chars]

    # Row 2: QWERTY + DEL / END / PGDN
    row(2, [("TAB", "TAB", pygame.K_TAB, 1.5)] + letters("QWERTYUIOP") + [
        ("LBRACKET", "[", pygame.K_LEFTBRACKET, 1.0), ("RBRACKET", "]", pygame.K_RIGHTBRACKET, 1.0),
        ("BACKSLASH", "\\", pygame.K_BACKSLASH, 1.5),
    ])
    row(2, [("DEL", "DEL", pygame.K_DELETE, 1.0), ("END", "END", pygame.K_END, 1.0),
            ("PGDN", "PGDN", pygame.K_PAGEDOWN, 1.0)], KB_NAV_X)

    # Row 3: ASDF
    row(3, [("CAPS", "CAPS", pygame.K_CAPSLOCK, 1.75)] + letters("ASDFGHJKL") + [
        ("SEMICOLON", ";", pygame.K_SEMICOLON, 1.0), ("QUOTE", "'", pygame.K_QUOTE, 1.0),
        ("ENTER", "ENTER", pygame.K_RETURN, 2.25),
    ])

    # Row 4: ZXCV + arrow UP (inverted-T top)
    row(4, [("LSHIFT", "SHIFT", pygame.K_LSHIFT, 2.25)] + letters("ZXCVBNM") + [
        ("COMMA", ",", pygame.K_COMMA, 1.0), ("PERIOD", ".", pygame.K_PERIOD, 1.0, "."),
        ("SLASH", "/", pygame.K_SLASH, 1.0), ("RSHIFT", "SHIFT", pygame.K_RSHIFT, 2.75),
    ])
    row(4, [("UP", "UP", pygame.K_UP, 1.0)], KB_NAV_X + 1.0)

    # Row 5: modifiers + spacebar + LEFT / DOWN / RIGHT
    row(5, [
        ("LCTRL", "CTRL", pygame.K_LCTRL, 1.25), ("LWIN", "WIN", pygame.K_LGUI, 1.25),
        ("LALT", "ALT", pygame.K_LALT, 1.25), ("SPACE", "SPACE", pygame.K_SPACE, 6.0, " "),
        ("RALT", "ALT", pygame.K_RALT, 1.0), ("FN", "FN", None, 1.0),
        ("RWIN", "WIN", pygame.K_RGUI, 1.0), ("MENU", "MENU", pygame.K_MENU, 1.0),
        ("RCTRL", "CTRL", pygame.K_RCTRL, 1.25),
    ])
    row(5, [("LEFT", "LEFT", pygame.K_LEFT, 1.0), ("DOWN", "DOWN", pygame.K_DOWN, 1.0),
            ("RIGHT", "RIGHT", pygame.K_RIGHT, 1.0)], KB_NAV_X)
    return keys


KEYBOARD_TKL = _build_tkl_layout()  # 88 keys

# ----------------------------------------------------------------------
# Keyboard color themes (frame + keycaps). Amber press / emerald kill / crimson error stay universal.
# ----------------------------------------------------------------------
KEYBOARD_THEMES = {
    "classic": {
        "name": "Classic", "frame": (214, 130, 56), "frame_edge": (150, 84, 30),
        "key": (245, 238, 220), "key_bevel": (196, 182, 150), "mod": (230, 214, 182), "mod_bevel": (178, 156, 116),
        "legend": (60, 44, 30),
    },
    "matcha_latte": {
        "name": "Matcha Latte", "frame": (74, 124, 89), "frame_edge": (48, 86, 60),
        "key": (232, 245, 233), "key_bevel": (164, 196, 168), "mod": (200, 230, 201), "mod_bevel": (130, 172, 134),
        "legend": (34, 64, 42),
    },
    "midnight_carbon": {
        "name": "Midnight Carbon", "frame": (30, 41, 59), "frame_edge": (15, 23, 42),
        "key": (51, 65, 85), "key_bevel": (24, 32, 46), "mod": (71, 85, 105), "mod_bevel": (36, 46, 62),
        "legend": (226, 232, 240),
    },
    "retro_cyber": {
        "name": "Retro Cyber", "frame": (30, 27, 75), "frame_edge": (16, 14, 46),
        "key": (224, 231, 255), "key_bevel": (150, 156, 210), "mod": (167, 243, 208), "mod_bevel": (92, 178, 140),
        "legend": (49, 46, 129),
    },
    "sakura_desk": {
        "name": "Sakura Desk", "frame": (190, 24, 93), "frame_edge": (157, 78, 221),
        "key": (253, 242, 248), "key_bevel": (226, 176, 202), "mod": (251, 207, 232), "mod_bevel": (214, 140, 180),
        "legend": (131, 24, 67),
    },
}
KEYBOARD_THEME_ORDER = ["classic", "matcha_latte", "midnight_carbon", "retro_cyber", "sakura_desk"]
DEFAULT_KEYBOARD_THEME = "classic"
LEGACY_THEME_KEYS = {"matcha_classic": "classic"}  # pre-rename saves
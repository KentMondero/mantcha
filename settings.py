import pygame

# Window & Timing
WIDTH = 960
HEIGHT = 640
FPS = 60
TITLE = "MantCHA"
CREDITS_AUTHOR = "MantCHA Developer"   # <- put your name / team here for the End Credits
HIGHSCORE_FILE = "highscore.json"
SETTINGS_FILE = "mantcha_settings.json"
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

# Retro Mechanical Keyboard Layout
KEYBOARD_ROWS = [
    [
        ("ESC", pygame.K_ESCAPE, 1.1),
        ("F1", pygame.K_F1, 1.75), ("F2", pygame.K_F2, 1.75), ("F3", pygame.K_F3, 1.75),
        ("F4", None, 1.0), ("F5", None, 1.0), ("F6", None, 1.0), ("F7", None, 1.0),
        ("F8", None, 1.0), ("F9", None, 1.0), ("F10", None, 1.0), ("F11", None, 1.0),
        ("F12", None, 1.1),
    ],
    [
        ("TAB", pygame.K_TAB, 1.4),
        ("Q", pygame.K_q, 1.0), ("W", pygame.K_w, 1.0), ("E", pygame.K_e, 1.0),
        ("R", pygame.K_r, 1.0), ("T", pygame.K_t, 1.0), ("Y", pygame.K_y, 1.0),
        ("U", pygame.K_u, 1.0), ("I", pygame.K_i, 1.0), ("O", pygame.K_o, 1.0),
        ("P", pygame.K_p, 1.0),
        ("BACKSP", pygame.K_BACKSPACE, 1.8),
    ],
    [
        ("CAPS", pygame.K_CAPSLOCK, 1.7),
        ("A", pygame.K_a, 1.0), ("S", pygame.K_s, 1.0), ("D", pygame.K_d, 1.0),
        ("F", pygame.K_f, 1.0), ("G", pygame.K_g, 1.0), ("H", pygame.K_h, 1.0),
        ("J", pygame.K_j, 1.0), ("K", pygame.K_k, 1.0), ("L", pygame.K_l, 1.0),
        ("ENTER", pygame.K_RETURN, 2.5),
    ],
    [
        ("SHIFT", pygame.K_LSHIFT, 2.2),
        ("Z", pygame.K_z, 1.0), ("X", pygame.K_x, 1.0), ("C", pygame.K_c, 1.0),
        ("V", pygame.K_v, 1.0), ("B", pygame.K_b, 1.0), ("N", pygame.K_n, 1.0),
        ("M", pygame.K_m, 1.0),
        ("SHIFT", pygame.K_RSHIFT, 2.2),
    ],
    [
        ("CTRL", pygame.K_LCTRL, 1.4),
        ("ALT", pygame.K_LALT, 1.3),
        ("SPACE", pygame.K_SPACE, 6.8),
        ("ALT", pygame.K_RALT, 1.3),
        ("CTRL", pygame.K_RCTRL, 1.4),
    ],
]
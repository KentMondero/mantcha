import math
import random
import sys
import pygame
import settings as S
from audio import SoundManager
from entities import (
    Ant,
    BossTerminalScreen,
    DeskBackground,
    MatchaMug,
    MechanicalKeyboard,
    NotepadHUD,
    StudentPortrait,
    draw_keyboard_preview,
)
from managers import DialogueSequence, GameManager, HighScoreManager, SettingsStore


def wrap_text(font: pygame.font.Font, text: str, max_w: int) -> list[str]:
    words = text.split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if font.size(trial)[0] <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


class AntSwarmGame:
    """Main controller for MantCHA."""

    STATE_MENU = "MENU"
    STATE_SETTINGS = "SETTINGS"
    STATE_INTRO = "INTRO"
    STATE_PLAYING = "PLAYING"
    STATE_HOW_TO_PLAY = "HOW_TO_PLAY"
    STATE_MODE_SELECT = "MODE_SELECT"
    STATE_SHOP = "SHOP"
    STATE_PAUSED = "PAUSED"
    STATE_GAME_OVER = "GAME_OVER"
    STATE_VICTORY = "VICTORY"
    STATE_CREDITS = "CREDITS"

    STUDENT_NAME = "RENZ"

    INTRO_BEATS = [
        {"speaker": "RENZ", "expression": "happy", "scene": "calm",
         "line": "Finally home. Notes out, laptop on, and a fresh cup of sweet matcha latte right beside me."},
        {"speaker": "RENZ", "expression": "neutral", "scene": "calm",
         "line": "Twenty modules to review before finals... okay. Deep breath. Time to focus."},
        {"speaker": "RENZ", "expression": "worried", "scene": "scout",
         "line": "...Huh? Something just moved next to my mug."},
        {"speaker": "RENZ", "expression": "shocked", "scene": "swarm",
         "line": "ANTS?! A whole swarm, drawn by the sugar, marching straight for my matcha!"},
        {"speaker": "RENZ", "expression": "determined", "scene": "swarm",
         "line": "They're crawling all over my notes. I can't study like this!"},
        {"speaker": "NARRATOR", "expression": "determined", "scene": "swarm",
         "line": "Help him kill all the ants… "},
    ]

    VICTORY_BEATS = [
        {"speaker": "RENZ", "expression": "shocked", "scene": "peace",
         "line": "The queen is down... and the last of the swarm is gone. Is it really over?"},
        {"speaker": "RENZ", "expression": "happy", "scene": "peace",
         "line": "Look at this desk. Spotless! And my matcha survived. Not a single ant in it."},
        {"speaker": "NARRATOR", "expression": "happy", "scene": "peace",
         "line": "With the colony defeated, the desk finally fell quiet. Only the soft click of keys remained."},
        {"speaker": "RENZ", "expression": "determined", "scene": "peace",
         "line": "Okay. Assignments, here I come. One sip of matcha... and type."},
        {"speaker": "NARRATOR", "expression": "happy", "scene": "peace",
         "line": "He studied in peace, sipping matcha, and finished every last assignment before sunrise."},
        {"speaker": "RENZ", "expression": "happy", "scene": "peace",
         "line": "Thanks for helping me type through all of that. I owe you a matcha!"},
    ]

    TYPEWRITER_SPEED = 38.0
    CREDITS_SPEED = 42.0

    def __init__(
        self,
        sound_mgr: SoundManager | None = None,
        settings_path: str = S.SETTINGS_FILE,
        highscore_path: str = S.HIGHSCORE_FILE,
    ):
        pygame.init()
        pygame.display.set_caption(S.TITLE)
        self.clock = pygame.time.Clock()
        self.settings = SettingsStore(settings_path)

        # Fixed 960x640 virtual canvas; scaled to any window / monitor with letterboxing
        self.virtual_surface = pygame.Surface((S.WIDTH, S.HEIGHT))
        self.canvas = self.virtual_surface
        self.scale, self.offset_x, self.offset_y = 1.0, 0, 0
        self.fullscreen = False
        self.windowed_size = (S.WIDTH, S.HEIGHT)
        self.screen = pygame.display.set_mode((S.WIDTH, S.HEIGHT), pygame.RESIZABLE)
        self.update_viewport()
        if self.settings.get("fullscreen"):
            self.set_fullscreen(True, persist=False)

        self.desk = DeskBackground()
        self.notepad = NotepadHUD()
        self.boss_screen = BossTerminalScreen()
        self.mug = MatchaMug()
        self.keyboard = MechanicalKeyboard(self.settings.get("keyboard_theme"))
        self.portrait = StudentPortrait()

        self.sound_mgr = sound_mgr or SoundManager(
            sfx_muted=self.settings.get("sfx_muted"), bgm_muted=self.settings.get("bgm_muted")
        )
        self.highscores = HighScoreManager(highscore_path)
        self.selected_mode = self.settings.get("mode")
        self.manager = GameManager(
            self.highscores, self.sound_mgr, mode=self.selected_mode, category=self.settings.get("category")
        )

        self.state = self.STATE_MENU
        self.time = 0.0
        self.new_record = False
        self.screen_shake_timer = 0.0
        self.final_stats: dict = {}

        # Cutscenes
        self.dialogue: DialogueSequence | None = None
        self.cutscene_kind = ""
        self.cutscene_timer = 0.0
        self.beat_pop_timer = 0.0
        self.cutscene_scene = ""
        self.cutscene_ants: list[Ant] = []
        self.cutscene_kb_pulse = 0.0
        self.vn_next_btn = pygame.Rect(0, 0, 0, 0)
        self.vn_skip_btn = pygame.Rect(0, 0, 0, 0)
        self._chars_since_tick = 0

        # Menus / overlays
        self.settings_cursor = 0
        self.settings_return_state = self.STATE_MENU
        self.howto_return_state = self.STATE_MENU
        self.howto_pending_start = False
        self.shop_cursor = 0
        self.credits_scroll = 0.0

        self.font_hero = pygame.font.SysFont("consolas", 34, bold=True)
        self.font_h2 = pygame.font.SysFont("consolas", 22, bold=True)
        self.font_vn = pygame.font.SysFont("consolas", 19, bold=True)
        self.font_body = pygame.font.SysFont("consolas", 16, bold=True)
        self.font_small = pygame.font.SysFont("consolas", 13, bold=True)
        self.font_tiny = pygame.font.SysFont("consolas", 11, bold=True)

    # ==================================================================
    # State transitions
    # ==================================================================
    def set_state(self, new_state: str):
        """Single entry point for state changes. Entering or leaving PLAYING wipes every key timer /
        flash so the desk keyboard is always neutral when gameplay starts or stops."""
        old = self.state
        if old != new_state and self.STATE_PLAYING in (old, new_state):
            self.keyboard.reset()
        self.state = new_state

    def set_mode(self, mode: str):
        if mode in (S.MODE_STORY, S.MODE_ENDLESS):
            self.selected_mode = mode
            self.settings.set("mode", mode)

    def open_mode_select(self):
        """PLAY on the main menu -> dedicated Story / Endless picker."""
        self.set_state(self.STATE_MODE_SELECT)

    def start_selected_mode(self):
        """START on the mode screen. The very first run shows How to Play once, then launches."""
        if not self.settings.get("has_seen_tutorial"):
            self.open_how_to_play(return_state=self.STATE_MODE_SELECT, pending_start=True)
            return
        self._launch_selected_mode()

    def _launch_selected_mode(self):
        self.manager.set_category(self.settings.get("category"))
        if self.selected_mode == S.MODE_STORY:
            self.manager.reset(S.MODE_STORY)
            self.start_intro()
        else:
            self.start_gameplay(S.MODE_ENDLESS)

    def start_gameplay(self, mode: str | None = None):
        self.cutscene_ants.clear()
        self.manager.reset(mode or self.manager.mode)
        self.new_record = False
        self.set_state(self.STATE_PLAYING)
        if self.manager.is_story:
            self.sound_mgr.play("wave")
        self.sound_mgr.play_bgm("cafe")

    def _begin_cutscene(self, kind: str, beats: list[dict]):
        self.cutscene_kind = kind
        self.dialogue = DialogueSequence(beats, self.TYPEWRITER_SPEED)
        self.cutscene_timer = 0.0
        self.beat_pop_timer = 0.35
        self.cutscene_scene = ""
        self.cutscene_ants.clear()
        self._chars_since_tick = 0
        self._sync_cutscene_scene()

    def start_intro(self):
        self.set_state(self.STATE_INTRO)
        self._begin_cutscene("intro", self.INTRO_BEATS)

    def finish_intro(self):
        self.start_gameplay(S.MODE_STORY)

    def start_victory(self):
        m = self.manager
        self.new_record = self.highscores.submit_score(m.category, m.score, S.MODE_STORY)
        self.final_stats = {
            "score": m.score,
            "accuracy": m.accuracy_pct,
            "wpm": m.wpm,
            "levels": m.levels_cleared,
            "max_streak": m.max_streak,
            "squished": m.squished,
            "category": S.CATEGORY_LABELS.get(m.category, m.category),
        }
        self.set_state(self.STATE_VICTORY)
        if hasattr(self.sound_mgr, "prepare_credits_bgm"):
            self.sound_mgr.prepare_credits_bgm()
        self._begin_cutscene("victory", self.VICTORY_BEATS)

    def start_credits(self):
        self.set_state(self.STATE_CREDITS)
        self.credits_scroll = 0.0
        self.sound_mgr.play_bgm("credits")

    def exit_credits(self):
        self.set_state(self.STATE_MENU)
        self.sound_mgr.play_bgm("cafe")

    def open_shop(self):
        self.set_state(self.STATE_SHOP)
        self.shop_cursor = 0
        if self.manager.wave == S.STORY_LEVELS - 1 and hasattr(self.sound_mgr, "prepare_credits_bgm"):
            self.sound_mgr.prepare_credits_bgm()

    def leave_shop(self):
        self.manager.advance_story_level()
        self.set_state(self.STATE_PLAYING)

    def retry(self):
        """RETRY: Story = retry the current level from its checkpoint; Endless = fresh run."""
        if self.state == self.STATE_CREDITS:
            self.start_gameplay(S.MODE_STORY)  # new Story run straight away
            return
        if self.manager.is_story:
            self.manager.retry_from_checkpoint()
            self.new_record = False
            self.set_state(self.STATE_PLAYING)
            self.sound_mgr.play("wave")
            self.sound_mgr.play_bgm("cafe")
        else:
            self.start_gameplay(S.MODE_ENDLESS)

    def switch_bank(self):
        """Cycle to the next IT word bank (persisted); the next retry uses it."""
        idx = S.CATEGORIES.index(self.settings.get("category"))
        cat = S.CATEGORIES[(idx + 1) % len(S.CATEGORIES)]
        self.settings.set("category", cat)
        self.manager.set_category(cat)
        self.sound_mgr.play_keystroke()

    def go_menu(self):
        self.set_state(self.STATE_MENU)
        self.sound_mgr.play_bgm("cafe")

    def open_settings(self, return_state: str | None = None):
        self.settings_return_state = return_state or self.STATE_MENU
        self.set_state(self.STATE_SETTINGS)
        self.settings_cursor = 0

    def close_settings(self):
        self.set_state(self.settings_return_state)

    def open_how_to_play(self, return_state: str | None = None, pending_start: bool = False):
        self.howto_return_state = return_state or self.STATE_MENU
        self.howto_pending_start = pending_start
        self.set_state(self.STATE_HOW_TO_PLAY)

    def close_how_to_play(self):
        if not self.settings.get("has_seen_tutorial"):
            self.settings.set("has_seen_tutorial", True)
        if self.howto_pending_start:
            self.howto_pending_start = False
            self._launch_selected_mode()
        else:
            self.set_state(self.howto_return_state)

    def handle_cutscene_advance(self):
        if not self.dialogue:
            return
        result = self.dialogue.advance()
        self.sound_mgr.play_keystroke()
        if result == "next":
            self.beat_pop_timer = 0.22
            self._chars_since_tick = 0
            self._sync_cutscene_scene()
        elif result == "done":
            self._finish_cutscene()

    def skip_cutscene(self):
        if self.dialogue:
            self.dialogue.skip()
        self._finish_cutscene()

    def _finish_cutscene(self):
        if self.cutscene_kind == "intro":
            self.finish_intro()
        elif self.cutscene_kind == "victory":
            self.start_credits()

    def _sync_cutscene_scene(self):
        scene = self.dialogue.beat.get("scene", "") if self.dialogue else ""
        if scene == self.cutscene_scene:
            return
        self.cutscene_scene = scene
        if scene == "scout":
            scout = Ant("SCOUT", "scout", y_pos=248, speed_mult=1.15)
            scout.x = -24.0
            self.cutscene_ants = [scout]
        elif scene == "swarm":
            specs = [
                ("worker", -30.0, 215.0, 1.05), ("scout", -85.0, 252.0, 1.15),
                ("exploder", -135.0, 286.0, 1.00), ("tank", -195.0, 236.0, 1.10),
                ("worker", -240.0, 272.0, 1.05), ("thief", -280.0, 204.0, 0.8),
                ("thief", -310.0, 228.0, 0.8),
            ]
            if not self.cutscene_ants:
                specs.insert(0, ("scout", 120.0, 248.0, 1.15))
            for archetype, sx, sy, mult in specs:
                ant = Ant("SWARM", archetype, y_pos=sy, speed_mult=mult)
                ant.x = sx
                self.cutscene_ants.append(ant)
        elif scene in ("calm", "peace"):
            self.cutscene_ants = []

    # ==================================================================
    # Display: resizable window / fullscreen with aspect-preserving scaling
    # ==================================================================
    @staticmethod
    def fit_viewport(win_w: int, win_h: int) -> tuple[float, int, int]:
        """Largest 3:2 fit inside the window -> (scale, offset_x, offset_y) for letter/pillarboxing."""
        scale = min(win_w / S.WIDTH, win_h / S.HEIGHT) if win_w > 0 and win_h > 0 else 1.0
        ox = int(round((win_w - S.WIDTH * scale) / 2))
        oy = int(round((win_h - S.HEIGHT * scale) / 2))
        return scale, ox, oy

    def update_viewport(self, size: tuple[int, int] | None = None):
        w, h = size if size is not None else self.screen.get_size()
        self.scale, self.offset_x, self.offset_y = self.fit_viewport(w, h)

    def screen_to_virtual(self, pos) -> tuple[int, int]:
        """Physical window / touchscreen pixel -> 960x640 virtual canvas coordinate."""
        mx, my = pos
        vx = (mx - self.offset_x) / self.scale
        vy = (my - self.offset_y) / self.scale
        return int(vx), int(vy)

    def mouse_pos(self) -> tuple[int, int]:
        return self.screen_to_virtual(pygame.mouse.get_pos())

    def set_fullscreen(self, on: bool, persist: bool = True):
        try:
            if on:
                if not self.fullscreen:
                    self.windowed_size = self.screen.get_size()
                self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            else:
                self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
            self.fullscreen = on
        except pygame.error:
            self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
            self.fullscreen = False
        self.update_viewport()
        if persist:
            self.settings.set("fullscreen", self.fullscreen)

    def toggle_fullscreen(self):
        self.set_fullscreen(not self.fullscreen)

    # ==================================================================
    # Input
    # ==================================================================
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            # SDL turns touchscreen taps into left-clicks, so this covers mouse AND touch
            if event.type in (pygame.VIDEORESIZE, pygame.WINDOWSIZECHANGED):
                self.update_viewport()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.handle_click(self.screen_to_virtual(event.pos))
            if event.type == pygame.KEYDOWN:
                self.handle_key(event)

    def _toggle_all_audio(self):
        self.sound_mgr.toggle_mute()
        self.settings.set("sfx_muted", bool(self.sound_mgr.sfx_muted))
        self.settings.set("bgm_muted", bool(self.sound_mgr.bgm_muted))

    # ------------------------------------------------------------------
    # Clickable layout: one source of truth for drawing AND hit-testing
    # ------------------------------------------------------------------
    MENU_PANEL = pygame.Rect(290, 92, 380, 456)
    MODE_PANEL = pygame.Rect(140, 120, 680, 384)
    SETTINGS_PANEL = pygame.Rect(150, 14, 660, 612)
    PAUSE_PANEL = pygame.Rect(250, 104, 460, 432)
    SHOP_PANEL = pygame.Rect(140, 22, 680, 596)
    GAMEOVER_PANEL = pygame.Rect(220, 92, 520, 456)
    HOWTO_PANEL = pygame.Rect(48, 16, 864, 608)

    def layout_buttons(self) -> dict[str, pygame.Rect]:
        st = self.state
        if st == self.STATE_MENU:
            p = self.MENU_PANEL
            return {
                "play": pygame.Rect(p.x + 50, p.y + 236, p.w - 100, 60),
                "howto": pygame.Rect(p.x + 50, p.y + 310, p.w - 100, 48),
                "settings": pygame.Rect(p.x + 50, p.y + 370, p.w - 100, 48),
            }
        if st == self.STATE_MODE_SELECT:
            p = self.MODE_PANEL
            return {
                "story": pygame.Rect(p.x + 30, p.y + 92, 302, 178),
                "endless": pygame.Rect(p.x + 348, p.y + 92, 302, 178),
                "start": pygame.Rect(p.x + 30, p.y + 292, 410, 50),
                "back": pygame.Rect(p.x + 456, p.y + 292, 194, 50),
            }
        if st == self.STATE_SETTINGS:
            return {key: rect for key, rect in self.settings_layout()}
        if st == self.STATE_PAUSED:
            p = self.PAUSE_PANEL
            return {
                "resume": pygame.Rect(p.x + 30, p.y + 250, p.w - 60, 46),
                "restart": pygame.Rect(p.x + 30, p.y + 306, 194, 42),
                "howto": pygame.Rect(p.x + 236, p.y + 306, 194, 42),
                "settings": pygame.Rect(p.x + 30, p.y + 356, 194, 42),
                "menu": pygame.Rect(p.x + 236, p.y + 356, 194, 42),
            }
        if st == self.STATE_SHOP:
            p = self.SHOP_PANEL
            out = {f"buy{i}": pygame.Rect(p.x + 24, p.y + 92 + i * 64, p.w - 48, 56) for i in range(len(S.SHOP_ITEMS))}
            out["next"] = pygame.Rect(p.centerx - 170, p.bottom - 80, 340, 44)
            return out
        if st == self.STATE_GAME_OVER:
            p = self.GAMEOVER_PANEL
            y = p.bottom - 96
            return {
                "retry": pygame.Rect(p.x + 24, y, 156, 48),
                "bank": pygame.Rect(p.x + 188, y, 156, 48),
                "menu": pygame.Rect(p.x + 352, y, 144, 48),
            }
        if st == self.STATE_CREDITS:
            y = S.HEIGHT - 58
            return {
                "retry": pygame.Rect(170, y, 200, 42),
                "bank": pygame.Rect(380, y, 200, 42),
                "menu": pygame.Rect(590, y, 200, 42),
            }
        if st == self.STATE_HOW_TO_PLAY:
            p = self.HOWTO_PANEL
            return {"close": pygame.Rect(p.centerx - 160, p.bottom - 62, 320, 46)}
        return {}

    def activate_button(self, name: str):
        st = self.state
        self.sound_mgr.play_keystroke()
        if st == self.STATE_MENU:
            {"play": self.open_mode_select, "howto": lambda: self.open_how_to_play(self.STATE_MENU),
             "settings": lambda: self.open_settings(self.STATE_MENU)}[name]()
        elif st == self.STATE_MODE_SELECT:
            {"story": lambda: self.set_mode(S.MODE_STORY), "endless": lambda: self.set_mode(S.MODE_ENDLESS),
             "start": self.start_selected_mode, "back": lambda: self.set_state(self.STATE_MENU)}[name]()
        elif st == self.STATE_SETTINGS:
            keys = self.settings_row_keys()
            if name in keys:
                self.settings_cursor = keys.index(name)
                self.activate_settings_row(self.settings_cursor)
        elif st == self.STATE_PAUSED:
            {"resume": lambda: self.set_state(self.STATE_PLAYING), "restart": self.retry,
             "howto": lambda: self.open_how_to_play(self.STATE_PAUSED),
             "settings": lambda: self.open_settings(self.STATE_PAUSED), "menu": self.go_menu}[name]()
        elif st == self.STATE_SHOP:
            if name == "next":
                self.leave_shop()
            else:
                self.shop_cursor = int(name[3:])
                self.manager.buy_upgrade(S.SHOP_ITEMS[self.shop_cursor]["key"])
        elif st in (self.STATE_GAME_OVER, self.STATE_CREDITS):
            {"retry": self.retry, "bank": self.switch_bank,
             "menu": self.exit_credits if st == self.STATE_CREDITS else self.go_menu}[name]()
        elif st == self.STATE_HOW_TO_PLAY and name == "close":
            self.close_how_to_play()

    def handle_click(self, pos):
        st = self.state
        if st in (self.STATE_INTRO, self.STATE_VICTORY):
            if self.vn_skip_btn.collidepoint(pos):
                self.skip_cutscene()
            else:
                self.handle_cutscene_advance()
            return
        if st == self.STATE_PLAYING:
            key = self.keyboard.key_at(pos)
            if key is not None:
                self.press_virtual_key(key)
            elif self.notepad.rect.collidepoint(pos):
                self._toggle_all_audio()
            return
        for name, rect in self.layout_buttons().items():
            if rect.collidepoint(pos):
                self.activate_button(name)
                return

    def press_virtual_key(self, key: dict):
        """Mouse / touchscreen typing on the 88-key keyboard: same action, animation and sound as a
        physical key press."""
        self.keyboard.press_id(key["id"])
        ch = key["char"]
        self._handle_play_input(key["code"] or 0, ch.lower() if ch else "", ctrl=False)

    def handle_key(self, event):
        key = event.key
        mods = pygame.key.get_mods() | getattr(event, "mod", 0)
        ctrl = bool(mods & pygame.KMOD_CTRL)
        # F11 or Alt+Enter toggles fullscreen in every state (never reaches gameplay)
        if key == pygame.K_F11 or (key in (pygame.K_RETURN, pygame.K_KP_ENTER) and mods & pygame.KMOD_ALT):
            self.toggle_fullscreen()
            return
        st = self.state
        # Keycap press animation ONLY while actually playing (input isolation)
        if st == self.STATE_PLAYING:
            self.keyboard.trigger_key_code(key)
            self._handle_play_input(key, event.unicode, ctrl)
            return

        enter = key in (pygame.K_RETURN, pygame.K_KP_ENTER)
        if st == self.STATE_MODE_SELECT:
            if key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
                self.set_mode(S.MODE_ENDLESS if self.selected_mode == S.MODE_STORY else S.MODE_STORY)
                self.sound_mgr.play_keystroke()
            elif key in (pygame.K_1, pygame.K_KP1):
                self.set_mode(S.MODE_STORY)
            elif key in (pygame.K_2, pygame.K_KP2):
                self.set_mode(S.MODE_ENDLESS)
            elif enter or key == pygame.K_SPACE:
                self.start_selected_mode()
            elif key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.set_state(self.STATE_MENU)

        elif st == self.STATE_MENU:
            if key == pygame.K_s:
                self.open_settings(self.STATE_MENU)
            elif key == pygame.K_h:
                self.open_how_to_play(self.STATE_MENU)
            elif key == pygame.K_m:
                self._toggle_all_audio()
            elif enter or key == pygame.K_SPACE:
                self.open_mode_select()

        elif st == self.STATE_SETTINGS:
            n = len(self.settings_row_keys())
            num_keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6]
            if key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.close_settings()
            elif key in (pygame.K_UP, pygame.K_LEFT):
                self.settings_cursor = (self.settings_cursor - 1) % n
            elif key in (pygame.K_DOWN, pygame.K_RIGHT, pygame.K_TAB):
                self.settings_cursor = (self.settings_cursor + 1) % n
            elif enter or key == pygame.K_SPACE:
                self.activate_settings_row(self.settings_cursor)
            elif key in num_keys:
                idx = num_keys.index(key)
                self.settings_cursor = idx
                self.activate_settings_row(idx)
            elif key == pygame.K_t:
                self.cycle_keyboard_theme()

        elif st == self.STATE_HOW_TO_PLAY:
            if enter or key in (pygame.K_SPACE, pygame.K_ESCAPE):
                self.close_how_to_play()

        elif st in (self.STATE_INTRO, self.STATE_VICTORY):
            if key == pygame.K_m and ctrl:
                self._toggle_all_audio()
            elif key == pygame.K_ESCAPE:
                self.skip_cutscene()
            elif enter or key == pygame.K_SPACE:
                self.handle_cutscene_advance()

        elif st == self.STATE_SHOP:
            n = len(S.SHOP_ITEMS)
            num_keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6]
            if key == pygame.K_UP:
                self.shop_cursor = (self.shop_cursor - 1) % (n + 1)
            elif key == pygame.K_DOWN:
                self.shop_cursor = (self.shop_cursor + 1) % (n + 1)
            elif key in num_keys and num_keys.index(key) < n:
                self.shop_cursor = num_keys.index(key)
                self.manager.buy_upgrade(S.SHOP_ITEMS[self.shop_cursor]["key"])
            elif enter:
                if self.shop_cursor >= n:
                    self.leave_shop()
                else:
                    self.manager.buy_upgrade(S.SHOP_ITEMS[self.shop_cursor]["key"])
            elif key in (pygame.K_SPACE, pygame.K_c):
                self.leave_shop()
            elif key == pygame.K_m:
                self._toggle_all_audio()

        elif st == self.STATE_PAUSED:
            if key == pygame.K_ESCAPE or enter:
                self.set_state(self.STATE_PLAYING)
            elif key == pygame.K_m:
                self._toggle_all_audio()
            elif key == pygame.K_r:
                self.retry()
            elif key == pygame.K_h:
                self.open_how_to_play(self.STATE_PAUSED)
            elif key == pygame.K_s:
                self.open_settings(self.STATE_PAUSED)
            elif key == pygame.K_q:
                self.go_menu()

        elif st == self.STATE_GAME_OVER:
            if key in (pygame.K_SPACE, pygame.K_r):       # SPACE = primary retry (replaces ENTER)
                self.retry()
            elif key == pygame.K_b:
                self.switch_bank()
            elif key == pygame.K_n and self.manager.is_story:
                self._launch_selected_mode()
            elif key == pygame.K_m:
                self._toggle_all_audio()
            elif key in (pygame.K_ESCAPE, pygame.K_q):
                self.go_menu()

        elif st == self.STATE_CREDITS:
            if key == pygame.K_SPACE:
                self.retry()
            elif key == pygame.K_b:
                self.switch_bank()
            elif enter or key == pygame.K_ESCAPE:
                self.exit_credits()

    def _handle_play_input(self, key: int, uni: str, ctrl: bool):
        """Shared gameplay input for physical keys AND clicked/tapped keycaps."""
        m = self.manager
        if key == pygame.K_ESCAPE:
            self.set_state(self.STATE_PAUSED)
        elif key in (pygame.K_F1, pygame.K_F2, pygame.K_F3):
            m.activate_skill([pygame.K_F1, pygame.K_F2, pygame.K_F3].index(key))
        elif key == pygame.K_m and ctrl:
            self._toggle_all_audio()
        elif key == pygame.K_BACKSPACE:
            m.register_backspace()
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if not m.is_boss_wave:
                valid, word = m.submit_typed_word()
                if word:
                    self.keyboard.trigger_word_flash(word, valid)
        elif m.is_boss_wave:
            if uni and (uni.isalpha() or uni in (" ", ".")):
                hit, kw = m.handle_char(uni)
                if hit and kw:
                    self.keyboard.trigger_word_flash(kw, True)
                    self._shake(0.25)
        elif uni and uni.isalnum():
            killed, completed = m.handle_char(uni)
            if killed and completed:
                self.keyboard.trigger_word_flash(completed, True)
        self._consume_events()

    def _consume_events(self):
        for ev in self.manager.pop_events():
            if ev == "explosion":
                self._shake(0.3)
            elif ev == "shield_block":
                self.mug.ripple_timer = 0.85
            elif ev == "boss_spawn":
                self._shake(0.35)
            elif ev.startswith("mistype:"):
                self.keyboard.flash_error(ev.split(":", 1)[1])

    # ------------------------------------------------------------------
    # Settings rows: 6 categories, 5 keyboard themes, 5 toggles, Back
    # ------------------------------------------------------------------
    SETTINGS_TOGGLES = [
        ("sfx_muted", "Sound Effects", True),
        ("bgm_muted", "Music (BGM)", True),
        ("show_metrics", "HUD: ACC / WPM", False),
        ("streak_popups", "HUD: Streak Pop-ups", False),
        ("screen_shake", "HUD: Screen Shake", False),
    ]

    def settings_row_keys(self) -> list[str]:
        return ([f"cat:{c}" for c in S.CATEGORIES] + [f"theme:{t}" for t in S.KEYBOARD_THEME_ORDER]
                + [k for k, _l, _i in self.SETTINGS_TOGGLES] + ["fullscreen", "back"])

    def settings_layout(self) -> list[tuple[str, pygame.Rect]]:
        p = self.SETTINGS_PANEL
        out: list[tuple[str, pygame.Rect]] = []
        for idx, cat in enumerate(S.CATEGORIES):
            out.append((f"cat:{cat}", pygame.Rect(p.x + 30 + (idx % 3) * 204, p.y + 82 + (idx // 3) * 52, 192, 46)))
        for idx, th in enumerate(S.KEYBOARD_THEME_ORDER):
            out.append((f"theme:{th}", pygame.Rect(p.x + 30 + idx * 122, p.y + 218, 112, 58)))
        for j, (key, _label, _inv) in enumerate(self.SETTINGS_TOGGLES):
            out.append((key, pygame.Rect(p.x + 30 + (j % 2) * 306, p.y + 392 + (j // 2) * 44, 294, 38)))
        out.append(("fullscreen", pygame.Rect(p.x + 30 + 306, p.y + 392 + 2 * 44, 294, 38)))
        out.append(("back", pygame.Rect(p.centerx - 150, p.bottom - 80, 300, 46)))
        return out

    def set_keyboard_theme(self, theme_key: str):
        if theme_key in S.KEYBOARD_THEMES:
            self.settings.set("keyboard_theme", theme_key)
            self.keyboard.set_theme(theme_key)

    def cycle_keyboard_theme(self):
        order = S.KEYBOARD_THEME_ORDER
        cur = self.settings.get("keyboard_theme")
        self.set_keyboard_theme(order[(order.index(cur) + 1) % len(order)] if cur in order else order[0])

    def activate_settings_row(self, idx: int):
        keys = self.settings_row_keys()
        if not 0 <= idx < len(keys):
            return
        key = keys[idx]
        self.sound_mgr.play_keystroke()
        if key.startswith("cat:"):
            cat = key[4:]
            self.settings.set("category", cat)
            self.manager.set_category(cat)
        elif key.startswith("theme:"):
            self.set_keyboard_theme(key[6:])
        elif key == "back":
            self.close_settings()
        elif key == "fullscreen":
            self.toggle_fullscreen()
        else:
            val = self.settings.toggle(key)
            if key == "sfx_muted":
                self.sound_mgr.set_sfx_muted(val)
            elif key == "bgm_muted":
                self.sound_mgr.set_bgm_muted(val)

    # ==================================================================
    # Update
    # ==================================================================
    def _shake(self, amount: float):
        if self.settings.get("screen_shake"):
            self.screen_shake_timer = max(self.screen_shake_timer, amount)

    def update(self, dt: float):
        self.time += dt
        self.keyboard.update(dt)
        self.mug.update(dt)
        self.boss_screen.update(dt)
        if self.screen_shake_timer > 0:
            self.screen_shake_timer = max(0.0, self.screen_shake_timer - dt)

        # Keycap hover highlight only where keycaps are clickable (gameplay)
        self.keyboard.set_hover(self.mouse_pos() if self.state == self.STATE_PLAYING
                                and pygame.mouse.get_focused() else None)

        if self.state in (self.STATE_INTRO, self.STATE_VICTORY):
            self._update_cutscene(dt)
        elif self.state == self.STATE_PLAYING:
            self._update_playing(dt)
        elif self.state == self.STATE_CREDITS:
            self.credits_scroll += dt * self.CREDITS_SPEED

    def _update_playing(self, dt: float):
        m = self.manager
        breached, game_over, level_cleared = m.update(dt)
        self._consume_events()
        if breached:
            self.mug.trigger_breach()
            self._shake(0.45)
        if game_over:
            self.new_record = self.highscores.submit_score(m.category, m.score, m.mode)
            self.set_state(self.STATE_GAME_OVER)
        elif level_cleared and m.is_story:  # Endless never stops: waves roll over silently
            if m.story_complete:
                self.start_victory()
            else:
                self.open_shop()

    def _update_cutscene(self, dt: float):
        self.cutscene_timer += dt
        self.beat_pop_timer = max(0.0, self.beat_pop_timer - dt)
        if self.dialogue:
            new_chars = self.dialogue.update(dt)
            self._chars_since_tick += new_chars
            if self._chars_since_tick >= 3 and self.dialogue.is_typing:
                self._chars_since_tick = 0
                self.sound_mgr.play_keystroke()

        speed_scale = 0.55 if self.dialogue and self.dialogue.is_last else 1.0
        for ant in self.cutscene_ants:
            ant.update(dt, speed_scale)
            if ant.x > S.ANT_BREACH_X - 75:
                ant.x = S.ANT_BREACH_X - 75

        if self.cutscene_kind == "intro" and self.cutscene_scene == "swarm":
            self.cutscene_kb_pulse -= dt
            if self.cutscene_kb_pulse <= 0:
                keys = [pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_f, pygame.K_j, pygame.K_k, pygame.K_l]
                self.keyboard.trigger_key_code(random.choice(keys), duration=0.28)
                self.cutscene_kb_pulse = 0.24
        elif self.cutscene_kind == "victory":
            self.cutscene_kb_pulse -= dt
            if self.cutscene_kb_pulse <= 0:
                keys = [pygame.K_a, pygame.K_s, pygame.K_e, pygame.K_r, pygame.K_t, pygame.K_n, pygame.K_SPACE]
                self.keyboard.trigger_key_code(random.choice(keys), duration=0.18)
                self.cutscene_kb_pulse = 0.42

    # ==================================================================
    # Drawing helpers
    # ==================================================================
    def draw_dim_overlay(self, alpha: int | None = None):
        dim = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        col = S.OVERLAY_DIM if alpha is None else (*S.OVERLAY_DIM[:3], alpha)
        dim.fill(col)
        self.canvas.blit(dim, (0, 0))

    def _panel(self, rect: pygame.Rect, border, width: int = 4):
        pygame.draw.rect(self.canvas, (24, 20, 18), rect.move(0, 8), border_radius=16)
        pygame.draw.rect(self.canvas, S.PANEL_BG, rect, border_radius=16)
        pygame.draw.rect(self.canvas, border, rect, width=width, border_radius=16)

    def _text(self, font, text, color, center=None, topleft=None, midleft=None, midright=None):
        surf = font.render(text, True, color)
        if center is not None:
            r = surf.get_rect(center=center)
        elif midleft is not None:
            r = surf.get_rect(midleft=midleft)
        elif midright is not None:
            r = surf.get_rect(midright=midright)
        else:
            r = surf.get_rect(topleft=topleft or (0, 0))
        self.canvas.blit(surf, r)
        return r

    def _button(self, rect: pygame.Rect, label: str, base, hover=None, font=None, selected=False):
        hovered = rect.collidepoint(self.mouse_pos())
        col = (hover or base) if (hovered or selected) else base
        pygame.draw.rect(self.canvas, (30, 24, 20), rect.move(0, 3), border_radius=10)
        pygame.draw.rect(self.canvas, col, rect, border_radius=10)
        if selected:
            pygame.draw.rect(self.canvas, (255, 246, 200), rect, width=3, border_radius=10)
        self._text(font or self.font_h2, label, (255, 255, 255), center=rect.center)

    def _skill_states(self) -> list[dict]:
        m = self.manager
        out = []
        for i, sp in enumerate(S.SKILLS):
            active = (sp["key"] == "splash" and m.slow_timer > 0) or (sp["key"] == "shield" and m.shield_timer > 0)
            out.append({
                "color": sp["color"], "short": sp["short"], "unlock": sp["unlock"],
                "locked": not m.skill_unlocked(i), "charge": m.skill_charge(i),
                "remaining": m.skill_cooldowns[i], "active": active,
            })
        return out

    # ------------------------------------------------------------------
    # Gameplay scene
    # ------------------------------------------------------------------
    def draw_game_scene(self):
        m = self.manager
        self.notepad.draw(
            self.canvas, m.score, m.lives, m.category, m.wave, m.streak, m.streak_multiplier,
            m.accuracy_pct, m.wpm, self.sound_mgr.muted,
            is_boss=m.is_boss_wave, wave_cleared=m.wave_cleared_count, wave_total=m.wave_spawn_limit,
            max_lives=m.max_lives, mode=m.mode, coins=m.coins,
            show_metrics=self.settings.get("show_metrics"), is_final=m.boss_is_final,
        )
        self.mug.draw(self.canvas, m.lives, m.max_lives, m.shield_timer, self.time)

        if m.is_boss_wave and self.state != self.STATE_MENU:
            boss_hp = m.boss_ant.hp if m.boss_ant else 0
            boss_max = m.boss_ant.max_hp if m.boss_ant else 1
            self.boss_screen.draw(
                self.canvas, boss_number=m.boss_number, full_text=m.boss_text,
                typed_index=m.boss_typed_index, keyword_spans=m.boss_keyword_spans,
                boss_hp=boss_hp, boss_max_hp=boss_max, error_flash=m.boss_error_timer > 0,
                is_final=m.boss_is_final,
            )
            self.boss_screen.draw_timer(self.canvas, m.boss_timer, m.boss_timer_max, m.slow_timer > 0)

        for splat in m.splats:
            splat.draw(self.canvas)
        slowed = m.slow_timer > 0
        prefix = "" if m.is_boss_wave else m.typed_buffer
        for ant in m.ants:
            ant.draw(self.canvas, prefix, slowed=slowed, t=self.time)
        for ex in m.explosions:
            ex.draw(self.canvas)

        self.keyboard.draw(self.canvas, self._skill_states(), self.time)
        if self.state == self.STATE_PLAYING:
            self.draw_wave_banner()
            self.draw_feedback_pill()
            self.draw_streak_popup()

    def draw_feedback_pill(self):
        m = self.manager
        if not m.feedback_text:
            return
        fb_surf = self.font_small.render(m.feedback_text, True, (255, 255, 255))
        pill = fb_surf.get_rect(center=(S.WIDTH // 2, 330)).inflate(20, 8)
        pygame.draw.rect(self.canvas, m.feedback_color, pill, border_radius=12)
        self.canvas.blit(fb_surf, fb_surf.get_rect(center=pill.center))

    def draw_wave_banner(self):
        m = self.manager
        if m.wave_banner_timer <= 0 or not m.is_story:  # Endless is seamless: no banners
            return
        if m.is_boss_wave:
            if m.boss_is_final:
                label = "FINAL BOSS: THE QUEEN ANT!"
            elif m.is_story:
                label = f"LEVEL {m.wave} BOSS! BEAT THE TIMER!"
            else:
                label = f"BOSS WAVE {m.wave}!"
            border_col, y_pos = S.BOSS_CRIMSON, S.STREAK_POPUP_Y
        else:
            label = f"LEVEL {m.wave} / {S.STORY_LEVELS}" if m.is_story else f"WAVE {m.wave}"
            border_col, y_pos = S.ACCENT_AMBER, 92
        banner = self.font_h2.render(label, True, (255, 248, 220))
        box = banner.get_rect(center=(S.WIDTH // 2, y_pos)).inflate(34, 14)
        pygame.draw.rect(self.canvas, (42, 34, 28), box, border_radius=12)
        pygame.draw.rect(self.canvas, border_col, box, width=2, border_radius=12)
        self.canvas.blit(banner, banner.get_rect(center=box.center))

    STREAK_COLORS = {5: (226, 148, 42), 10: (224, 84, 44), 15: (150, 70, 200), 20: (82, 150, 60)}

    def draw_streak_popup(self):
        m = self.manager
        if not self.settings.get("streak_popups") or m.streak_popup_timer <= 0 or not m.streak_popup_text:
            return
        dur = S.STREAK_POPUP_DURATION
        p = 1.0 - m.streak_popup_timer / dur
        tier = int(m.streak_popup_text.split(" ")[0])
        col = self.STREAK_COLORS.get(tier, (214, 168, 30))
        txt = self.font_h2.render(m.streak_popup_text, True, (255, 255, 255))
        w, h = txt.get_width() + 40, txt.get_height() + 16
        pill = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(pill, (30, 22, 18, 235), pill.get_rect().move(0, 0), border_radius=14)
        pygame.draw.rect(pill, (*col, 255), pill.get_rect().inflate(-4, -4), border_radius=12)
        pygame.draw.rect(pill, (255, 246, 200, 255), pill.get_rect().inflate(-4, -4), width=2, border_radius=12)
        pill.blit(txt, txt.get_rect(center=(w // 2, h // 2)))
        # Pop-in scale, float upward, fade out
        pop = 1.0 + 0.35 * max(0.0, 1.0 - p / 0.15) if p < 0.15 else 1.0 + 0.04 * math.sin(p * 18)
        sw, sh = int(w * pop), int(h * pop)
        scaled = pygame.transform.smoothscale(pill, (max(1, sw), max(1, sh)))
        alpha = 255 if p < 0.7 else int(255 * (1.0 - (p - 0.7) / 0.3))
        scaled.set_alpha(max(0, alpha))
        cy = S.STREAK_POPUP_Y - int(p * 16)
        self.canvas.blit(scaled, scaled.get_rect(center=(S.WIDTH // 2, cy)))

    # ------------------------------------------------------------------
    # Menu & Settings
    # ------------------------------------------------------------------
    def draw_menu(self):
        self.draw_dim_overlay()
        panel = self.MENU_PANEL
        self._panel(panel, S.ACCENT_AMBER)
        btns = self.layout_buttons()
        # Emblem: top-down matcha mug with latte-art swirl
        cx, cy = panel.centerx, panel.y + 86
        pygame.draw.circle(self.canvas, (30, 22, 18), (cx + 3, cy + 5), 54)
        pygame.draw.circle(self.canvas, (238, 232, 218), (cx, cy), 54)
        pygame.draw.circle(self.canvas, S.MATCHA_DEEP, (cx, cy), 44)
        pygame.draw.circle(self.canvas, S.MATCHA_BASE, (cx, cy), 40)
        pygame.draw.arc(self.canvas, S.MATCHA_FOAM, (cx - 22, cy - 18, 44, 36), 0.3, 2.9, 4)
        pygame.draw.arc(self.canvas, S.MATCHA_FOAM, (cx - 13, cy - 8, 26, 22), 0.3, 2.9, 3)
        pygame.draw.circle(self.canvas, (238, 232, 218), (cx + 60, cy + 4), 14, 6)
        self._text(self.font_hero, "MantCHA", S.INK_DARK, center=(panel.centerx, panel.y + 170))
        self._text(self.font_small, "Type fast. Squish ants. Save the matcha.", S.INK_MUTED,
                   center=(panel.centerx, panel.y + 202))
        self._button(btns["play"], "PLAY", S.INPUT_VALID, (72, 198, 106))
        self._button(btns["howto"], "HOW TO PLAY", S.ACCENT_AMBER, (236, 172, 66), font=self.font_body)
        self._button(btns["settings"], "SETTINGS", S.ACCENT_TEAL, (56, 164, 172), font=self.font_body)

    def draw_mode_select(self):
        self.draw_dim_overlay()
        panel = self.MODE_PANEL
        self._panel(panel, S.ACCENT_AMBER)
        btns = self.layout_buttons()
        mouse = self.mouse_pos()

        self._text(self.font_hero, "CHOOSE YOUR MODE", S.INK_DARK, center=(panel.centerx, panel.y + 38))
        self._text(self.font_small, "Click a card (or press 1 / 2), then START.", S.INK_MUTED,
                   center=(panel.centerx, panel.y + 68))

        cards = [
            ("story", S.MODE_STORY, "STORY MODE", ["20 levels, boss on each", "Boss countdown timer",
                                                   "Coins + Upgrade Shop", "VN intro, ending & credits"]),
            ("endless", S.MODE_ENDLESS, "ENDLESS MODE", ["Seamless survival", "Boss every 5 waves",
                                                          "Chase score & WPM", "No pop-ups, pure flow"]),
        ]
        for i, (btn, mode, title, lines) in enumerate(cards):
            r = btns[btn]
            sel = self.selected_mode == mode
            hov = r.collidepoint(mouse)
            bg = (236, 246, 226) if sel else ((246, 240, 224) if hov else (238, 230, 212))
            pygame.draw.rect(self.canvas, bg, r, border_radius=12)
            pygame.draw.rect(self.canvas, S.MATCHA_DEEP if sel else (S.ACCENT_AMBER if hov else (196, 186, 166)), r,
                             width=4 if sel else 2, border_radius=12)
            self._text(self.font_h2, title, S.MATCHA_DEEP if sel else S.INK_DARK, midleft=(r.x + 20, r.y + 26))
            self._text(self.font_small, f"[{i + 1}]", S.INK_MUTED, midright=(r.right - 14, r.y + 26))
            for j, ln in enumerate(lines):
                pygame.draw.circle(self.canvas, S.MATCHA_BASE, (r.x + 26, r.y + 62 + j * 26), 4)
                self._text(self.font_body, ln, S.INK_DARK, midleft=(r.x + 38, r.y + 62 + j * 26))
            best = self.highscores.get_best(self.settings.get("category"), mode)
            self._text(self.font_small, f"BEST ({S.CATEGORY_LABELS[self.settings.get('category')]}): {best:05d}",
                       S.INK_MUTED, midleft=(r.x + 20, r.bottom - 14))
            if sel:
                self._text(self.font_small, "SELECTED", S.MATCHA_DEEP, midright=(r.right - 14, r.bottom - 14))

        self._button(btns["start"], f"START {('STORY' if self.selected_mode == S.MODE_STORY else 'ENDLESS')}",
                     S.INPUT_VALID, (72, 198, 106))
        self._button(btns["back"], "BACK", (150, 110, 100), (176, 132, 120), font=self.font_body)

    def draw_settings(self):
        self.draw_dim_overlay()
        panel = self.SETTINGS_PANEL
        self._panel(panel, S.ACCENT_TEAL)
        self._text(self.font_hero, "SETTINGS", S.INK_DARK, center=(panel.centerx, panel.y + 34))
        rows = self.settings_layout()
        mouse = self.mouse_pos()

        self._text(self.font_body, "IT WORD CATEGORY  (keys 1-6)", S.INK_DARK, topleft=(panel.x + 30, panel.y + 60))
        for idx, (key, r) in enumerate(rows):
            focus = self.settings_cursor == idx
            hov = r.collidepoint(mouse)
            if key.startswith("cat:"):
                cat = key[4:]
                selected = self.settings.get("category") == cat
                pygame.draw.rect(self.canvas, S.CATEGORY_COLORS[cat] if selected else
                                 ((246, 238, 214) if hov else (234, 226, 206)), r, border_radius=8)
                pygame.draw.rect(self.canvas, (40, 36, 32) if selected else (190, 180, 160), r,
                                 width=3 if selected else 2, border_radius=8)
                if focus or hov:
                    pygame.draw.rect(self.canvas, S.ACCENT_AMBER, r.inflate(6, 6), width=2, border_radius=10)
                n = S.CATEGORIES.index(cat) + 1
                col = (255, 255, 255) if selected else S.INK_DARK
                self._text(self.font_small, f"{n}. {S.CATEGORY_LABELS[cat]}", col, center=(r.centerx, r.y + 15))
                best, sbest = self.highscores.get_best(cat), self.highscores.get_best(cat, S.MODE_STORY)
                self._text(self.font_small, f"E:{best:05d}  S:{sbest:05d}",
                           (240, 240, 240) if selected else S.INK_MUTED, center=(r.centerx, r.y + 32))
            elif key.startswith("theme:"):
                th_key = key[6:]
                th = S.KEYBOARD_THEMES[th_key]
                selected = self.settings.get("keyboard_theme") == th_key
                pygame.draw.rect(self.canvas, (246, 238, 214) if hov else (238, 231, 212), r, border_radius=8)
                sw = pygame.Rect(r.x + 8, r.y + 8, r.w - 16, 22)
                pygame.draw.rect(self.canvas, th["frame"], sw, border_radius=5)
                for k in range(5):
                    kr = pygame.Rect(sw.x + 4 + k * ((sw.w - 8) // 5), sw.y + 4, (sw.w - 8) // 5 - 3, sw.h - 8)
                    pygame.draw.rect(self.canvas, th["mod"] if k in (0, 4) else th["key"], kr, border_radius=2)
                self._text(self.font_tiny, th["name"], S.INK_DARK, center=(r.centerx, r.bottom - 13))
                border = S.MATCHA_DEEP if selected else (S.ACCENT_AMBER if (focus or hov) else (196, 186, 166))
                pygame.draw.rect(self.canvas, border, r, width=3 if (selected or focus or hov) else 2, border_radius=8)
            elif key == "back":
                self._button(r, "SAVE & BACK [ESC]", S.ACCENT_TEAL, (56, 164, 172), selected=focus)
            elif key == "fullscreen":
                label = "DISPLAY: FULLSCREEN" if self.fullscreen else "DISPLAY: WINDOWED"
                self._button(r, label, (96, 84, 132), (124, 110, 168), font=self.font_body, selected=focus)
            else:
                label, inverted = next((lbl, inv) for k, lbl, inv in self.SETTINGS_TOGGLES if k == key)
                pygame.draw.rect(self.canvas, (246, 236, 200) if (focus or hov) else (240, 233, 214), r, border_radius=8)
                pygame.draw.rect(self.canvas, S.ACCENT_AMBER if (focus or hov) else (206, 196, 174), r, width=2, border_radius=8)
                self._text(self.font_body, label, S.INK_DARK, midleft=(r.x + 12, r.centery))
                on = not self.settings.get(key) if inverted else bool(self.settings.get(key))
                sw = pygame.Rect(r.right - 74, r.y + 7, 62, 24)
                pygame.draw.rect(self.canvas, S.INPUT_VALID if on else (170, 160, 150), sw, border_radius=12)
                pygame.draw.circle(self.canvas, (255, 255, 255), (sw.right - 12 if on else sw.x + 12, sw.centery), 10)
                self._text(self.font_small, "ON" if on else "OFF", (255, 255, 255),
                           center=(sw.x + 20 if on else sw.right - 22, sw.centery))

        self._text(self.font_body, "KEYBOARD THEME  ([T] cycles)", S.INK_DARK, topleft=(panel.x + 30, panel.y + 194))
        # Live mini-preview of the selected theme
        prev = pygame.Rect(panel.centerx - 170, panel.y + 288, 340, 76)
        draw_keyboard_preview(self.canvas, prev, self.settings.get("keyboard_theme"), self.time)
        th = S.KEYBOARD_THEMES[self.settings.get("keyboard_theme")]
        self._text(self.font_small, "LIVE PREVIEW", S.INK_MUTED, midright=(prev.x - 14, prev.centery - 9))
        self._text(self.font_small, th["name"], S.MATCHA_DEEP, midright=(prev.x - 14, prev.centery + 9))
        self._text(self.font_body, "AUDIO & HUD", S.INK_DARK, topleft=(panel.x + 30, panel.y + 370))

    # ------------------------------------------------------------------
    # Visual-novel cutscenes
    # ------------------------------------------------------------------
    def draw_peaceful_desk(self):
        """Ant-free study desk: full matcha with steam, finished assignment checklist, sparkles."""
        self.mug.draw(self.canvas, self.manager.max_lives, self.manager.max_lives, 0.0, self.time)
        mx, my = S.MUG_CENTER
        for k in range(3):
            phase = self.time * 1.3 + k * 2.1
            pts = []
            for j in range(7):
                yy = my - 70 - j * 9 - (self.time * 14 + k * 9) % 9
                xx = mx - 20 + k * 20 + math.sin(phase + j * 0.8) * 5
                pts.append((xx, yy))
            pygame.draw.lines(self.canvas, (250, 248, 240), False, pts, 2)

        note = pygame.Rect(320, 24, 300, 150)
        pygame.draw.rect(self.canvas, S.DESK_SHADOW, note.move(5, 6), border_radius=6)
        pygame.draw.rect(self.canvas, (255, 253, 246), note, border_radius=6)
        pygame.draw.rect(self.canvas, S.MATCHA_BASE, (note.x, note.y, note.w, 24),
                         border_top_left_radius=6, border_top_right_radius=6)
        self._text(self.font_small, "ASSIGNMENTS - ALL DONE!", (255, 255, 255), midleft=(note.x + 10, note.y + 12))
        todo = ["Networking lab report", "UI/UX wireframes", "Database queries", "Python project"]
        for i, item in enumerate(todo):
            y = note.y + 40 + i * 26
            box = pygame.Rect(note.x + 12, y - 8, 16, 16)
            pygame.draw.rect(self.canvas, (120, 120, 130), box, 2, border_radius=3)
            pygame.draw.lines(self.canvas, S.INPUT_VALID, False,
                              [(box.x + 3, box.y + 8), (box.x + 7, box.y + 12), (box.x + 14, box.y + 2)], 3)
            self._text(self.font_small, item, S.INK_DARK, midleft=(box.right + 10, y))
            pygame.draw.line(self.canvas, (150, 150, 160), (box.right + 8, y), (box.right + 12 + self.font_small.size(item)[0], y), 1)

        rng = random.Random(7)
        for _ in range(14):
            sx, sy = rng.randint(40, 920), rng.randint(190, 330)
            tw = 0.5 + 0.5 * math.sin(self.time * 3 + sx)
            if tw > 0.55:
                r = int(2 + 3 * tw)
                pygame.draw.line(self.canvas, (255, 246, 190), (sx - r, sy), (sx + r, sy), 2)
                pygame.draw.line(self.canvas, (255, 246, 190), (sx, sy - r), (sx, sy + r), 2)

    def _draw_cutscene_ant(self, ant: Ant):
        s = ant.scale
        cx, cy = int(ant.x), int(ant.y)
        pygame.draw.ellipse(self.canvas, S.DESK_SHADOW, (cx - int(18 * s), cy + int(5 * s), int(36 * s), int(10 * s)))
        for idx, lx in enumerate([-7 * s, 0, 7 * s]):
            swing = math.sin(ant.phase + idx * 1.4) * (4.5 * s)
            pygame.draw.line(self.canvas, ant.body_color, (cx + lx, cy - int(2 * s)), (cx + lx + swing, cy - int(13 * s)), max(1, int(2 * s)))
            pygame.draw.line(self.canvas, ant.body_color, (cx + lx, cy + int(2 * s)), (cx + lx - swing, cy + int(13 * s)), max(1, int(2 * s)))
        abd_col = (255, 160, 40) if ant.archetype == "exploder" else ant.body_color
        pygame.draw.ellipse(self.canvas, abd_col, (cx - int(20 * s), cy - int(7 * s), int(16 * s), int(14 * s)))
        pygame.draw.circle(self.canvas, ant.accent_color, (cx, cy), max(3, int(5.5 * s)))
        pygame.draw.circle(self.canvas, ant.body_color, (cx + int(10 * s), cy), max(3, int(5.5 * s)))

    def draw_cutscene(self):
        if self.cutscene_kind == "victory":
            self.draw_peaceful_desk()
        else:
            self.mug.draw(self.canvas, S.STARTING_LIVES, S.STARTING_LIVES, 0.0, self.time)
            for ant in self.cutscene_ants:
                self._draw_cutscene_ant(ant)
        self.keyboard.draw(self.canvas)
        self.draw_vn_overlay()

    def draw_vn_overlay(self):
        d = self.dialogue
        if d is None:
            return
        beat = d.beat
        is_narrator = beat["speaker"] == "NARRATOR"
        is_final = d.is_last

        # Bottom vignette so the dialogue pops
        grad = pygame.Surface((S.WIDTH, 260), pygame.SRCALPHA)
        for i in range(260):
            pygame.draw.line(grad, (16, 12, 10, int(170 * (i / 260) ** 1.4)), (0, i), (S.WIDTH, i))
        self.canvas.blit(grad, (0, S.HEIGHT - 260))

        # Portrait: slides up on entry, hops on each new beat
        intro_t = min(1.0, self.cutscene_timer / 0.45)
        ease = 1 - (1 - intro_t) ** 3
        slide = int((1.0 - ease) * 320)
        hop = int(math.sin(min(1.0, (0.22 - self.beat_pop_timer) / 0.22) * math.pi) * 10) if self.beat_pop_timer > 0 else 0
        talking = d.is_typing and not is_narrator
        expr = beat.get("expression", "neutral")
        self.portrait.draw(self.canvas, 138, S.HEIGHT + 6 + slide - hop, expr, talking, self.time, 1.0)

        box = pygame.Rect(262, 462, 680, 160)
        pygame.draw.rect(self.canvas, (18, 14, 12), box.move(4, 6), border_radius=14)
        pygame.draw.rect(self.canvas, S.VN_BOX_BG, box, border_radius=14)
        edge = S.MATCHA_DEEP if is_final else S.VN_BOX_EDGE
        pygame.draw.rect(self.canvas, edge, box, width=3, border_radius=14)
        # Speech tail toward portrait
        if not is_narrator:
            tail = [(box.x, box.y + 40), (box.x - 18, box.y + 56), (box.x, box.y + 64)]
            pygame.draw.polygon(self.canvas, S.VN_BOX_BG, tail)
            pygame.draw.lines(self.canvas, edge, False, tail, 3)

        # Name plate
        name = beat["speaker"]
        plate_col = S.MATCHA_BASE if is_final else (S.ACCENT_TEAL if is_narrator else S.UNIFORM_BLUE)
        ns = self.font_body.render(f"  {name}  ", True, (255, 255, 255))
        plate = ns.get_rect(topleft=(box.x + 18, box.y - 16)).inflate(10, 8)
        pygame.draw.rect(self.canvas, plate_col, plate, border_radius=8)
        pygame.draw.rect(self.canvas, (255, 255, 255), plate, width=2, border_radius=8)
        self.canvas.blit(ns, ns.get_rect(center=plate.center))

        # Progress dots
        for i in range(len(d.beats)):
            dx = box.right - 22 - (len(d.beats) - 1 - i) * 14
            pygame.draw.circle(self.canvas, edge if i == d.idx else (206, 198, 180), (dx, box.y + 18), 4)

        # Typewriter text (wrap full line so words never jump)
        font = self.font_vn
        lines = wrap_text(font, beat["line"], box.w - 48)
        remaining = d.chars_shown
        y = box.y + 30
        text_col = S.MATCHA_DEEP if is_final else S.INK_DARK
        for ln in lines:
            part = ln[: max(0, remaining)]
            remaining -= len(ln) + 1
            if part:
                self._text(font, part, text_col, topleft=(box.x + 24, y))
            y += 28
        if d.is_typing and int(self.time * 4) % 2 == 0:
            last_line_idx = 0
            acc = 0
            for k, ln in enumerate(lines):
                if d.chars_shown <= acc + len(ln):
                    last_line_idx = k
                    break
                acc += len(ln) + 1
            shown = lines[last_line_idx][: max(0, d.chars_shown - acc)]
            cx = box.x + 24 + font.size(shown)[0] + 2
            pygame.draw.rect(self.canvas, text_col, (cx, box.y + 32 + last_line_idx * 28, 9, 18))

        # Buttons
        self.vn_skip_btn = pygame.Rect(box.x + 18, box.bottom - 40, 116, 28)
        hov = self.vn_skip_btn.collidepoint(self.mouse_pos())
        pygame.draw.rect(self.canvas, (218, 210, 192) if hov else (234, 227, 210), self.vn_skip_btn, border_radius=7)
        pygame.draw.rect(self.canvas, (186, 176, 156), self.vn_skip_btn, width=1, border_radius=7)
        self._text(self.font_small, "[SKIP] ESC", S.INK_MUTED, center=self.vn_skip_btn.center)

        if d.is_typing:
            label, base = "REVEAL >>", (196, 134, 42)
        elif is_final:
            label = "START LEVEL 1 >" if self.cutscene_kind == "intro" else "CREDITS >"
            base = S.INPUT_VALID
        else:
            label, base = "[NEXT >]", S.ACCENT_TEAL
        self.vn_next_btn = pygame.Rect(box.right - 172, box.bottom - 42, 156, 30)
        hov = self.vn_next_btn.collidepoint(self.mouse_pos())
        col = tuple(min(255, c + 24) for c in base) if hov else base
        pygame.draw.rect(self.canvas, col, self.vn_next_btn, border_radius=8)
        self._text(self.font_small, label, (255, 255, 255), center=self.vn_next_btn.center)
        self._text(self.font_small, "ENTER", S.INK_MUTED, midright=(self.vn_next_btn.x - 10, self.vn_next_btn.centery))

    # ------------------------------------------------------------------
    # Credits
    # ------------------------------------------------------------------
    def credits_lines(self) -> list[tuple[str, str]]:
        st = self.final_stats or {
            "score": self.manager.score, "accuracy": self.manager.accuracy_pct, "wpm": self.manager.wpm,
            "levels": self.manager.levels_cleared, "max_streak": self.manager.max_streak,
            "squished": self.manager.squished, "category": S.CATEGORY_LABELS.get(self.manager.category, ""),
        }
        return [
            ("hero", "MantCHA"),
            ("sub", "a typing defense story about ants, matcha & finals week"),
            ("gap", ""),
            ("head", "STORY MODE COMPLETE"),
            ("row", f"Total Score ........ {st['score']:06d}"),
            ("row", f"Accuracy ........... {st['accuracy']:.1f}%"),
            ("row", f"Typing Speed ....... {st['wpm']:.1f} WPM"),
            ("row", f"Levels Cleared ..... {st['levels']} / {S.STORY_LEVELS}"),
            ("row", f"Ants Squished ...... {st['squished']}"),
            ("row", f"Best Streak ........ {st['max_streak']}"),
            ("row", f"Word Bank .......... {st['category']}"),
            ("gap", ""),
            ("head", "DEVELOPER / AUTHOR"),
            ("row", S.CREDITS_AUTHOR),
            ("row", "Game Design · Code · Story"),
            ("gap", ""),
            ("head", "TECH STACK"),
            ("row", "Python & Pygame"),
            ("row", "100% procedural graphics"),
            ("row", "100% procedural PCM audio & lo-fi BGM"),
            ("gap", ""),
            ("head", "STARRING"),
            ("row", "Renz - the student who just wanted to study"),
            ("row", "The Queen Ant & her very hungry colony"),
            ("row", "One heroic cup of matcha latte"),
            ("gap", ""),
            ("head", "SPECIAL THANKS"),
            ("row", "Every IT student typing through finals week"),
            ("row", "and YOU, for protecting the matcha."),
            ("gap", ""),
            ("gap", ""),
            ("hero", "Thanks for playing!"),
        ]

    def draw_credits(self):
        self.draw_peaceful_desk()
        self.keyboard.draw(self.canvas)
        self.draw_dim_overlay(215)
        col = pygame.Surface((560, S.HEIGHT), pygame.SRCALPHA)
        col.fill((14, 10, 8, 150))
        self.canvas.blit(col, (S.WIDTH // 2 - 280, 0))
        fonts = {"hero": self.font_hero, "sub": self.font_small, "head": self.font_h2,
                 "row": self.font_body, "gap": self.font_body}
        heights = {"hero": 52, "sub": 30, "head": 44, "row": 28, "gap": 26}
        colors = {"hero": (255, 236, 160), "sub": (220, 214, 200), "head": S.MATCHA_SWIRL,
                  "row": (245, 240, 228), "gap": (0, 0, 0)}
        lines = self.credits_lines()
        total_h = sum(heights[k] for k, _ in lines)
        start_y = S.HEIGHT - 40
        # Stop scrolling once the final line reaches mid-screen
        max_scroll = start_y + total_h - S.HEIGHT // 2 - 30
        scroll = min(self.credits_scroll, max_scroll)
        y = start_y - scroll
        clip = pygame.Rect(0, 0, S.WIDTH, S.HEIGHT - 70)
        self.canvas.set_clip(clip)
        for kind, txt in lines:
            if txt and -60 < y < S.HEIGHT:
                self._text(fonts[kind], txt, colors[kind], center=(S.WIDTH // 2, int(y)))
                if kind == "head":
                    w = fonts[kind].size(txt)[0]
                    pygame.draw.line(self.canvas, S.MATCHA_BASE, (S.WIDTH // 2 - w // 2, int(y) + 16),
                                     (S.WIDTH // 2 + w // 2, int(y) + 16), 2)
            y += heights[kind]
        self.canvas.set_clip(None)

        btns = self.layout_buttons()
        self._button(btns["retry"], "RETRY [SPACE]", S.INPUT_VALID, (72, 198, 106), font=self.font_body)
        bank = S.CATEGORY_LABELS[self.settings.get("category")]
        self._button(btns["bank"], f"BANK: {bank[:12]} [B]", S.ACCENT_AMBER, (236, 172, 66), font=self.font_small)
        self._button(btns["menu"], "MAIN MENU [ESC]", S.ACCENT_TEAL, (56, 164, 172), font=self.font_body)

    # ------------------------------------------------------------------
    # Modals
    # ------------------------------------------------------------------
    def draw_shop(self):
        m = self.manager
        self.draw_dim_overlay()
        panel = self.SHOP_PANEL
        self._panel(panel, S.MATCHA_DEEP)
        self._text(self.font_h2, f"LEVEL {m.wave} CLEARED!  ·  MATCHA SHOP", S.MATCHA_DEEP,
                   center=(panel.centerx, panel.y + 30))
        # Coin purse & lives
        cx, cy = panel.x + 40, panel.y + 66
        pygame.draw.circle(self.canvas, (176, 128, 30), (cx, cy + 2), 13)
        pygame.draw.circle(self.canvas, S.COIN_GOLD, (cx, cy), 13)
        self._text(self.font_small, "C", (150, 100, 20), center=(cx, cy))
        self._text(self.font_h2, f"{m.coins} COINS", S.INK_DARK, midleft=(cx + 22, cy))
        self._text(self.font_body, f"LIVES {m.lives}/{m.max_lives}   SCORE {m.score:06d}", S.INK_MUTED,
                   midright=(panel.right - 30, cy))

        btns = self.layout_buttons()
        mouse = self.mouse_pos()
        for i, item in enumerate(S.SHOP_ITEMS):
            r = btns[f"buy{i}"]
            focus = self.shop_cursor == i
            cost = m.upgrade_cost(item["key"])
            afford = cost is not None and m.coins >= cost
            bg = (246, 238, 206) if (focus or r.collidepoint(mouse)) else (240, 233, 214)
            pygame.draw.rect(self.canvas, bg, r, border_radius=10)
            pygame.draw.rect(self.canvas, S.ACCENT_AMBER if focus else (206, 196, 174), r,
                             width=3 if focus else 2, border_radius=10)
            self._text(self.font_body, f"{i + 1}. {item['name']}", S.INK_DARK, topleft=(r.x + 14, r.y + 8))
            self._text(self.font_small, item["desc"], S.INK_MUTED, topleft=(r.x + 14, r.y + 32))
            if not item.get("consumable"):
                tiers = len(item["costs"])
                cur = m.upgrade_tier(item["key"])
                for t in range(tiers):
                    px = r.x + 300 + t * 20
                    pygame.draw.rect(self.canvas, S.MATCHA_BASE if t < cur else (210, 202, 186),
                                     (px, r.y + 20, 14, 14), border_radius=3)
            btn = pygame.Rect(r.right - 132, r.y + 10, 118, 36)
            if cost is None:
                label = "FULL CUP" if item.get("consumable") else "MAXED"
                col = (170, 160, 150)
            else:
                label = f"BUY {cost}"
                col = S.INPUT_VALID if afford else (196, 120, 110)
            if r.collidepoint(mouse) and cost is not None:
                col = tuple(min(255, c + 22) for c in col)
            pygame.draw.rect(self.canvas, col, btn, border_radius=8)
            self._text(self.font_body, label, (255, 255, 255), center=btn.center)

        nxt = m.wave + 1
        if nxt >= S.STORY_LEVELS:
            up = f"UP NEXT: LEVEL {nxt} — FINAL BOSS: THE QUEEN ANT!"
            up_col = S.BOSS_CRIMSON
        else:
            up = f"UP NEXT: LEVEL {nxt}  ({m.story_quota(nxt)} ants + Giant Boss)"
            up_col = S.INK_MUTED
        self._text(self.font_body, up, up_col, center=(panel.centerx, panel.bottom - 100))
        self._button(btns["next"], "NEXT LEVEL [SPACE]", S.INPUT_VALID, (72, 198, 106),
                     selected=self.shop_cursor == len(S.SHOP_ITEMS))

    def draw_pause_modal(self):
        m = self.manager
        self.draw_dim_overlay()
        panel = self.PAUSE_PANEL
        self._panel(panel, S.ACCENT_TEAL)
        self._text(self.font_hero, "PAUSED", S.INK_DARK, center=(panel.centerx, panel.y + 40))
        best = self.highscores.get_best(m.category, m.mode)
        where = f"Level {m.wave}/{S.STORY_LEVELS}" if m.is_story else f"Wave {m.wave}"
        lines = [
            f"Mode           : {S.MODE_LABELS[m.mode]}  ({where})",
            f"Score / Best   : {m.score:05d} / {best:05d}",
            f"Accuracy / WPM : {m.accuracy_pct:.1f}% / {m.wpm:.1f}",
            f"Words Squished : {m.squished}",
            f"BGM & SFX      : {'MUTED' if self.sound_mgr.muted else 'ON'}",
        ]
        for idx, line in enumerate(lines):
            self._text(self.font_body, line, S.INK_DARK, center=(panel.centerx, panel.y + 88 + idx * 30))
        b = self.layout_buttons()
        self._button(b["resume"], "RESUME [ESC]", S.INPUT_VALID, (72, 198, 106))
        self._button(b["restart"], "RETRY LEVEL [R]" if m.is_story else "RESTART [R]", S.ACCENT_AMBER,
                     (236, 172, 66), font=self.font_body)
        self._button(b["howto"], "HOW TO PLAY [H]", S.ACCENT_AMBER, (236, 172, 66), font=self.font_body)
        self._button(b["settings"], "SETTINGS [S]", S.ACCENT_TEAL, (56, 164, 172), font=self.font_body)
        self._button(b["menu"], "QUIT TO MENU [Q]", (150, 110, 100), (176, 132, 120), font=self.font_body)

    def draw_game_over_modal(self):
        m = self.manager
        self.draw_dim_overlay()
        panel = self.GAMEOVER_PANEL
        self._panel(panel, S.INPUT_INVALID)
        self._text(self.font_hero, "GAME OVER", S.INPUT_INVALID, center=(panel.centerx, panel.y + 40))
        self._text(self.font_small, m.game_over_reason or "", S.INK_MUTED, center=(panel.centerx, panel.y + 72))
        if self.new_record and m.score > 0:
            self._text(self.font_body, "NEW HIGH SCORE!", S.ACCENT_AMBER, center=(panel.centerx, panel.y + 96))
        best = self.highscores.get_best(m.category, m.mode)
        reached = f"Level {m.wave} / {S.STORY_LEVELS}" if m.is_story else f"Wave {m.wave}"
        lines = [
            f"Mode / Bank    : {S.MODE_LABELS[m.mode]} / {S.CATEGORY_LABELS.get(m.category, m.category)}",
            f"Reached        : {reached}",
            f"Final Score    : {m.score:05d}   (Best {best:05d})",
            f"Accuracy       : {m.accuracy_pct:.1f}%",
            f"Speed          : {m.wpm:.1f} WPM",
            f"Words Squished : {m.squished}   Max Streak {m.max_streak}",
        ]
        for idx, line in enumerate(lines):
            self._text(self.font_body, line, S.INK_DARK, center=(panel.centerx, panel.y + 128 + idx * 30))
        b = self.layout_buttons()
        self._button(b["retry"], "RETRY [SPACE]", S.INPUT_VALID, (72, 198, 106), font=self.font_body)
        self._button(b["bank"], "SWITCH BANK [B]", S.ACCENT_AMBER, (236, 172, 66), font=self.font_small)
        self._button(b["menu"], "MENU [Q]", S.ACCENT_TEAL, (56, 164, 172), font=self.font_body)

    def draw_how_to_play(self):
        self.draw_dim_overlay(190)
        p = self.HOWTO_PANEL
        self._panel(p, S.ACCENT_AMBER)
        first = self.howto_pending_start
        self._text(self.font_hero, "HOW TO PLAY", S.INK_DARK, center=(p.centerx, p.y + 34))
        self._text(self.font_small, "Welcome! Quick briefing before your first run." if first
                   else "Protect the matcha. Type clean. Type fast.", S.INK_MUTED, center=(p.centerx, p.y + 62))
        lx, rx, colw = p.x + 26, p.x + 444, 394

        def section(x, y, title, lines, h):
            box = pygame.Rect(x, y, colw, h)
            pygame.draw.rect(self.canvas, (242, 235, 216), box, border_radius=10)
            pygame.draw.rect(self.canvas, (206, 196, 174), box, width=2, border_radius=10)
            self._text(self.font_body, title, S.MATCHA_DEEP, topleft=(x + 12, y + 8))
            wrapped = wrap_text(self.font_small, " ".join(lines), colw - 24) if lines else []
            for i, ln in enumerate(wrapped):
                self._text(self.font_small, ln, S.INK_DARK, topleft=(x + 12, y + 32 + i * 17))
            return box

        # 1. Type / tap
        b1 = section(lx, p.y + 82, "1. TYPE OR TAP THE WORDS", [
            "Each ant carries an IT word. Type it, or tap the keys",
            "of the on-screen 88-key board. The last letter squishes",
            "the ant before it reaches the Matcha Mug.",
        ], 136)
        pill = pygame.Rect(b1.x + 120, b1.bottom - 34, 120, 24)
        pygame.draw.rect(self.canvas, (36, 32, 30), pill, border_radius=8)
        pygame.draw.rect(self.canvas, S.INPUT_VALID, pill, width=2, border_radius=8)
        typed = self.font_body.render("SUB", True, (118, 242, 148))
        rest = self.font_body.render("NET", True, (245, 240, 228))
        tx = pill.centerx - (typed.get_width() + rest.get_width()) // 2
        self.canvas.blit(typed, (tx, pill.y + 3))
        self.canvas.blit(rest, (tx + typed.get_width(), pill.y + 3))

        # 2. Mistype
        b2 = section(lx, p.y + 228, "2. MISTYPE = START OVER", [
            "A wrong letter wipes the word you were typing back to",
            "empty and resets your streak. Accuracy first!",
        ], 118)
        bad = pygame.Rect(b2.x + 60, b2.bottom - 32, 110, 24)
        pygame.draw.rect(self.canvas, (36, 32, 30), bad, border_radius=8)
        pygame.draw.rect(self.canvas, S.INPUT_INVALID, bad, width=2, border_radius=8)
        self._text(self.font_body, "SUBX", (238, 104, 104), center=bad.center)
        self._text(self.font_body, "→", S.INK_DARK, center=(bad.right + 22, bad.centery))
        empty = pygame.Rect(bad.right + 40, bad.y, 110, 24)
        pygame.draw.rect(self.canvas, (36, 32, 30), empty, border_radius=8)
        self._text(self.font_small, "(empty)", (190, 186, 176), center=empty.center)

        # 3. Ants
        b3 = section(lx, p.y + 356, "3. KNOW YOUR ANTS", [], 148)
        ants = [("worker", "WORKER", "basic"), ("scout", "SCOUT", "fast"),
                ("tank", "TANK", "2 words"), ("exploder", "EXPLODING", "blasts area")]
        for i, (arch, name, note) in enumerate(ants):
            ax = b3.x + 50 + i * 96
            ant = Ant("X", arch, y_pos=b3.y + 66)
            # Walk in place: legs cycle at the ant's real (slowed) gait, plus a gentle 6 px shuffle
            ant.phase = self.time * ant.speed * 0.28
            ant.x = ax + math.sin(self.time * 1.2 + i) * 6
            ant.y = b3.y + 66 + math.sin(ant.phase * 0.45) * 1.5
            self._draw_cutscene_ant(ant)
            self._text(self.font_small, name, S.INK_DARK, center=(ax - 4, b3.y + 98))
            self._text(self.font_small, note, S.INK_MUTED, center=(ax - 4, b3.y + 116))

        # 4. Skills
        b4 = section(rx, p.y + 82, "4. ACTIVE SKILLS (press or tap F1-F3)", [], 160)
        for i, sp in enumerate(S.SKILLS):
            y = b4.y + 36 + i * 40
            kr = pygame.Rect(b4.x + 12, y, 44, 32)
            face = tuple(min(255, int(c * 0.55 + 255 * 0.45)) for c in sp["color"])
            pygame.draw.rect(self.canvas, sp["color"], kr, border_radius=6)
            pygame.draw.rect(self.canvas, face, kr.inflate(-6, -8).move(0, -1), border_radius=5)
            self._text(self.font_small, f"F{i + 1}", S.KEY_TEXT, center=kr.center)
            self._text(self.font_small, f"{sp['name']}  (unlock Lv {sp['unlock']})", S.INK_DARK, topleft=(kr.right + 10, y + 1))
            self._text(self.font_small, sp["desc"], S.INK_MUTED, topleft=(kr.right + 10, y + 17))

        # 5. Controls
        b5 = section(rx, p.y + 254, "5. CONTROLS", [], 250)
        ctrl = [("SPACE", "Retry after Game Over"), ("ESC", "Pause menu"),
                ("ENTER", "Submit typed word (optional)"), ("BKSP", "Delete one letter"),
                ("CTRL+M", "Mute (or click the Notepad)"), ("MOUSE", "Click/tap buttons & keys")]
        for i, (k, desc) in enumerate(ctrl):
            y = b5.y + 36 + i * 34
            kr = pygame.Rect(b5.x + 12, y, 72, 26)
            pygame.draw.rect(self.canvas, S.KEY_ACTIVE_BEVEL, kr, border_radius=5)
            pygame.draw.rect(self.canvas, S.KEY_ACTIVE_FACE, kr.inflate(-4, -6).move(0, -1), border_radius=4)
            self._text(self.font_small, k, S.KEY_TEXT, center=kr.center)
            self._text(self.font_small, desc, S.INK_DARK, midleft=(kr.right + 10, kr.centery))

        close = self.layout_buttons()["close"]
        self._button(close, "GOT IT! START [ENTER]" if first else "BACK [ESC]", S.INPUT_VALID, (72, 198, 106),
                     font=self.font_body)

    # ------------------------------------------------------------------
    def draw(self):
        self.canvas.blit(self.desk.surface, (0, 0))
        st = self.state
        if st in (self.STATE_INTRO, self.STATE_VICTORY):
            self.draw_cutscene()
        elif st == self.STATE_CREDITS:
            self.draw_credits()
        else:
            self.draw_game_scene()
            if st == self.STATE_MENU:
                self.draw_menu()
            elif st == self.STATE_MODE_SELECT:
                self.draw_mode_select()
            elif st == self.STATE_SETTINGS:
                self.draw_settings()
            elif st == self.STATE_HOW_TO_PLAY:
                self.draw_how_to_play()
            elif st == self.STATE_SHOP:
                self.draw_shop()
            elif st == self.STATE_PAUSED:
                self.draw_pause_modal()
            elif st == self.STATE_GAME_OVER:
                self.draw_game_over_modal()

        shake_x = shake_y = 0
        if self.screen_shake_timer > 0:
            amp = 6.0 * min(1.0, self.screen_shake_timer / 0.45)
            shake_x = int(round(math.sin(self.screen_shake_timer * 85.0) * amp))
            shake_y = int(round(math.cos(self.screen_shake_timer * 74.0) * amp))
        self.present(shake_x, shake_y)

    def present(self, shake_x: int = 0, shake_y: int = 0):
        """Scale the 960x640 virtual canvas into the window, centered with letter/pillarboxing."""
        self.update_viewport()  # cheap; keeps mapping right after any OS-level resize
        self.screen.fill((18, 12, 8))
        if abs(self.scale - 1.0) < 1e-6:
            self.screen.blit(self.virtual_surface, (self.offset_x + shake_x, self.offset_y + shake_y))
        else:
            size = (max(1, int(round(S.WIDTH * self.scale))), max(1, int(round(S.HEIGHT * self.scale))))
            scaled = pygame.transform.smoothscale(self.virtual_surface, size)
            self.screen.blit(scaled, (self.offset_x + int(shake_x * self.scale),
                                      self.offset_y + int(shake_y * self.scale)))
        pygame.display.flip()

    def run(self):
        while True:
            dt = min(0.05, self.clock.tick(S.FPS) / 1000.0)
            self.handle_events()
            self.update(dt)
            self.draw()


if __name__ == "__main__":
    AntSwarmGame().run()
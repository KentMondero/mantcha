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
    STATE_LEVEL_CLEAR = "LEVEL_CLEAR"
    STATE_SHOP = "SHOP"
    STATE_PAUSED = "PAUSED"
    STATE_GAME_OVER = "GAME_OVER"
    STATE_VICTORY = "VICTORY"
    STATE_CREDITS = "CREDITS"

    STUDENT_NAME = "JUN"

    INTRO_BEATS = [
        {"speaker": "JUN", "expression": "happy", "scene": "calm",
         "line": "Finally home. Notes out, laptop on, and a fresh cup of sweet matcha latte right beside me."},
        {"speaker": "JUN", "expression": "neutral", "scene": "calm",
         "line": "Twenty modules to review before finals... okay. Deep breath. Time to focus."},
        {"speaker": "JUN", "expression": "worried", "scene": "scout",
         "line": "...Huh? Something just moved next to my mug."},
        {"speaker": "JUN", "expression": "shocked", "scene": "swarm",
         "line": "ANTS?! A whole swarm, drawn by the sugar, marching straight for my matcha!"},
        {"speaker": "JUN", "expression": "determined", "scene": "swarm",
         "line": "They're crawling all over my notes. I can't study like this!"},
        {"speaker": "NARRATOR", "expression": "determined", "scene": "swarm",
         "line": "Help him kill all the ants… "},
    ]

    VICTORY_BEATS = [
        {"speaker": "JUN", "expression": "shocked", "scene": "peace",
         "line": "The queen is down... and the last of the swarm is gone. Is it really over?"},
        {"speaker": "JUN", "expression": "happy", "scene": "peace",
         "line": "Look at this desk. Spotless! And my matcha survived. Not a single ant in it."},
        {"speaker": "NARRATOR", "expression": "happy", "scene": "peace",
         "line": "With the colony defeated, the desk finally fell quiet. Only the soft click of keys remained."},
        {"speaker": "JUN", "expression": "determined", "scene": "peace",
         "line": "Okay. Assignments, here I come. One sip of matcha... and type."},
        {"speaker": "NARRATOR", "expression": "happy", "scene": "peace",
         "line": "He studied in peace, sipping matcha, and finished every last assignment before sunrise."},
        {"speaker": "JUN", "expression": "happy", "scene": "peace",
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
        self.screen = pygame.display.set_mode((S.WIDTH, S.HEIGHT))
        self.canvas = pygame.Surface((S.WIDTH, S.HEIGHT))
        pygame.display.set_caption(S.TITLE)
        self.clock = pygame.time.Clock()

        self.settings = SettingsStore(settings_path)
        self.desk = DeskBackground()
        self.notepad = NotepadHUD()
        self.boss_screen = BossTerminalScreen()
        self.mug = MatchaMug()
        self.keyboard = MechanicalKeyboard()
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

        # Menus
        self.menu_buttons: dict[str, pygame.Rect] = {}
        self.settings_rows: list[tuple[str, pygame.Rect]] = []
        self.settings_cursor = 0
        self.shop_cursor = 0
        self.shop_rows: list[pygame.Rect] = []
        self.shop_continue_btn = pygame.Rect(0, 0, 0, 0)
        self.next_level_btn = pygame.Rect(0, 0, 0, 0)
        self.credits_scroll = 0.0
        self.credits_btn = pygame.Rect(0, 0, 0, 0)

        self.font_hero = pygame.font.SysFont("consolas", 34, bold=True)
        self.font_h2 = pygame.font.SysFont("consolas", 22, bold=True)
        self.font_vn = pygame.font.SysFont("consolas", 19, bold=True)
        self.font_body = pygame.font.SysFont("consolas", 16, bold=True)
        self.font_small = pygame.font.SysFont("consolas", 13, bold=True)

    # ==================================================================
    # State transitions
    # ==================================================================
    def set_mode(self, mode: str):
        if mode in (S.MODE_STORY, S.MODE_ENDLESS):
            self.selected_mode = mode
            self.settings.set("mode", mode)

    def start_selected_mode(self):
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
        self.state = self.STATE_PLAYING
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
        self.state = self.STATE_INTRO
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
        self.state = self.STATE_VICTORY
        if hasattr(self.sound_mgr, "prepare_credits_bgm"):
            self.sound_mgr.prepare_credits_bgm()
        self._begin_cutscene("victory", self.VICTORY_BEATS)

    def start_credits(self):
        self.state = self.STATE_CREDITS
        self.credits_scroll = 0.0
        self.sound_mgr.play_bgm("credits")

    def exit_credits(self):
        self.state = self.STATE_MENU
        self.sound_mgr.play_bgm("cafe")

    def open_shop(self):
        self.state = self.STATE_SHOP
        self.shop_cursor = 0
        if self.manager.wave == S.STORY_LEVELS - 1 and hasattr(self.sound_mgr, "prepare_credits_bgm"):
            self.sound_mgr.prepare_credits_bgm()

    def leave_shop(self):
        self.manager.advance_story_level()
        self.state = self.STATE_PLAYING

    def continue_next_level(self):
        self.manager.advance_to_next_wave()
        self.state = self.STATE_PLAYING

    def retry(self):
        if self.manager.is_story:
            self.manager.retry_from_checkpoint()
            self.state = self.STATE_PLAYING
            self.sound_mgr.play("wave")
        else:
            self.start_gameplay(S.MODE_ENDLESS)

    def go_menu(self):
        self.state = self.STATE_MENU
        self.sound_mgr.play_bgm("cafe")

    def open_settings(self):
        self.state = self.STATE_SETTINGS
        self.settings_cursor = 0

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
    # Input
    # ==================================================================
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.handle_click(event.pos)
            if event.type == pygame.KEYDOWN:
                self.handle_key(event)

    def _toggle_all_audio(self):
        self.sound_mgr.toggle_mute()
        self.settings.set("sfx_muted", bool(self.sound_mgr.sfx_muted))
        self.settings.set("bgm_muted", bool(self.sound_mgr.bgm_muted))

    def handle_click(self, pos):
        st = self.state
        if st == self.STATE_MENU:
            for name, rect in self.menu_buttons.items():
                if rect.collidepoint(pos):
                    self.sound_mgr.play_keystroke()
                    if name == "story":
                        self.set_mode(S.MODE_STORY)
                    elif name == "endless":
                        self.set_mode(S.MODE_ENDLESS)
                    elif name == "start":
                        self.start_selected_mode()
                    elif name == "settings":
                        self.open_settings()
                    return
        elif st == self.STATE_SETTINGS:
            for idx, (_key, rect) in enumerate(self.settings_rows):
                if rect.collidepoint(pos):
                    self.settings_cursor = idx
                    self.activate_settings_row(idx)
                    return
        elif st in (self.STATE_INTRO, self.STATE_VICTORY):
            if self.vn_skip_btn.collidepoint(pos):
                self.skip_cutscene()
            else:
                self.handle_cutscene_advance()
        elif st == self.STATE_SHOP:
            if self.shop_continue_btn.collidepoint(pos):
                self.leave_shop()
                return
            for idx, rect in enumerate(self.shop_rows):
                if rect.collidepoint(pos):
                    self.shop_cursor = idx
                    self.manager.buy_upgrade(S.SHOP_ITEMS[idx]["key"])
                    return
        elif st == self.STATE_LEVEL_CLEAR:
            if self.next_level_btn.collidepoint(pos):
                self.continue_next_level()
        elif st == self.STATE_CREDITS:
            if self.credits_btn.collidepoint(pos):
                self.exit_credits()
        elif st == self.STATE_PLAYING and self.notepad.rect.collidepoint(pos):
            self._toggle_all_audio()

    def handle_key(self, event):
        key = event.key
        ctrl = bool(pygame.key.get_mods() & pygame.KMOD_CTRL)
        self.keyboard.trigger_key_code(key)
        st = self.state

        if st == self.STATE_MENU:
            if key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
                self.set_mode(S.MODE_ENDLESS if self.selected_mode == S.MODE_STORY else S.MODE_STORY)
                self.sound_mgr.play_keystroke()
            elif key in (pygame.K_1, pygame.K_KP1):
                self.set_mode(S.MODE_STORY)
            elif key in (pygame.K_2, pygame.K_KP2):
                self.set_mode(S.MODE_ENDLESS)
            elif key == pygame.K_s:
                self.open_settings()
            elif key == pygame.K_m:
                self._toggle_all_audio()
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.start_selected_mode()

        elif st == self.STATE_SETTINGS:
            n = len(self.settings_rows) or 12
            num_keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6]
            if key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.state = self.STATE_MENU
            elif key in (pygame.K_UP, pygame.K_LEFT):
                self.settings_cursor = (self.settings_cursor - 1) % n
            elif key in (pygame.K_DOWN, pygame.K_RIGHT, pygame.K_TAB):
                self.settings_cursor = (self.settings_cursor + 1) % n
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.activate_settings_row(self.settings_cursor)
            elif key in num_keys:
                idx = num_keys.index(key)
                self.settings_cursor = idx
                self.activate_settings_row(idx)

        elif st in (self.STATE_INTRO, self.STATE_VICTORY):
            if key == pygame.K_m and ctrl:
                self._toggle_all_audio()
            elif key == pygame.K_ESCAPE:
                self.skip_cutscene()
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.handle_cutscene_advance()

        elif st == self.STATE_PLAYING:
            m = self.manager
            if key == pygame.K_ESCAPE:
                self.state = self.STATE_PAUSED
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
                if event.unicode and (event.unicode.isalpha() or event.unicode in (" ", ".")):
                    hit, kw = m.handle_character_input(event.unicode)
                    if hit and kw:
                        self.keyboard.trigger_word_flash(kw, True)
                        self._shake(0.25)
            elif event.unicode and event.unicode.isalnum():
                killed, completed = m.handle_character_input(event.unicode)
                if killed and completed:
                    self.keyboard.trigger_word_flash(completed, True)

        elif st == self.STATE_LEVEL_CLEAR:
            if key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.continue_next_level()
            elif key == pygame.K_m:
                self._toggle_all_audio()
            elif key == pygame.K_r:
                self.start_gameplay(S.MODE_ENDLESS)
            elif key == pygame.K_q:
                self.go_menu()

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
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.shop_cursor >= n:
                    self.leave_shop()
                else:
                    self.manager.buy_upgrade(S.SHOP_ITEMS[self.shop_cursor]["key"])
            elif key in (pygame.K_SPACE, pygame.K_c):
                self.leave_shop()
            elif key == pygame.K_m:
                self._toggle_all_audio()

        elif st == self.STATE_PAUSED:
            if key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER):
                self.state = self.STATE_PLAYING
            elif key == pygame.K_m:
                self._toggle_all_audio()
            elif key == pygame.K_r:
                self.retry()
            elif key == pygame.K_q:
                self.go_menu()

        elif st == self.STATE_GAME_OVER:
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_r):
                self.retry()
            elif key == pygame.K_n and self.manager.is_story:
                self.start_selected_mode()
            elif key == pygame.K_m:
                self._toggle_all_audio()
            elif key in (pygame.K_ESCAPE, pygame.K_q):
                self.go_menu()

        elif st == self.STATE_CREDITS:
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                self.exit_credits()

    # ------------------------------------------------------------------
    # Settings rows: 0-5 categories, then toggles, then Back
    # ------------------------------------------------------------------
    SETTINGS_TOGGLES = [
        ("sfx_muted", "Sound Effects", True),
        ("bgm_muted", "Background Music", True),
        ("show_metrics", "HUD: Show ACC / WPM", False),
        ("streak_popups", "HUD: Streak Pop-ups", False),
        ("screen_shake", "HUD: Screen Shake", False),
    ]

    def settings_row_keys(self) -> list[str]:
        return [f"cat:{c}" for c in S.CATEGORIES] + [k for k, _l, _i in self.SETTINGS_TOGGLES] + ["back"]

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
        elif key == "back":
            self.state = self.STATE_MENU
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

        if self.state in (self.STATE_INTRO, self.STATE_VICTORY):
            self._update_cutscene(dt)
        elif self.state == self.STATE_PLAYING:
            self._update_playing(dt)
        elif self.state == self.STATE_CREDITS:
            self.credits_scroll += dt * self.CREDITS_SPEED

    def _update_playing(self, dt: float):
        m = self.manager
        breached, game_over, level_cleared = m.update(dt)
        for ev in m.pop_events():
            if ev == "explosion":
                self._shake(0.3)
            elif ev == "shield_block":
                self.mug.ripple_timer = 0.85
            elif ev == "boss_spawn":
                self._shake(0.35)
        if breached:
            self.mug.trigger_breach()
            self._shake(0.45)
        if game_over:
            self.new_record = self.highscores.submit_score(m.category, m.score, m.mode)
            self.state = self.STATE_GAME_OVER
        elif level_cleared:
            if m.is_story:
                if m.story_complete:
                    self.start_victory()
                else:
                    self.open_shop()
            else:
                self.state = self.STATE_LEVEL_CLEAR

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
        hovered = rect.collidepoint(pygame.mouse.get_pos())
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
        prefix = "" if m.is_boss_wave else m.typed_text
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
        if m.wave_banner_timer <= 0:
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
        panel = pygame.Rect(140, 30, 680, 580)
        self._panel(panel, S.ACCENT_AMBER)
        self.menu_buttons.clear()

        self._text(self.font_hero, "MantCHA", S.INK_DARK, center=(panel.centerx, panel.y + 38))
        self._text(self.font_small, "Type fast. Squish ants. Save the matcha. Survive finals week.",
                   S.INK_MUTED, center=(panel.centerx, panel.y + 68))

        cards = [
            ("story", S.MODE_STORY, "STORY MODE", ["20 levels, boss on each", "Boss countdown timer",
                                                   "Coins + Upgrade Shop", "VN intro, ending & credits"]),
            ("endless", S.MODE_ENDLESS, "ENDLESS MODE", ["Classic infinite survival", "Boss every 5 waves",
                                                          "Chase score & WPM", "No shop, pure typing"]),
        ]
        for i, (btn, mode, title, lines) in enumerate(cards):
            r = pygame.Rect(panel.x + 30 + i * 318, panel.y + 92, 302, 178)
            self.menu_buttons[btn] = r
            sel = self.selected_mode == mode
            hov = r.collidepoint(pygame.mouse.get_pos())
            bg = (236, 246, 226) if sel else ((244, 238, 222) if hov else (238, 230, 212))
            pygame.draw.rect(self.canvas, bg, r, border_radius=12)
            pygame.draw.rect(self.canvas, S.MATCHA_DEEP if sel else (196, 186, 166), r,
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

        # How-to strip
        tips = [
            ("ABC", "Type the word on an ant to squish it. Tanks take 2 words."),
            ("!!", "Exploders blast nearby ants. Thieves rush in pairs."),
            ("F1", "F1 Matcha Splash  F2 Espresso Shot  F3 Sugar Shield"),
            ("0s", "Kill each Boss before its countdown reaches 0.0s!"),
        ]
        for i, (icon, tip) in enumerate(tips):
            y = panel.y + 290 + i * 38
            kr = pygame.Rect(panel.x + 34, y, 46, 30)
            pygame.draw.rect(self.canvas, S.KEY_ACTIVE_BEVEL, kr, border_radius=6)
            pygame.draw.rect(self.canvas, S.KEY_ACTIVE_FACE, kr.inflate(-6, -8), border_radius=5)
            self._text(self.font_small, icon, S.KEY_TEXT, center=kr.center)
            self._text(self.font_body, tip, S.INK_DARK, midleft=(kr.right + 14, kr.centery))

        cat = S.CATEGORY_LABELS[self.settings.get("category")]
        self._text(self.font_small, f"Word bank: {cat}  ·  change categories & audio in Settings",
                   S.INK_MUTED, center=(panel.centerx, panel.y + 452))

        start = pygame.Rect(panel.x + 70, panel.bottom - 98, 330, 50)
        sett = pygame.Rect(panel.x + 420, panel.bottom - 98, 190, 50)
        self.menu_buttons["start"] = start
        self.menu_buttons["settings"] = sett
        self._button(start, f"START {('STORY' if self.selected_mode == S.MODE_STORY else 'ENDLESS')} ▶",
                     S.INPUT_VALID, (72, 198, 106))
        self._button(sett, "SETTINGS", S.ACCENT_TEAL, (56, 164, 172))
        self._text(self.font_small, "[←/→] Mode   [ENTER] Start   [S] Settings   [M] Mute",
                   S.INK_MUTED, center=(panel.centerx, panel.bottom - 26))

    def draw_settings(self):
        self.draw_dim_overlay()
        panel = pygame.Rect(150, 30, 660, 580)
        self._panel(panel, S.ACCENT_TEAL)
        self._text(self.font_hero, "SETTINGS", S.INK_DARK, center=(panel.centerx, panel.y + 36))
        self.settings_rows = []
        mouse = pygame.mouse.get_pos()

        self._text(self.font_body, "WORD CATEGORIES  (keys 1-6)", S.INK_DARK, topleft=(panel.x + 30, panel.y + 70))
        btn_w, btn_h = 192, 50
        for idx, cat in enumerate(S.CATEGORIES):
            r = pygame.Rect(panel.x + 30 + (idx % 3) * (btn_w + 12), panel.y + 96 + (idx // 3) * (btn_h + 10), btn_w, btn_h)
            self.settings_rows.append((f"cat:{cat}", r))
            selected = self.settings.get("category") == cat
            focus = self.settings_cursor == idx
            ccol = S.CATEGORY_COLORS[cat]
            pygame.draw.rect(self.canvas, ccol if selected else (234, 226, 206), r, border_radius=8)
            border = (40, 36, 32) if selected else (190, 180, 160)
            pygame.draw.rect(self.canvas, border, r, width=3 if selected else 2, border_radius=8)
            if focus or r.collidepoint(mouse):
                pygame.draw.rect(self.canvas, S.ACCENT_AMBER, r.inflate(6, 6), width=2, border_radius=10)
            name_col = (255, 255, 255) if selected else S.INK_DARK
            self._text(self.font_small, f"{idx + 1}. {S.CATEGORY_LABELS[cat]}", name_col, center=(r.centerx, r.y + 17))
            best = self.highscores.get_best(cat)
            sbest = self.highscores.get_best(cat, S.MODE_STORY)
            self._text(self.font_small, f"E:{best:05d}  S:{sbest:05d}",
                       (240, 240, 240) if selected else S.INK_MUTED, center=(r.centerx, r.y + 35))

        self._text(self.font_body, "AUDIO & HUD", S.INK_DARK, topleft=(panel.x + 30, panel.y + 222))
        for j, (key, label, inverted) in enumerate(self.SETTINGS_TOGGLES):
            idx = len(S.CATEGORIES) + j
            r = pygame.Rect(panel.x + 30, panel.y + 248 + j * 44, panel.w - 60, 38)
            self.settings_rows.append((key, r))
            focus = self.settings_cursor == idx
            hov = r.collidepoint(mouse)
            pygame.draw.rect(self.canvas, (240, 233, 214) if not (focus or hov) else (246, 236, 200), r, border_radius=8)
            pygame.draw.rect(self.canvas, S.ACCENT_AMBER if focus else (206, 196, 174), r, width=2, border_radius=8)
            self._text(self.font_body, label, S.INK_DARK, midleft=(r.x + 16, r.centery))
            on = not self.settings.get(key) if inverted else bool(self.settings.get(key))
            sw = pygame.Rect(r.right - 86, r.y + 7, 70, 24)
            pygame.draw.rect(self.canvas, S.INPUT_VALID if on else (170, 160, 150), sw, border_radius=12)
            knob_x = sw.right - 12 if on else sw.x + 12
            pygame.draw.circle(self.canvas, (255, 255, 255), (knob_x, sw.centery), 10)
            self._text(self.font_small, "ON" if on else "OFF", (255, 255, 255),
                       center=(sw.x + 22 if on else sw.right - 24, sw.centery))

        back = pygame.Rect(panel.centerx - 130, panel.bottom - 82, 260, 46)
        self.settings_rows.append(("back", back))
        self._button(back, "BACK [ESC]", S.ACCENT_TEAL, (56, 164, 172),
                     selected=self.settings_cursor == len(self.settings_rows) - 1)
        self._text(self.font_small, "[↑/↓] Move  [ENTER] Toggle/Select  [1-6] Category  — saved to " + S.SETTINGS_FILE,
                   S.INK_MUTED, center=(panel.centerx, panel.bottom - 20))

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
        hov = self.vn_skip_btn.collidepoint(pygame.mouse.get_pos())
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
        hov = self.vn_next_btn.collidepoint(pygame.mouse.get_pos())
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
            ("row", "Jun - the student who just wanted to study"),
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

        self.credits_btn = pygame.Rect(S.WIDTH // 2 - 190, S.HEIGHT - 58, 380, 42)
        self._button(self.credits_btn, "[ENTER / ESC] MAIN MENU", S.INPUT_VALID, (72, 198, 106), font=self.font_body)

    # ------------------------------------------------------------------
    # Modals
    # ------------------------------------------------------------------
    def draw_shop(self):
        m = self.manager
        self.draw_dim_overlay()
        panel = pygame.Rect(140, 22, 680, 596)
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

        self.shop_rows = []
        mouse = pygame.mouse.get_pos()
        for i, item in enumerate(S.SHOP_ITEMS):
            r = pygame.Rect(panel.x + 24, panel.y + 92 + i * 64, panel.w - 48, 56)
            self.shop_rows.append(r)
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
        self.shop_continue_btn = pygame.Rect(panel.centerx - 170, panel.bottom - 80, 340, 44)
        self._button(self.shop_continue_btn, "NEXT LEVEL [SPACE] ▶", S.INPUT_VALID, (72, 198, 106),
                     selected=self.shop_cursor == len(S.SHOP_ITEMS))
        self._text(self.font_small, "[1-6] Buy   [↑/↓ + ENTER] Select   [SPACE] Continue   [M] Mute",
                   S.INK_MUTED, center=(panel.centerx, panel.bottom - 20))

    def draw_level_clear_modal(self):
        m = self.manager
        self.draw_dim_overlay()
        panel = pygame.Rect(230, 118, 500, 412)
        border_col = S.BOSS_CRIMSON if m.is_boss_wave else S.INPUT_VALID
        self._panel(panel, border_col)
        heading = f"BOSS WAVE {m.wave} CLEARED!" if m.is_boss_wave else f"WAVE {m.wave} COMPLETE!"
        self._text(self.font_h2, heading, border_col, center=(panel.centerx, panel.y + 42))
        nxt = m.wave + 1
        next_is_boss = nxt % S.BOSS_INTERVAL == 0
        sub = f"WARNING: BOSS FIGHT AHEAD ON WAVE {nxt}!" if next_is_boss else f"Up Next: Wave {nxt} ({6 + (nxt - 1) * 2} Ants)"
        self._text(self.font_small, sub, S.BOSS_CRIMSON if next_is_boss else S.INK_MUTED, center=(panel.centerx, panel.y + 72))
        lines = [
            f"Current Score  : {m.score:05d}",
            f"Wave Squished  : {m.wave_squished_this_level} / {m.wave_spawn_limit}",
            f"Lives Left     : {m.lives} / {m.max_lives}",
            f"Accuracy       : {m.accuracy_pct:.1f}%",
            f"Typing Speed   : {m.wpm:.1f} WPM",
            f"Current Streak : {m.streak} (x{m.streak_multiplier:.1f})",
        ]
        for idx, line in enumerate(lines):
            self._text(self.font_body, line, S.INK_DARK, center=(panel.centerx, panel.y + 108 + idx * 29))
        self.next_level_btn = pygame.Rect(panel.centerx - 165, panel.bottom - 94, 330, 42)
        self._button(self.next_level_btn, "NEXT WAVE [ENTER]", S.INPUT_VALID, (72, 198, 106))
        self._text(self.font_small, "[ENTER] Next  [M] Mute  [R] Restart  [Q] Menu", S.INK_MUTED,
                   center=(panel.centerx, panel.bottom - 28))

    def draw_pause_modal(self):
        m = self.manager
        self.draw_dim_overlay()
        panel = pygame.Rect(250, 145, 460, 340)
        self._panel(panel, S.ACCENT_TEAL)
        self._text(self.font_hero, "PAUSED", S.INK_DARK, center=(panel.centerx, panel.y + 44))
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
            self._text(self.font_body, line, S.INK_DARK, center=(panel.centerx, panel.y + 98 + idx * 30))
        retry = "[R] Retry Level" if m.is_story else "[R] Restart"
        self._text(self.font_small, f"[ESC] Resume  [M] Mute  {retry}  [Q] Menu", S.INK_MUTED,
                   center=(panel.centerx, panel.bottom - 30))

    def draw_game_over_modal(self):
        m = self.manager
        self.draw_dim_overlay()
        panel = pygame.Rect(220, 112, 520, 420)
        self._panel(panel, S.INPUT_INVALID)
        self._text(self.font_hero, "GAME OVER", S.INPUT_INVALID, center=(panel.centerx, panel.y + 40))
        self._text(self.font_small, m.game_over_reason or "", S.INK_MUTED, center=(panel.centerx, panel.y + 72))
        if self.new_record and m.score > 0:
            self._text(self.font_body, "★ NEW HIGH SCORE! ★", S.ACCENT_AMBER, center=(panel.centerx, panel.y + 96))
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
            self._text(self.font_body, line, S.INK_DARK, center=(panel.centerx, panel.y + 132 + idx * 32))
        ctrl = ("[ENTER/R] Retry Level   [N] New Run   [Q] Menu" if m.is_story
                else "[ENTER/R] Play Again   [Q] Menu")
        self._text(self.font_small, ctrl, S.INK_MUTED, center=(panel.centerx, panel.bottom - 30))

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
            elif st == self.STATE_SETTINGS:
                self.draw_settings()
            elif st == self.STATE_LEVEL_CLEAR:
                self.draw_level_clear_modal()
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
        self.screen.fill((36, 24, 14))
        self.screen.blit(self.canvas, (shake_x, shake_y))
        pygame.display.flip()

    def run(self):
        while True:
            dt = min(0.05, self.clock.tick(S.FPS) / 1000.0)
            self.handle_events()
            self.update(dt)
            self.draw()


if __name__ == "__main__":
    AntSwarmGame().run()

import json
import math
import os
import random
import settings as S
from audio import SoundManager
from entities import Ant, ExplosionEffect, SplatEffect
from words import pick_boss_challenge, pick_random_word, pick_story_boss


# ======================================================================
# Persistence
# ======================================================================
class HighScoreManager:
    """
    Best scores per IT/Tech category in highscore.json.
    Endless scores stay at top level (backward compatible); Story scores live under "STORY".
    """

    def __init__(self, filepath: str = S.HIGHSCORE_FILE):
        self.filepath = filepath
        self.scores = {cat: 0 for cat in S.CATEGORIES}
        self.story_scores = {cat: 0 for cat in S.CATEGORIES}
        self.load()

    def load(self):
        if not os.path.exists(self.filepath):
            self.save()
            return
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for cat in S.CATEGORIES:
                    self.scores[cat] = int(data.get(cat, 0))
                story = data.get("STORY", {})
                if isinstance(story, dict):
                    for cat in S.CATEGORIES:
                        self.story_scores[cat] = int(story.get(cat, 0))
        except (OSError, ValueError, TypeError):
            self.scores = {cat: 0 for cat in S.CATEGORIES}
            self.story_scores = {cat: 0 for cat in S.CATEGORIES}

    def save(self):
        try:
            data = dict(self.scores)
            data["STORY"] = dict(self.story_scores)
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass

    def _table(self, mode: str) -> dict[str, int]:
        return self.story_scores if mode == S.MODE_STORY else self.scores

    def get_best(self, category: str, mode: str = S.MODE_ENDLESS) -> int:
        return self._table(mode).get(category, 0)

    def submit_score(self, category: str, score: int, mode: str = S.MODE_ENDLESS) -> bool:
        table = self._table(mode)
        if score > table.get(category, 0):
            table[category] = score
            self.save()
            return True
        return False


class SettingsStore:
    """
    Persists word category, preferred mode, SFX/BGM mute, HUD toggles, keyboard theme and the
    first-run `has_seen_tutorial` flag in settings_config.json (migrates legacy mantcha_settings.json).
    """

    BOOL_KEYS = ("sfx_muted", "bgm_muted", "show_metrics", "streak_popups", "screen_shake", "has_seen_tutorial",
                 "fullscreen")

    def __init__(self, filepath: str = S.SETTINGS_FILE):
        self.filepath = filepath
        self.data = dict(S.DEFAULT_SETTINGS)
        self.load()

    def load(self):
        source = self.filepath
        if not os.path.exists(source):
            legacy = os.path.join(os.path.dirname(self.filepath), S.LEGACY_SETTINGS_FILE)
            if os.path.basename(self.filepath) == S.SETTINGS_FILE and os.path.exists(legacy):
                source = legacy
            else:
                self.save()
                return
        try:
            with open(source, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, ValueError, TypeError):
            self.data = dict(S.DEFAULT_SETTINGS)
            return
        if not isinstance(raw, dict):
            return
        if raw.get("category") in S.CATEGORIES:
            self.data["category"] = raw["category"]
        if raw.get("mode") in (S.MODE_STORY, S.MODE_ENDLESS):
            self.data["mode"] = raw["mode"]
        theme = S.LEGACY_THEME_KEYS.get(raw.get("keyboard_theme"), raw.get("keyboard_theme"))
        if theme in S.KEYBOARD_THEMES:
            self.data["keyboard_theme"] = theme
        for key in self.BOOL_KEYS:
            if isinstance(raw.get(key), bool):
                self.data[key] = raw[key]
        if source != self.filepath:
            self.save()  # migrate legacy file

    def save(self):
        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
        except OSError:
            pass

    def get(self, key: str):
        return self.data.get(key, S.DEFAULT_SETTINGS.get(key))

    def set(self, key: str, value):
        self.data[key] = value
        self.save()

    def toggle(self, key: str) -> bool:
        self.set(key, not bool(self.get(key)))
        return self.data[key]


# ======================================================================
# Visual-novel dialogue (pure logic, renderer lives in main.py)
# ======================================================================
class DialogueSequence:
    """Typewriter dialogue beats: each beat = {speaker, line, expression}."""

    def __init__(self, beats: list[dict], chars_per_sec: float = 36.0):
        self.beats = beats
        self.cps = chars_per_sec
        self.idx = 0
        self.timer = 0.0
        self.chars_shown = 0
        self.finished = False

    @property
    def beat(self) -> dict:
        return self.beats[min(self.idx, len(self.beats) - 1)]

    @property
    def total_chars(self) -> int:
        return len(self.beat["line"])

    @property
    def is_typing(self) -> bool:
        return self.chars_shown < self.total_chars

    @property
    def is_last(self) -> bool:
        return self.idx >= len(self.beats) - 1

    @property
    def shown_text(self) -> str:
        return self.beat["line"][: self.chars_shown]

    def update(self, dt: float) -> int:
        """Advance typewriter; returns number of newly revealed chars."""
        if self.finished:
            return 0
        self.timer += dt
        before = self.chars_shown
        if self.is_typing:
            self.chars_shown = min(self.total_chars, int(self.timer * self.cps))
        return self.chars_shown - before

    def advance(self) -> str:
        """ENTER/NEXT: reveal full line first, then go to next beat. Returns 'reveal'|'next'|'done'."""
        if self.finished:
            return "done"
        if self.is_typing:
            self.chars_shown = self.total_chars
            return "reveal"
        if self.is_last:
            self.finished = True
            return "done"
        self.idx += 1
        self.timer = 0.0
        self.chars_shown = 0
        return "next"

    def skip(self):
        self.idx = len(self.beats) - 1
        self.chars_shown = self.total_chars
        self.finished = True


def streak_milestone_label(streak: int) -> str | None:
    """Pop-up label every 5 streak (5, 10, 15, 20, 25...)."""
    if streak <= 0 or streak % S.STREAK_STEP != 0:
        return None
    if streak >= 25:
        return f"{streak} STREAK! GODLIKE!"
    return S.STREAK_LABELS.get(streak, f"{streak} STREAK!")


# ======================================================================
# Core gameplay
# ======================================================================
class GameManager:
    """
    Story Mode: 20 levels, each = ant wave quota -> Giant Boss Ant with countdown timer -> Shop.
    Endless Mode: classic infinite waves with a boss every 5th wave.
    Also owns typing skills (F1-F3), exploding/thief ants, coins, upgrades and streak pop-ups.
    """

    def __init__(
        self,
        highscore_mgr: HighScoreManager,
        sound_mgr: SoundManager,
        mode: str = S.MODE_ENDLESS,
        category: str = "NETWORKING",
    ):
        self.highscore_mgr = highscore_mgr
        self.sound_mgr = sound_mgr
        self.category = category if category in S.CATEGORIES else "NETWORKING"
        self.mode = mode
        self.reset()

    # ------------------------------------------------------------------
    # Run lifecycle
    # ------------------------------------------------------------------
    def reset(self, mode: str | None = None):
        if mode is not None:
            self.mode = mode
        self.score = 0
        self.coins = 0
        self.upgrades = {item["key"]: 0 for item in S.SHOP_ITEMS if not item.get("consumable")}
        self.lives = self.max_lives
        self.squished = 0
        self.wave = 1
        self.levels_cleared = 0
        self.story_complete = False
        self.game_over_reason = ""

        self.streak = 0
        self.max_streak = 0
        self.total_keystrokes = 0
        self.accurate_keystrokes = 0
        self.valid_chars_submitted = 0
        self.elapsed_play_time = 0.0

        self.typed_buffer = ""
        self.ants: list[Ant] = []
        self.splats: list[SplatEffect] = []
        self.explosions: list[ExplosionEffect] = []
        self.events: list[str] = []

        # Skills
        self.skill_cooldowns = [0.0 for _ in S.SKILLS]
        self.slow_timer = 0.0
        self.shield_timer = 0.0

        # Streak pop-up
        self.streak_popup_text = ""
        self.streak_popup_timer = 0.0

        # Per-level quota tracking
        self.wave_spawn_limit = 0
        self.wave_spawned_count = 0
        self.wave_cleared_count = 0
        self.wave_squished_this_level = 0
        self.level_just_cleared = False
        self.wave_banner_timer = 1.6

        self._clear_boss_state()
        self.spawn_timer = 0.7
        self.feedback_text = ""
        self.feedback_color = S.INK_DARK
        self.feedback_timer = 0.0
        self.checkpoint: dict | None = None

        self._setup_wave(1)
        self._snapshot_checkpoint()

    def _clear_boss_state(self):
        self.is_boss_wave = False
        self.boss_number = 0
        self.boss_ant: Ant | None = None
        self.boss_text = ""
        self.boss_typed_index = 0
        self.boss_keyword_spans: list[tuple[int, int, str, bool]] = []
        self.boss_sentence_ends: list[int] = []
        self.boss_error_timer = 0.0
        self.boss_timer = 0.0
        self.boss_timer_max = 0.0
        self.boss_defeated = False
        self.boss_is_final = False
        self._last_tick_second = -1

    # ------------------------------------------------------------------
    # Derived stats
    # ------------------------------------------------------------------
    @property
    def is_story(self) -> bool:
        return self.mode == S.MODE_STORY

    @property
    def max_lives(self) -> int:
        return S.STARTING_LIVES + getattr(self, "upgrades", {}).get("max_lives", 0)

    @property
    def gain_multiplier(self) -> float:
        return 1.0 + 0.2 * self.upgrades.get("multiplier", 0)

    @property
    def blast_radius(self) -> float:
        return S.BLAST_BASE_RADIUS + S.BLAST_RADIUS_PER_TIER * self.upgrades.get("blast", 0)

    @property
    def streak_multiplier(self) -> float:
        steps = self.streak // 2
        return min(3.0, 1.0 + steps * 0.2)

    @property
    def accuracy_pct(self) -> float:
        if self.total_keystrokes == 0:
            return 100.0
        return (self.accurate_keystrokes / self.total_keystrokes) * 100.0

    @property
    def wpm(self) -> float:
        if self.elapsed_play_time < 1.0:
            return 0.0
        minutes = self.elapsed_play_time / 60.0
        return (self.valid_chars_submitted / 5.0) / minutes

    # Legacy name kept for older code/tests
    @property
    def typed_text(self) -> str:
        return self.typed_buffer

    @typed_text.setter
    def typed_text(self, value: str):
        self.typed_buffer = value

    def set_category(self, category: str):
        if category not in S.CATEGORIES:
            return
        self.category = category
        self.typed_buffer = ""

    def cycle_category(self):
        idx = S.CATEGORIES.index(self.category)
        self.set_category(S.CATEGORIES[(idx + 1) % len(S.CATEGORIES)])

    def pop_events(self) -> list[str]:
        ev, self.events = self.events, []
        return ev

    # ------------------------------------------------------------------
    # Level setup
    # ------------------------------------------------------------------
    @staticmethod
    def story_quota(level: int) -> int:
        return 6 + level

    def _speed_mult(self) -> float:
        if self.is_story:
            return 1.0 + (self.wave - 1) * 0.06
        return 1.0 + (self.wave - 1) * 0.08

    def _setup_wave(self, wave_num: int, keep_ants: bool = False):
        self.wave = wave_num
        # Endless is seamless: no center-screen wave banners at all
        self.wave_banner_timer = 1.8 if self.is_story else 0.0
        if not keep_ants:
            self.typed_buffer = ""
            self.ants.clear()
        self.wave_cleared_count = 0
        self.wave_squished_this_level = 0
        self.level_just_cleared = False
        self._clear_boss_state()

        if self.is_story:
            self.boss_number = wave_num
            self.wave_spawn_limit = self.story_quota(wave_num)
        elif wave_num % S.BOSS_INTERVAL == 0:
            self.boss_number = wave_num // S.BOSS_INTERVAL
            self._start_boss_phase()
            return
        else:
            # Fixed limited number of ants per wave (Wave 1 = 6, Wave 2 = 8, Wave 3 = 10...)
            self.wave_spawn_limit = 6 + (wave_num - 1) * 2

        self.wave_spawned_count = 0
        self.spawn_timer = 1.4
        if keep_ants and self.ants:
            # Continuous Endless flow: next wave keeps marching in on the regular spawn clock
            self.spawn_timer = min(self.spawn_timer, 0.9)
            return
        self.spawn_ant(start_x=60)
        if self.wave_spawned_count < self.wave_spawn_limit:
            self.spawn_ant(start_x=-45)

    def _start_boss_phase(self):
        """Spawn the Giant Boss Ant + paragraph + countdown timer."""
        if self.is_story:
            sentence_pairs = pick_story_boss(self.wave)
        else:
            sentence_pairs = pick_boss_challenge(self.boss_number)

        parts: list[str] = []
        spans: list[tuple[int, int, str, bool]] = []
        ends: list[int] = []
        cursor = 0
        for idx, (sentence, keyword) in enumerate(sentence_pairs):
            if idx > 0:
                parts.append(" ")
                cursor += 1
            kw_upper = keyword.upper()
            rel_idx = sentence.upper().find(kw_upper)
            if rel_idx != -1:
                spans.append((cursor + rel_idx, cursor + rel_idx + len(kw_upper), kw_upper, False))
                ends.append(cursor + len(sentence))
            parts.append(sentence)
            cursor += len(sentence)

        self.is_boss_wave = True
        self.boss_text = "".join(parts)
        self.boss_typed_index = 0
        self.boss_keyword_spans = spans
        self.boss_sentence_ends = ends
        self.boss_defeated = False
        self.boss_is_final = self.is_story and self.wave >= S.STORY_LEVELS
        self.typed_buffer = ""

        if not self.is_story:
            self.wave_spawn_limit = 1
            self.wave_spawned_count = 1

        boss_hp = max(2, len(spans))
        boss = Ant(
            target_word=spans[0][2] if spans else "BOSS",
            archetype="boss",
            y_pos=S.BOSS_Y,
            custom_hp=boss_hp,
        )
        boss.x = S.BOSS_START_X
        boss.is_final = self.boss_is_final
        if self.boss_is_final:
            boss.scale = 2.7
        self.boss_ant = boss
        self.ants.append(boss)

        self.boss_timer_max = self.compute_boss_time_limit()
        self.boss_timer = self.boss_timer_max
        self._last_tick_second = -1
        self.wave_banner_timer = 2.2 if self.is_story else 0.0
        self.sound_mgr.play("boss")
        self.events.append("boss_spawn")

    def compute_boss_time_limit(self) -> float:
        chars = max(1, len(self.boss_text))
        if self.is_story:
            cps = S.BOSS_TIMER_BASE_CPS + self.wave * S.BOSS_TIMER_CPS_PER_LEVEL
        else:
            cps = S.BOSS_TIMER_BASE_CPS + self.boss_number * 0.25
        bonus = S.BOSS_TIMER_UPGRADE_SECS * self.upgrades.get("boss_time", 0)
        return round(chars / cps + S.BOSS_TIMER_SLACK + bonus, 1)

    @property
    def boss_hp_bars(self) -> int:
        if not self.boss_ant:
            return 0
        return max(1, math.ceil(self.boss_ant.max_hp / S.BOSS_HP_PER_BAR))

    def advance_to_next_wave(self):
        self.sound_mgr.play("wave")
        self._setup_wave(self.wave + 1)
        if self.is_story:
            self._snapshot_checkpoint()

    # Story-mode alias for clarity
    def advance_story_level(self):
        self.advance_to_next_wave()

    # ------------------------------------------------------------------
    # Checkpoints (Story retry from level start)
    # ------------------------------------------------------------------
    _CKPT_KEYS = (
        "score", "coins", "squished", "levels_cleared", "max_streak", "total_keystrokes",
        "accurate_keystrokes", "valid_chars_submitted", "elapsed_play_time",
    )

    def _snapshot_checkpoint(self):
        snap = {k: getattr(self, k) for k in self._CKPT_KEYS}
        snap["upgrades"] = dict(self.upgrades)
        snap["wave"] = self.wave
        self.checkpoint = snap

    def retry_from_checkpoint(self):
        snap = self.checkpoint
        if not snap:
            self.reset()
            return
        for k in self._CKPT_KEYS:
            setattr(self, k, snap[k])
        self.upgrades = dict(snap["upgrades"])
        self.lives = self.max_lives
        self.streak = 0
        self.story_complete = False
        self.game_over_reason = ""
        self.skill_cooldowns = [0.0 for _ in S.SKILLS]
        self.slow_timer = self.shield_timer = 0.0
        self.splats.clear()
        self.explosions.clear()
        self.streak_popup_timer = 0.0
        self._setup_wave(snap["wave"])

    # ------------------------------------------------------------------
    # Typing input
    # ------------------------------------------------------------------
    def handle_character_input(self, char: str) -> tuple[bool, str]:
        """
        Live prefix lock-on. A correct letter extends typed_buffer (auto-squish on completion).
        STRICT MISTYPE: any letter that does not continue a valid prefix wipes typed_buffer back to "",
        resets the streak, plays the invalid thud and emits a crimson key-flash event.
        """
        if self.is_boss_wave:
            return self._handle_boss_char(char)

        ch = char.upper()
        candidate = self.typed_buffer + ch
        self.total_keystrokes += 1

        matching_ants = [a for a in self.ants if a.target_word.startswith(candidate)]
        if matching_ants:
            self.accurate_keystrokes += 1
            self.typed_buffer = candidate
            self.sound_mgr.play_keystroke()
            exact = [a for a in matching_ants if a.target_word == candidate]
            if exact:
                return self._resolve_word_hit(candidate, exact)
            return False, ""

        self._punish_mistype(candidate)
        return False, ""

    # Spec name
    handle_char = handle_character_input

    def _punish_mistype(self, wrong_sequence: str):
        had_prefix = len(wrong_sequence) > 1
        self.typed_buffer = ""
        self.streak = 0
        self.sound_mgr.play("invalid")
        self.events.append("mistype:" + wrong_sequence)
        if had_prefix:
            self.set_feedback(f"MISTYPE! '{wrong_sequence}' - word reset, streak lost", S.INPUT_INVALID, 0.9)

    def _handle_boss_char(self, char: str) -> tuple[bool, str]:
        if not self.boss_ant or self.boss_typed_index >= len(self.boss_text):
            return False, ""

        expected = self.boss_text[self.boss_typed_index]
        self.total_keystrokes += 1

        if char.lower() == expected.lower():
            self.accurate_keystrokes += 1
            self.valid_chars_submitted += 1
            self.boss_typed_index += 1
            self.sound_mgr.play_keystroke()

            for idx, (start, end, kw, defeated) in enumerate(self.boss_keyword_spans):
                if not defeated and self.boss_typed_index >= end:
                    self.boss_keyword_spans[idx] = (start, end, kw, True)
                    return self._damage_boss(kw)

            if self.boss_typed_index >= len(self.boss_text) and self.boss_ant in self.ants:
                self.boss_ant.hp = 1
                return self._damage_boss("BOSS")
            return False, ""

        self.boss_error_timer = 0.22
        self.streak = 0
        self.sound_mgr.play("invalid")
        self.events.append("mistype:" + char)
        return False, ""

    def _damage_boss(self, keyword: str) -> tuple[bool, str]:
        if not self.boss_ant or self.boss_ant not in self.ants:
            return False, ""

        self._bump_streak()
        mult = self.streak_multiplier

        next_kw = ""
        for _s, _e, kw, defeated in self.boss_keyword_spans:
            if not defeated:
                next_kw = kw
                break

        killed_now = self.boss_ant.take_hit(next_kw)
        if killed_now:
            self.sound_mgr.play("squish")
            boss = self.boss_ant
            self.ants.remove(boss)
            time_bonus = int(max(0.0, self.boss_timer) * 25)
            base = boss.points + self.boss_number * (150 if self.is_story else 400)
            earned = self._score_gain((base + time_bonus) * mult)
            coin_gain = self._coin_gain(S.ANT_TYPES["boss"]["coins"] + self.wave * 2 + int(self.boss_timer) // 5)
            self.score += earned
            self.coins += coin_gain
            self.squished += 1
            self.wave_squished_this_level += 1
            self.wave_cleared_count += 1
            self._submit_highscore()
            self.splats.append(SplatEffect(boss.x, boss.y, earned, (176, 36, 44)))
            label = "FINAL BOSS DEFEATED!" if self.boss_is_final else "BOSS DEFEATED!"
            self.set_feedback(f"{label} +{earned}  +{coin_gain} COINS", S.INPUT_VALID, 1.6)
            self.boss_ant = None
            self.boss_defeated = True
            self.events.append("boss_defeated")
            return True, keyword

        self.sound_mgr.play("armor")
        hit_pts = self._score_gain(180 * mult)
        self.score += hit_pts
        self._submit_highscore()
        self.set_feedback(f"DIRECT HIT! '{keyword}' (-1 BOSS HP, +{hit_pts})", S.ACCENT_AMBER, 1.1)
        return True, keyword

    def register_backspace(self):
        if self.is_boss_wave:
            # Never undo past a completed keyword
            min_idx = 0
            for _s, end, _kw, defeated in self.boss_keyword_spans:
                if defeated:
                    min_idx = max(min_idx, end)
            if self.boss_typed_index > min_idx:
                self.boss_typed_index -= 1
                self.sound_mgr.play("backspace")
            return
        if self.typed_buffer:
            self.typed_buffer = self.typed_buffer[:-1]
            self.sound_mgr.play("backspace")

    def submit_typed_word(self) -> tuple[bool, str]:
        if self.is_boss_wave:
            return False, ""
        word = self.typed_buffer.strip().upper()
        if not word:
            return False, ""
        exact = [a for a in self.ants if a.target_word == word]
        if exact:
            return self._resolve_word_hit(word, exact)
        self.typed_buffer = ""
        self.streak = 0
        self.sound_mgr.play("invalid")
        self.set_feedback(f"Incomplete/Invalid '{word}'", S.INPUT_INVALID, 0.95)
        return False, word

    # ------------------------------------------------------------------
    # Kills, coins, explosions
    # ------------------------------------------------------------------
    def _score_gain(self, raw: float) -> int:
        return int(raw * self.gain_multiplier)

    def _coin_gain(self, raw: float) -> int:
        return max(1, int(round(raw * self.gain_multiplier)))

    def _submit_highscore(self):
        self.highscore_mgr.submit_score(self.category, self.score, self.mode)

    def _bump_streak(self):
        self.streak += 1
        self.max_streak = max(self.max_streak, self.streak)
        label = streak_milestone_label(self.streak)
        if label:
            self.streak_popup_text = label
            self.streak_popup_timer = S.STREAK_POPUP_DURATION
            self.sound_mgr.play("streak")
            self.events.append("streak")

    def _register_kill(self, ant: Ant, earned: int, extra_coins: int = 0):
        ant.alive = False
        self.score += earned
        self.coins += self._coin_gain(ant.coins) + extra_coins
        self.squished += 1
        self.wave_squished_this_level += 1
        self.wave_cleared_count += 1
        self._submit_highscore()
        col = (255, 140, 40) if ant.archetype == "exploder" else (132, 36, 28)
        self.splats.append(SplatEffect(ant.x, ant.y, earned, col))

    def _clear_stale_prefix(self):
        if self.typed_buffer and not any(a.target_word.startswith(self.typed_buffer) for a in self.ants):
            self.typed_buffer = ""

    def _resolve_word_hit(self, word: str, matching_ants: list[Ant]) -> tuple[bool, str]:
        self.typed_buffer = ""
        self._bump_streak()
        self.valid_chars_submitted += len(word)
        mult = self.streak_multiplier

        target = max(matching_ants, key=lambda a: a.x)
        max_len = 5 if target.archetype == "thief" else None
        replacement_word = pick_random_word(
            self.category, exclude={a.target_word for a in self.ants}, max_len=max_len
        )
        killed_now = target.take_hit(replacement_word)

        if killed_now:
            self.sound_mgr.play("squish")
            self.ants.remove(target)
            length_bonus = max(0, (len(word) - 3) * 20)
            earned = self._score_gain((target.points + length_bonus) * mult)
            blast_bonus = self.upgrades.get("blast", 0) if target.archetype == "exploder" else 0
            self._register_kill(target, earned, extra_coins=blast_bonus)
            self.set_feedback(f"SQUISHED! {word} +{earned} ({mult:.1f}x)", S.INPUT_VALID, 0.9)
            if target.archetype == "exploder":
                self._detonate(target.x, target.y)
        else:
            self.sound_mgr.play("armor")
            armor_pts = self._score_gain(60 * mult)
            self.score += armor_pts
            self._submit_highscore()
            self.set_feedback(
                f"ARMOR CRACKED! Type '{target.target_word}' (+{armor_pts})", S.ACCENT_AMBER, 1.0
            )
        return killed_now, word

    def _detonate(self, x: float, y: float) -> int:
        """Exploding Ant AoE: kills every non-boss ant in radius; chained exploders re-detonate."""
        radius = self.blast_radius
        queue = [(x, y)]
        chain = 0
        total = 0
        self.sound_mgr.play("explode")
        self.events.append("explosion")
        while queue:
            bx, by = queue.pop(0)
            self.explosions.append(ExplosionEffect(bx, by, radius))
            victims = [
                a for a in self.ants
                if a.archetype != "boss" and math.hypot(a.x - bx, a.y - by) <= radius
            ]
            for v in victims:
                if v not in self.ants:
                    continue
                self.ants.remove(v)
                chain += 1
                earned = self._score_gain((v.points + S.BLAST_CHAIN_BONUS * chain) * self.streak_multiplier)
                total += earned
                self._register_kill(v, earned, extra_coins=self.upgrades.get("blast", 0))
                if v.archetype == "exploder":
                    queue.append((v.x, v.y))
        if chain:
            self.set_feedback(f"KABOOM! {chain} CHAIN KILL{'S' if chain > 1 else ''} +{total}", (232, 112, 30), 1.2)
        self._clear_stale_prefix()
        return chain

    # ------------------------------------------------------------------
    # Active typing skills (F1 / F2 / F3)
    # ------------------------------------------------------------------
    def skill_unlocked(self, idx: int) -> bool:
        return self.wave >= S.SKILLS[idx]["unlock"]

    def skill_cooldown_max(self, idx: int) -> float:
        tier = self.upgrades.get("cooldown", 0)
        return S.SKILLS[idx]["cooldown"] * max(0.3, 1.0 - S.COOLDOWN_REDUCTION_PER_TIER * tier)

    def skill_ready(self, idx: int) -> bool:
        return self.skill_unlocked(idx) and self.skill_cooldowns[idx] <= 0.0

    def skill_charge(self, idx: int) -> float:
        """0.0 = just used, 1.0 = ready."""
        mx = self.skill_cooldown_max(idx)
        return 1.0 - max(0.0, min(1.0, self.skill_cooldowns[idx] / mx)) if mx > 0 else 1.0

    def activate_skill(self, idx: int) -> bool:
        if not 0 <= idx < len(S.SKILLS):
            return False
        spec = S.SKILLS[idx]
        if not self.skill_unlocked(idx):
            self.sound_mgr.play("locked")
            self.set_feedback(f"{spec['name']} unlocks at Level {spec['unlock']}", S.INK_MUTED, 1.0)
            return False
        if self.skill_cooldowns[idx] > 0:
            self.sound_mgr.play("invalid")
            self.set_feedback(f"{spec['short']} recharging ({self.skill_cooldowns[idx]:.1f}s)", S.INK_MUTED, 0.8)
            return False

        key = spec["key"]
        if key == "splash":
            self.slow_timer = S.SLOW_DURATION
            self.set_feedback("MATCHA SPLASH! Ants slowed 50%", S.MATCHA_DEEP, 1.1)
        elif key == "espresso":
            if not self._espresso_shot():
                self.sound_mgr.play("invalid")
                self.set_feedback("ESPRESSO: no ant to squish", S.INK_MUTED, 0.8)
                return False
        elif key == "shield":
            self.shield_timer = S.SHIELD_DURATION
            self.set_feedback("SUGAR SHIELD UP! Next breach blocked (8s)", (60, 130, 190), 1.1)

        self.skill_cooldowns[idx] = self.skill_cooldown_max(idx)
        if key == "espresso" and self.is_boss_wave:
            self.skill_cooldowns[idx] *= 2.0  # a giant boss only takes a chip per shot
        self.sound_mgr.play(key)
        self.events.append(f"skill_{key}")
        return True

    def _espresso_shot(self) -> bool:
        targets = [a for a in self.ants if a.archetype != "boss"]
        if targets:
            mx, my = S.MUG_CENTER
            t = min(targets, key=lambda a: math.hypot(a.x - mx, a.y - my))
            self.ants.remove(t)
            earned = self._score_gain(t.points * self.streak_multiplier)
            self._register_kill(t, earned)
            self.set_feedback(f"ESPRESSO SHOT! {t.target_word} +{earned}", (150, 92, 52), 1.0)
            if t.archetype == "exploder":
                self._detonate(t.x, t.y)
            self._clear_stale_prefix()
            return True
        if self.is_boss_wave and self.boss_ant and self.boss_ant in self.ants:
            for i, (start, end, kw, defeated) in enumerate(self.boss_keyword_spans):
                if not defeated:
                    sent_end = self.boss_sentence_ends[i] if i < len(self.boss_sentence_ends) else end
                    self.boss_typed_index = min(len(self.boss_text), max(self.boss_typed_index, sent_end + 1))
                    self.boss_keyword_spans[i] = (start, end, kw, True)
                    self._damage_boss(kw)
                    return True
        return False

    # ------------------------------------------------------------------
    # Upgrade Shop
    # ------------------------------------------------------------------
    @staticmethod
    def shop_item(key: str) -> dict:
        for item in S.SHOP_ITEMS:
            if item["key"] == key:
                return item
        raise KeyError(key)

    def upgrade_tier(self, key: str) -> int:
        return self.upgrades.get(key, 0)

    def upgrade_cost(self, key: str) -> int | None:
        """Next price, or None if maxed / not applicable."""
        item = self.shop_item(key)
        if item.get("consumable"):
            return item["costs"][0] if self.lives < self.max_lives else None
        tier = self.upgrades.get(key, 0)
        if tier >= len(item["costs"]):
            return None
        return item["costs"][tier]

    def can_buy(self, key: str) -> bool:
        cost = self.upgrade_cost(key)
        return cost is not None and self.coins >= cost

    def buy_upgrade(self, key: str) -> bool:
        cost = self.upgrade_cost(key)
        if cost is None or self.coins < cost:
            self.sound_mgr.play("invalid")
            return False
        self.coins -= cost
        if key == "refill":
            self.lives = min(self.max_lives, self.lives + 1)
        else:
            self.upgrades[key] = self.upgrades.get(key, 0) + 1
            if key == "max_lives":
                self.lives = min(self.max_lives, self.lives + 1)
        self.sound_mgr.play("buy")
        return True

    # ------------------------------------------------------------------
    # Spawning
    # ------------------------------------------------------------------
    def set_feedback(self, text: str, color: tuple[int, int, int], duration: float = 1.0):
        self.feedback_text = text
        self.feedback_color = color
        self.feedback_timer = duration

    def _thief_level(self) -> int:
        return 8 if self.is_story else 6

    def _choose_archetype(self) -> str:
        roll = random.random()
        w = self.wave
        exploder_lvl = 4 if self.is_story else 3
        if w >= self._thief_level() and roll < 0.16:
            return "thief"
        if w >= exploder_lvl and roll < 0.28:
            return "exploder"
        if w >= 3 and roll < 0.46:
            return "tank"
        if w >= 2 and roll < 0.70:
            return "scout"
        return "worker"

    def _pick_lane(self) -> float:
        y_min, y_max = S.PLAYFIELD_Y_RANGE
        best_y = random.uniform(y_min, y_max)
        for _ in range(10):
            cand_y = random.uniform(y_min, y_max)
            if all(abs(cand_y - a.y) > 28 or a.x > 185 for a in self.ants):
                return cand_y
        return best_y

    def _make_ant(self, archetype: str, y: float, start_x: float | None) -> Ant:
        active_words = {a.target_word for a in self.ants}
        max_len = 5 if archetype == "thief" else None
        word = pick_random_word(self.category, exclude=active_words, max_len=max_len)
        ant = Ant(target_word=word, archetype=archetype, y_pos=y, speed_mult=self._speed_mult())
        if start_x is not None:
            ant.x = float(start_x)
        return ant

    def spawn_ant(self, start_x: float | None = None, archetype: str | None = None):
        if self.wave_spawned_count >= self.wave_spawn_limit:
            return
        archetype = archetype or self._choose_archetype()
        room = self.wave_spawn_limit - self.wave_spawned_count
        if archetype == "thief" and room < 2:
            archetype = "scout"

        y = self._pick_lane()
        ant = self._make_ant(archetype, y, start_x)
        self.ants.append(ant)
        self.wave_spawned_count += 1

        if archetype == "thief":
            # Thieves always arrive in pairs
            y_min, y_max = S.PLAYFIELD_Y_RANGE
            y2 = y + 26 if y + 26 <= y_max else y - 26
            mate = self._make_ant("thief", max(y_min, y2), ant.x - 38)
            self.ants.append(mate)
            self.wave_spawned_count += 1

    # ------------------------------------------------------------------
    # Frame update
    # ------------------------------------------------------------------
    def _tick_timers(self, dt: float):
        if self.feedback_timer > 0:
            self.feedback_timer = max(0.0, self.feedback_timer - dt)
            if self.feedback_timer == 0.0:
                self.feedback_text = ""
        if self.wave_banner_timer > 0:
            self.wave_banner_timer = max(0.0, self.wave_banner_timer - dt)
        if self.boss_error_timer > 0:
            self.boss_error_timer = max(0.0, self.boss_error_timer - dt)
        if self.streak_popup_timer > 0:
            self.streak_popup_timer = max(0.0, self.streak_popup_timer - dt)
        self.slow_timer = max(0.0, self.slow_timer - dt)
        self.shield_timer = max(0.0, self.shield_timer - dt)
        for i in range(len(self.skill_cooldowns)):
            self.skill_cooldowns[i] = max(0.0, self.skill_cooldowns[i] - dt)

    def _block_with_shield(self, ant: Ant | None):
        self.shield_timer = 0.0
        self.sound_mgr.play("shield_block")
        self.events.append("shield_block")
        if ant is not None:
            self.splats.append(SplatEffect(ant.x, ant.y, 0, (120, 190, 235)))
        self.set_feedback("SUGAR SHIELD BLOCKED THE BREACH!", (60, 130, 190), 1.2)

    def update(self, dt: float) -> tuple[bool, bool, bool]:
        """Returns (mug_breached, game_over, level_cleared)."""
        self.elapsed_play_time += dt
        self._tick_timers(dt)
        speed_scale = S.SLOW_FACTOR if self.slow_timer > 0 else 1.0

        # Normal phase spawning up to the level quota
        if not self.is_boss_wave and self.wave_spawned_count < self.wave_spawn_limit:
            if self.is_story:
                base_interval = max(0.85, 2.5 - (self.wave - 1) * 0.09)
                max_concurrent = min(9, 4 + self.wave // 3)
            else:
                base_interval = max(1.15, 2.65 - (self.wave - 1) * 0.18)
                max_concurrent = min(7, 4 + self.wave // 2)
            self.spawn_timer -= dt * speed_scale
            if self.spawn_timer <= 0 and len(self.ants) < max_concurrent:
                self.spawn_ant()
                self.spawn_timer = base_interval

        mug_breached = False

        # Boss countdown: boss marches in sync with its timer
        if self.is_boss_wave and self.boss_ant and self.boss_ant in self.ants:
            self.boss_timer = max(0.0, self.boss_timer - dt * speed_scale)
            sec = int(math.ceil(self.boss_timer))
            if sec <= 5 and sec != self._last_tick_second and self.boss_timer > 0:
                self._last_tick_second = sec
                self.sound_mgr.play("tick")
            prog = 1.0 - (self.boss_timer / self.boss_timer_max if self.boss_timer_max else 0.0)
            self.boss_ant.x = S.BOSS_START_X + prog * (S.ANT_BREACH_X - 1 - S.BOSS_START_X)
            if self.boss_timer <= 0.0:
                if self.shield_timer > 0:
                    self._block_with_shield(None)
                    self.boss_timer = min(self.boss_timer_max, S.BOSS_SHIELD_GRACE)
                else:
                    mug_breached = True
                    self.streak = 0
                    self.sound_mgr.play("breach")
                    boss = self.boss_ant
                    self.ants.remove(boss)
                    boss.alive = False
                    self.boss_ant = None
                    self.wave_cleared_count += 1
                    if self.is_story:
                        self.lives = 0
                        self.game_over_reason = "BOSS TIMER HIT 0.0s - MATCHA BREACHED!"
                        self.set_feedback("TIME'S UP! THE BOSS DRANK YOUR MATCHA!", S.INPUT_INVALID, 2.0)
                    else:
                        self.lives = max(0, self.lives - 2)
                        self.set_feedback("BOSS BREACHED MATCHA! (-2 LIVES)", S.INPUT_INVALID, 1.3)

        for ant in list(self.ants):
            if ant.archetype == "boss":
                ant.update(dt, speed_scale=0.0)  # position driven by timer
                continue
            if not ant.update(dt, speed_scale=speed_scale):
                continue
            self.ants.remove(ant)
            self.wave_cleared_count += 1
            self._clear_stale_prefix()
            if self.shield_timer > 0:
                self._block_with_shield(ant)
                continue
            mug_breached = True
            self.streak = 0
            self.sound_mgr.play("breach")
            self.lives = max(0, self.lives - 1)
            if ant.archetype == "thief":
                stolen = min(self.coins, 3)
                self.coins -= stolen
                self.set_feedback(f"Thief ant breached! -1 life, -{stolen} coins", S.INPUT_INVALID, 1.2)
            else:
                self.set_feedback("Matcha breached! Streak reset", S.INPUT_INVALID, 1.1)

        self.splats = [s for s in self.splats if s.update(dt)]
        self.explosions = [e for e in self.explosions if e.update(dt)]

        if self.lives <= 0:
            if not self.game_over_reason:
                self.game_over_reason = "THE SWARM DRAINED YOUR MATCHA!"
            self.sound_mgr.play("gameover")
            return mug_breached, True, False

        quota_done = self.wave_spawned_count >= self.wave_spawn_limit and len(self.ants) == 0
        if self.is_story:
            if not self.is_boss_wave and quota_done:
                self._start_boss_phase()
            elif self.is_boss_wave and self.boss_defeated and not self.level_just_cleared:
                return mug_breached, False, self._finish_level()
        else:
            self._update_endless_waves()

        return mug_breached, False, False

    def _update_endless_waves(self):
        """Seamless Endless: waves roll over silently; HUD wave number is the only signal."""
        if self.is_boss_wave:
            if not self.ants:  # boss defeated or breached
                self._advance_endless_wave(keep_ants=False)
            return
        if self.wave_spawned_count < self.wave_spawn_limit:
            return
        next_is_boss = (self.wave + 1) % S.BOSS_INTERVAL == 0
        if not next_is_boss:
            self._advance_endless_wave(keep_ants=True)
        elif not self.ants:  # bosses arrive on a clean desk
            self._advance_endless_wave(keep_ants=False)

    def _advance_endless_wave(self, keep_ants: bool):
        self.levels_cleared += 1
        self._setup_wave(self.wave + 1, keep_ants=keep_ants)

    def _finish_level(self) -> bool:
        self.level_just_cleared = True
        self.levels_cleared += 1
        self.slow_timer = 0.0
        if self.is_story and self.wave >= S.STORY_LEVELS:
            self.story_complete = True
            self.sound_mgr.play("victory")
        else:
            self.sound_mgr.play("wave")
        return True
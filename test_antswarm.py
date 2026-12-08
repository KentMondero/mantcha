import os

# Headless: must be set before pygame creates a window / mixer
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import tempfile
import unittest
from unittest.mock import MagicMock

import pygame
import settings as S
from entities import Ant
from managers import (
    DialogueSequence,
    GameManager,
    HighScoreManager,
    SettingsStore,
    streak_milestone_label,
)
from words import (
    BOSS_LONG_PHRASES,
    BOSS_TIERS,
    FINAL_BOSS_PHRASES,
    WORD_BANKS,
    pick_boss_challenge,
    pick_random_word,
    pick_story_boss,
    story_boss_sentence_count,
)


def make_ant(word: str, archetype: str, x: float, y: float) -> Ant:
    ant = Ant(target_word=word, archetype=archetype, y_pos=y, speed_mult=1.0)
    ant.x = x
    ant.y = y
    return ant


def type_word(gm: GameManager, word: str):
    result = (False, "")
    for ch in word:
        result = gm.handle_character_input(ch)
    return result


def defeat_boss_by_typing(gm: GameManager):
    for ch in gm.boss_text:
        gm.handle_character_input(ch)
        if gm.boss_defeated:
            break


def clear_story_level(gm: GameManager):
    """Finish the ant quota, beat the boss by typing, and return update() result."""
    gm.ants.clear()
    gm.wave_spawned_count = gm.wave_spawn_limit
    gm.update(0.016)  # quota done -> Boss phase begins
    assert gm.is_boss_wave, "boss phase should start after quota"
    defeat_boss_by_typing(gm)
    return gm.update(0.016)


class ManagerTestBase(unittest.TestCase):
    mode = S.MODE_ENDLESS

    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.hs_mgr = HighScoreManager(filepath=os.path.join(self.tmpdir.name, "highscore.json"))
        self.sound_mgr = MagicMock()
        self.gm = GameManager(self.hs_mgr, self.sound_mgr, mode=self.mode)

    def tearDown(self):
        self.tmpdir.cleanup()


# ======================================================================
# Words
# ======================================================================
class TestWordBanks(unittest.TestCase):
    def test_all_categories_exist_and_non_empty(self):
        for cat in S.CATEGORIES:
            self.assertIn(cat, WORD_BANKS)
            self.assertGreater(len(WORD_BANKS[cat]), 0)
            for word in WORD_BANKS[cat]:
                self.assertEqual(word, word.upper())
                self.assertTrue(word.isalnum(), f"Unexpected word token found: {word}")

    def test_pick_random_word_excludes_active_words(self):
        all_words = set(WORD_BANKS["NETWORKING"])
        excluded = set(list(all_words)[:-1])
        expected_remaining = (all_words - excluded).pop()
        self.assertEqual(pick_random_word("NETWORKING", exclude=excluded), expected_remaining)

    def test_pick_random_word_max_len_for_thieves(self):
        for _ in range(30):
            self.assertLessEqual(len(pick_random_word("PROGRAMMING", max_len=5)), 5)

    def test_boss_phrases_are_typeable(self):
        groups = [p for t in BOSS_TIERS.values() for g in t for p in g]
        for sentence, keyword in groups + BOSS_LONG_PHRASES + FINAL_BOSS_PHRASES:
            self.assertIn(keyword.upper(), sentence.upper())
            self.assertTrue(all(ch.isalpha() or ch in (" ", ".") for ch in sentence), sentence)

    def test_endless_boss_scaling(self):
        b1, b2, b3, b4 = (pick_boss_challenge(n) for n in (1, 2, 3, 4))
        self.assertLess(len(b1), len(b2))
        self.assertLess(len(b2), len(b3))
        self.assertGreater(len(b4), len(b3))

    def test_story_boss_scaling_and_final_boss(self):
        counts = [story_boss_sentence_count(lv) for lv in range(1, 21)]
        self.assertEqual(counts, sorted(counts))
        self.assertEqual(counts[0], 2)
        self.assertEqual(counts[-1], len(FINAL_BOSS_PHRASES))
        for lv in (1, 7, 13, 19):
            pairs = pick_story_boss(lv)
            self.assertEqual(len(pairs), story_boss_sentence_count(lv))
            self.assertEqual(len({s for s, _ in pairs}), len(pairs), "no duplicate sentences")
        self.assertEqual(pick_story_boss(20), FINAL_BOSS_PHRASES)


# ======================================================================
# Persistence
# ======================================================================
class TestHighScoreManager(unittest.TestCase):
    def test_save_load_and_corrupt_recovery(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "highscore.json")
            mgr = HighScoreManager(filepath=path)
            self.assertEqual(mgr.get_best("NETWORKING"), 0)
            self.assertTrue(mgr.submit_score("NETWORKING", 450))
            self.assertFalse(mgr.submit_score("NETWORKING", 300))
            self.assertTrue(mgr.submit_score("NETWORKING", 900, S.MODE_STORY))

            reloaded = HighScoreManager(filepath=path)
            self.assertEqual(reloaded.get_best("NETWORKING"), 450)
            self.assertEqual(reloaded.get_best("NETWORKING", S.MODE_STORY), 900)

            with open(path, "w", encoding="utf-8") as f:
                f.write("{corrupted json")
            recovered = HighScoreManager(filepath=path)
            self.assertEqual(recovered.get_best("NETWORKING"), 0)


class TestSettingsStore(unittest.TestCase):
    def test_categories_audio_and_hud_toggles_persist(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "settings.json")
            st = SettingsStore(path)
            self.assertEqual(st.get("category"), S.DEFAULT_SETTINGS["category"])
            st.set("category", "DATABASE")
            st.set("mode", S.MODE_ENDLESS)
            self.assertTrue(st.toggle("sfx_muted"))
            self.assertTrue(st.toggle("bgm_muted"))
            self.assertFalse(st.toggle("show_metrics"))
            self.assertFalse(st.toggle("streak_popups"))

            again = SettingsStore(path)
            self.assertEqual(again.get("category"), "DATABASE")
            self.assertEqual(again.get("mode"), S.MODE_ENDLESS)
            self.assertTrue(again.get("sfx_muted"))
            self.assertTrue(again.get("bgm_muted"))
            self.assertFalse(again.get("show_metrics"))
            self.assertFalse(again.get("streak_popups"))

    def test_invalid_values_fall_back_to_defaults(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "settings.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write('{"category": "COOKING", "sfx_muted": "yes", "mode": "HARD"}')
            st = SettingsStore(path)
            self.assertEqual(st.get("category"), S.DEFAULT_SETTINGS["category"])
            self.assertEqual(st.get("mode"), S.DEFAULT_SETTINGS["mode"])
            self.assertFalse(st.get("sfx_muted"))


# ======================================================================
# Endless (classic) gameplay
# ======================================================================
class TestEndlessGameManager(ManagerTestBase):
    def test_word_completion_squishes_ant_and_updates_metrics(self):
        target = self.gm.ants[0]
        target.archetype = "worker"
        target.hp = target.max_hp = 1
        target.points = 100
        target.target_word = "DNS"
        for ch in "DN":
            killed, _ = self.gm.handle_character_input(ch)
            self.assertFalse(killed)
        killed, completed = self.gm.handle_character_input("S")
        self.assertTrue(killed)
        self.assertEqual(completed, "DNS")
        self.assertEqual(self.gm.squished, 1)
        self.assertEqual(self.gm.streak, 1)
        self.assertEqual(self.gm.score, 100)
        self.assertEqual(self.gm.accuracy_pct, 100.0)
        self.assertGreaterEqual(self.gm.coins, 1)

    def test_tank_requires_two_words_to_kill(self):
        tank = Ant(target_word="TCP", archetype="tank", y_pos=240.0, speed_mult=1.0)
        self.gm.ants = [tank]
        killed, _ = type_word(self.gm, "TCP")
        self.assertFalse(killed)
        self.assertEqual(tank.hp, 1)
        killed, _ = type_word(self.gm, tank.target_word)
        self.assertTrue(killed)
        self.assertNotIn(tank, self.gm.ants)

    def test_mug_breach_reduces_lives_and_triggers_game_over(self):
        self.gm.lives = 1
        self.gm.ants[0].x = S.ANT_BREACH_X + 5
        breached, game_over, level_cleared = self.gm.update(0.016)
        self.assertTrue(breached)
        self.assertTrue(game_over)
        self.assertFalse(level_cleared)
        self.assertEqual(self.gm.lives, 0)
        self.assertEqual(self.gm.streak, 0)

    def test_wave_spawn_limit_and_level_clear(self):
        self.assertEqual(self.gm.wave_spawn_limit, 6)
        self.assertEqual(self.gm.wave_spawned_count, 2)
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        self.gm.ants.clear()
        breached, game_over, level_cleared = self.gm.update(0.016)
        self.assertFalse(breached or game_over)
        self.assertTrue(level_cleared)
        self.gm.advance_to_next_wave()
        self.assertEqual(self.gm.wave, 2)
        self.assertEqual(self.gm.wave_spawn_limit, 8)
        self.assertFalse(self.gm.level_just_cleared)

    def test_endless_boss_every_fifth_wave(self):
        self.gm._setup_wave(S.BOSS_INTERVAL)
        self.assertTrue(self.gm.is_boss_wave)
        self.assertEqual(self.gm.boss_number, 1)
        boss = self.gm.boss_ant
        self.assertEqual(boss.hp, len(self.gm.boss_keyword_spans))
        defeat_boss_by_typing(self.gm)
        self.assertFalse(boss.alive)
        _, game_over, level_cleared = self.gm.update(0.016)
        self.assertFalse(game_over)
        self.assertTrue(level_cleared)

    def test_endless_boss_timer_expiry_costs_two_lives(self):
        self.gm._setup_wave(S.BOSS_INTERVAL)
        self.gm.boss_timer = 0.01
        breached, game_over, _ = self.gm.update(0.05)
        self.assertTrue(breached)
        self.assertFalse(game_over)
        self.assertEqual(self.gm.lives, S.STARTING_LIVES - 2)
        self.assertIsNone(self.gm.boss_ant)


# ======================================================================
# Story Mode: 20 levels + boss timer
# ======================================================================
class TestStoryProgression(ManagerTestBase):
    mode = S.MODE_STORY

    def test_story_level_has_quota_then_boss(self):
        self.assertTrue(self.gm.is_story)
        self.assertEqual(self.gm.wave, 1)
        self.assertFalse(self.gm.is_boss_wave)
        self.assertEqual(self.gm.wave_spawn_limit, GameManager.story_quota(1))
        # Clearing the quota does NOT clear the level: it spawns the Giant Boss Ant
        self.gm.ants.clear()
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        _, _, cleared = self.gm.update(0.016)
        self.assertFalse(cleared)
        self.assertTrue(self.gm.is_boss_wave)
        self.assertGreater(self.gm.boss_timer_max, 0)
        self.assertEqual(self.gm.boss_ant.max_hp, story_boss_sentence_count(1))

    def test_twenty_levels_then_story_complete(self):
        for level in range(1, S.STORY_LEVELS + 1):
            self.assertEqual(self.gm.wave, level)
            _, game_over, cleared = clear_story_level(self.gm)
            self.assertFalse(game_over, f"level {level}")
            self.assertTrue(cleared, f"level {level}")
            self.assertEqual(self.gm.levels_cleared, level)
            if level < S.STORY_LEVELS:
                self.assertFalse(self.gm.story_complete)
                self.gm.advance_story_level()
        self.assertTrue(self.gm.story_complete)
        self.assertTrue(self.gm.boss_is_final)

    def test_final_boss_has_multiple_hp_bars(self):
        self.gm._setup_wave(S.STORY_LEVELS)
        self.gm.ants.clear()
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        self.gm.update(0.016)
        self.assertTrue(self.gm.boss_is_final)
        self.assertGreaterEqual(self.gm.boss_hp_bars, 3)

    def test_boss_timer_expiry_is_game_over(self):
        self.gm.ants.clear()
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        self.gm.update(0.016)
        self.gm.boss_timer = 0.02
        breached, game_over, cleared = self.gm.update(0.05)
        self.assertTrue(breached)
        self.assertTrue(game_over)
        self.assertFalse(cleared)
        self.assertEqual(self.gm.lives, 0)
        self.assertIn("0.0s", self.gm.game_over_reason)

    def test_boss_timer_drains_and_boss_marches_with_it(self):
        self.gm.ants.clear()
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        self.gm.update(0.016)
        start_t, start_x = self.gm.boss_timer, self.gm.boss_ant.x
        self.gm.update(1.0)
        self.assertAlmostEqual(self.gm.boss_timer, start_t - 1.0, places=3)
        self.assertGreater(self.gm.boss_ant.x, start_x)

    def test_boss_clear_before_zero_awards_coins(self):
        self.gm.coins = 0
        _, game_over, cleared = clear_story_level(self.gm)
        self.assertTrue(cleared)
        self.assertFalse(game_over)
        self.assertGreater(self.gm.boss_timer, 0.0)
        self.assertGreaterEqual(self.gm.coins, S.ANT_TYPES["boss"]["coins"])

    def test_shield_blocks_boss_timer_once(self):
        self.gm.ants.clear()
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        self.gm.update(0.016)
        self.gm.shield_timer = 3.0
        self.gm.boss_timer = 0.01
        breached, game_over, _ = self.gm.update(0.05)
        self.assertFalse(breached or game_over)
        self.assertGreater(self.gm.boss_timer, 0.0)
        self.assertEqual(self.gm.shield_timer, 0.0)

    def test_retry_from_checkpoint_restores_level_start(self):
        clear_story_level(self.gm)
        self.gm.advance_story_level()
        coins_at_start = self.gm.coins
        score_at_start = self.gm.score
        self.gm.coins += 99
        self.gm.score += 5000
        self.gm.lives = 0
        self.gm.retry_from_checkpoint()
        self.assertEqual(self.gm.wave, 2)
        self.assertEqual(self.gm.coins, coins_at_start)
        self.assertEqual(self.gm.score, score_at_start)
        self.assertEqual(self.gm.lives, self.gm.max_lives)


# ======================================================================
# Exploding / Thief ants
# ======================================================================
class TestExpandedAnts(ManagerTestBase):
    def test_exploding_ant_aoe_kills_nearby_with_chain_bonus(self):
        bomb = make_ant("BOOM", "exploder", 300, 250)
        near1 = make_ant("NEARA", "worker", 340, 260)
        near2 = make_ant("NEARB", "tank", 260, 230)  # tanks die to blasts too
        far = make_ant("FARAWAY", "worker", 700, 250)
        self.gm.ants = [bomb, near1, near2, far]
        before_squished = self.gm.squished
        killed, _ = type_word(self.gm, "BOOM")
        self.assertTrue(killed)
        self.assertEqual(self.gm.ants, [far])
        self.assertEqual(self.gm.squished, before_squished + 3)
        self.assertGreater(len(self.gm.explosions), 0)
        # Chain bonus: 2nd blast victim earns more than its base points
        self.assertGreater(self.gm.score, bomb.points + near1.points + near2.points)

    def test_chain_reaction_and_boss_immunity(self):
        bomb = make_ant("BOOM", "exploder", 200, 250)
        bomb2 = make_ant("FUSE", "exploder", 290, 250)        # inside first blast
        victim = make_ant("LAST", "worker", 380, 250)         # only inside second blast
        boss = make_ant("BOSS", "boss", 230, 250)
        self.gm.ants = [bomb, bomb2, victim, boss]
        type_word(self.gm, "BOOM")
        self.assertNotIn(bomb2, self.gm.ants)
        self.assertNotIn(victim, self.gm.ants)
        self.assertIn(boss, self.gm.ants)

    def test_blast_radius_upgrade(self):
        base = self.gm.blast_radius
        self.gm.upgrades["blast"] = 2
        self.assertEqual(self.gm.blast_radius, base + 2 * S.BLAST_RADIUS_PER_TIER)

    def test_thief_ants_spawn_in_pairs_with_short_words(self):
        self.gm.ants.clear()
        self.gm.wave_spawn_limit, self.gm.wave_spawned_count = 10, 0
        self.gm.spawn_ant(archetype="thief")
        thieves = [a for a in self.gm.ants if a.archetype == "thief"]
        self.assertEqual(len(thieves), 2)
        self.assertEqual(self.gm.wave_spawned_count, 2)
        self.assertTrue(all(len(a.target_word) <= 5 for a in thieves))
        self.assertGreater(thieves[0].speed, S.ANT_TYPES["scout"]["speed"])

    def test_thief_breach_steals_coins(self):
        self.gm.coins = 10
        thief = make_ant("ZIP", "thief", S.ANT_BREACH_X + 2, 250)
        self.gm.ants = [thief]
        self.gm.update(0.016)
        self.assertEqual(self.gm.coins, 7)


# ======================================================================
# Active typing skills F1-F3
# ======================================================================
class TestTypingSkills(ManagerTestBase):
    def test_skills_unlock_by_level(self):
        self.assertTrue(self.gm.skill_unlocked(0))
        self.assertFalse(self.gm.skill_unlocked(1))
        self.assertFalse(self.gm.activate_skill(1))
        self.gm.wave = 5
        self.assertTrue(self.gm.skill_unlocked(1))
        self.assertTrue(self.gm.skill_unlocked(2))

    def test_matcha_splash_slows_ants_50_percent_for_5s(self):
        ant = make_ant("SLOW", "worker", 100, 250)
        self.gm.ants = [ant]
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        self.assertTrue(self.gm.activate_skill(0))
        self.assertAlmostEqual(self.gm.slow_timer, S.SLOW_DURATION)
        self.gm.update(1.0)
        self.assertAlmostEqual(ant.x, 100 + ant.speed * S.SLOW_FACTOR, places=3)
        self.gm.update(4.5)  # splash expires
        x_before = ant.x
        self.gm.update(1.0)
        self.assertAlmostEqual(ant.x, x_before + ant.speed, places=3)

    def test_cooldown_blocks_reuse_then_recharges(self):
        self.assertTrue(self.gm.activate_skill(0))
        self.assertFalse(self.gm.activate_skill(0))
        self.assertFalse(self.gm.skill_ready(0))
        self.gm.ants.clear()
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        self.gm.level_just_cleared = True  # keep update() from clearing the level
        self.gm.update(self.gm.skill_cooldown_max(0) + 0.01)
        self.assertTrue(self.gm.skill_ready(0))

    def test_cooldown_reduction_upgrade(self):
        base = self.gm.skill_cooldown_max(0)
        self.gm.upgrades["cooldown"] = 2
        self.assertAlmostEqual(self.gm.skill_cooldown_max(0), base * (1 - 2 * S.COOLDOWN_REDUCTION_PER_TIER))

    def test_espresso_squishes_closest_ant_to_mug(self):
        self.gm.wave = 3
        far = make_ant("FAR", "worker", 100, 250)
        close = make_ant("CLOSE", "tank", 700, 250)
        self.gm.ants = [far, close]
        self.assertTrue(self.gm.activate_skill(1))
        self.assertEqual(self.gm.ants, [far])
        self.assertGreater(self.gm.skill_cooldowns[1], 0)

    def test_espresso_with_no_ants_keeps_cooldown(self):
        self.gm.wave = 3
        self.gm.ants.clear()
        self.assertFalse(self.gm.activate_skill(1))
        self.assertEqual(self.gm.skill_cooldowns[1], 0.0)

    def test_espresso_hits_boss_for_one_hp(self):
        self.gm._setup_wave(S.BOSS_INTERVAL)
        hp = self.gm.boss_ant.hp
        self.assertTrue(self.gm.activate_skill(1))
        self.assertEqual(self.gm.boss_ant.hp, hp - 1)
        self.assertTrue(self.gm.boss_keyword_spans[0][3])

    def test_sugar_shield_blocks_next_breach(self):
        self.gm.wave = 5
        self.assertTrue(self.gm.activate_skill(2))
        lives = self.gm.lives
        self.gm.ants = [make_ant("A", "worker", S.ANT_BREACH_X + 1, 250),
                        make_ant("B", "worker", S.ANT_BREACH_X + 1, 280)]
        breached, _, _ = self.gm.update(0.016)
        # First breach blocked, shield consumed, second breach lands
        self.assertEqual(self.gm.lives, lives - 1)
        self.assertTrue(breached)
        self.assertEqual(self.gm.shield_timer, 0.0)

    def test_sugar_shield_expires_after_8s(self):
        self.gm.wave = 5
        self.gm.activate_skill(2)
        self.gm.ants.clear()
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        self.gm.level_just_cleared = True
        self.gm.update(S.SHIELD_DURATION + 0.1)
        self.assertEqual(self.gm.shield_timer, 0.0)


# ======================================================================
# Upgrade Shop
# ======================================================================
class TestShop(ManagerTestBase):
    mode = S.MODE_STORY

    def test_buy_tiers_until_maxed(self):
        costs = GameManager.shop_item("cooldown")["costs"]
        self.gm.coins = sum(costs) + 5
        for tier, cost in enumerate(costs):
            self.assertEqual(self.gm.upgrade_cost("cooldown"), cost)
            self.assertTrue(self.gm.buy_upgrade("cooldown"))
            self.assertEqual(self.gm.upgrade_tier("cooldown"), tier + 1)
        self.assertIsNone(self.gm.upgrade_cost("cooldown"))
        self.assertFalse(self.gm.buy_upgrade("cooldown"))
        self.assertEqual(self.gm.coins, 5)

    def test_cannot_buy_without_coins(self):
        self.gm.coins = 0
        self.assertFalse(self.gm.buy_upgrade("blast"))
        self.assertEqual(self.gm.upgrade_tier("blast"), 0)

    def test_refill_and_max_lives(self):
        self.gm.coins = 500
        self.assertIsNone(self.gm.upgrade_cost("refill"))  # cup already full
        self.gm.lives = 2
        self.assertTrue(self.gm.buy_upgrade("refill"))
        self.assertEqual(self.gm.lives, 3)
        self.assertTrue(self.gm.buy_upgrade("max_lives"))
        self.assertEqual(self.gm.max_lives, S.STARTING_LIVES + 1)
        self.assertEqual(self.gm.lives, 4)

    def test_boss_timer_boost_adds_5s_per_tier(self):
        self.gm.ants.clear()
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        self.gm.update(0.016)
        base = self.gm.compute_boss_time_limit()
        self.gm.upgrades["boss_time"] = 2
        self.assertAlmostEqual(self.gm.compute_boss_time_limit(), base + 10.0, places=1)

    def test_multiplier_boosts_score_and_coins(self):
        ant = make_ant("DNS", "worker", 200, 250)
        self.gm.ants = [ant]
        self.gm.upgrades["multiplier"] = 5  # 2.0x
        self.gm.coins = 0
        type_word(self.gm, "DNS")
        self.assertEqual(self.gm.score, 200)
        self.assertEqual(self.gm.coins, 2)


# ======================================================================
# Streak pop-ups
# ======================================================================
class TestStreakPopups(ManagerTestBase):
    def test_labels_every_five(self):
        self.assertIsNone(streak_milestone_label(0))
        self.assertIsNone(streak_milestone_label(4))
        self.assertIsNone(streak_milestone_label(7))
        self.assertEqual(streak_milestone_label(5), "5 STREAK!")
        self.assertEqual(streak_milestone_label(10), "10 STREAK! ON FIRE!")
        self.assertEqual(streak_milestone_label(15), "15 STREAK! UNSTOPPABLE!")
        self.assertEqual(streak_milestone_label(20), "20 STREAK! MATCHA MASTER!")
        self.assertIn("GODLIKE", streak_milestone_label(25))
        self.assertIn("GODLIKE", streak_milestone_label(30))

    def test_popup_fires_on_fifth_kill_only(self):
        words = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]
        for i, w in enumerate(words, start=1):
            self.gm.ants = [make_ant(w, "worker", 200, 250)]
            type_word(self.gm, w)
            if i < 5:
                self.assertEqual(self.gm.streak_popup_timer, 0.0)
            elif i == 5:
                self.assertEqual(self.gm.streak_popup_text, "5 STREAK!")
                self.assertGreater(self.gm.streak_popup_timer, 0.0)
        self.assertIn("streak", self.gm.pop_events())


# ======================================================================
# Visual-novel dialogue
# ======================================================================
class TestDialogue(unittest.TestCase):
    def test_typewriter_reveal_next_done(self):
        d = DialogueSequence([{"speaker": "A", "line": "Hello"}, {"speaker": "B", "line": "Bye"}], 10.0)
        d.update(0.2)
        self.assertEqual(d.shown_text, "He")
        self.assertEqual(d.advance(), "reveal")
        self.assertEqual(d.shown_text, "Hello")
        self.assertEqual(d.advance(), "next")
        self.assertEqual(d.beat["speaker"], "B")
        d.update(5.0)
        self.assertEqual(d.advance(), "done")
        self.assertTrue(d.finished)


# ======================================================================
# Full game state machine (main.py, headless)
# ======================================================================
class TestGameStateFlow(unittest.TestCase):
    def setUp(self):
        from main import AntSwarmGame

        self.tmpdir = tempfile.TemporaryDirectory()
        self.snd = MagicMock()
        self.game = AntSwarmGame(
            sound_mgr=self.snd,
            settings_path=os.path.join(self.tmpdir.name, "settings.json"),
            highscore_path=os.path.join(self.tmpdir.name, "highscore.json"),
        )
        self.G = AntSwarmGame

    def tearDown(self):
        self.tmpdir.cleanup()

    def key(self, k, uni=""):
        self.game.handle_key(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=uni, mod=0))

    def test_intro_final_line_is_mandatory_text(self):
        self.assertEqual(self.G.INTRO_BEATS[-1]["line"], "Help him kill all the ants… ")

    def test_story_intro_then_20_levels_victory_credits_menu(self):
        g = self.game
        self.assertEqual(g.state, self.G.STATE_MENU)
        g.set_mode(S.MODE_STORY)
        self.key(pygame.K_RETURN)
        self.assertEqual(g.state, self.G.STATE_INTRO)
        # Walk through the intro with ENTER (reveal + next per beat)
        for _ in range(len(self.G.INTRO_BEATS) * 2):
            if g.state != self.G.STATE_INTRO:
                break
            self.key(pygame.K_RETURN)
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        self.assertTrue(g.manager.is_story)

        for level in range(1, S.STORY_LEVELS + 1):
            m = g.manager
            self.assertEqual(m.wave, level)
            m.ants.clear()
            m.wave_spawned_count = m.wave_spawn_limit
            g.update(0.016)
            self.assertTrue(m.is_boss_wave)
            defeat_boss_by_typing(m)
            g.update(0.016)
            if level < S.STORY_LEVELS:
                self.assertEqual(g.state, self.G.STATE_SHOP, f"level {level}")
                self.key(pygame.K_SPACE)
                self.assertEqual(g.state, self.G.STATE_PLAYING)

        self.assertEqual(g.state, self.G.STATE_VICTORY)
        self.assertEqual(g.final_stats["levels"], S.STORY_LEVELS)
        for _ in range(len(self.G.VICTORY_BEATS) * 2):
            if g.state != self.G.STATE_VICTORY:
                break
            self.key(pygame.K_RETURN)
        self.assertEqual(g.state, self.G.STATE_CREDITS)
        self.snd.play_bgm.assert_called_with("credits")
        g.update(2.0)
        self.assertGreater(g.credits_scroll, 0)
        g.draw()  # credits render with final stats
        self.key(pygame.K_ESCAPE)
        self.assertEqual(g.state, self.G.STATE_MENU)

    def test_intro_skip_and_victory_skip(self):
        g = self.game
        g.set_mode(S.MODE_STORY)
        g.start_selected_mode()
        self.key(pygame.K_ESCAPE)
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        g.start_victory()
        self.key(pygame.K_ESCAPE)
        self.assertEqual(g.state, self.G.STATE_CREDITS)

    def test_endless_mode_skips_intro_and_uses_level_clear(self):
        g = self.game
        g.set_mode(S.MODE_ENDLESS)
        self.key(pygame.K_RETURN)
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        self.assertFalse(g.manager.is_story)
        g.manager.ants.clear()
        g.manager.wave_spawned_count = g.manager.wave_spawn_limit
        g.update(0.016)
        self.assertEqual(g.state, self.G.STATE_LEVEL_CLEAR)

    def test_boss_timer_expiry_goes_to_game_over(self):
        g = self.game
        g.set_mode(S.MODE_STORY)
        g.start_selected_mode()
        g.skip_cutscene()
        m = g.manager
        m.ants.clear()
        m.wave_spawned_count = m.wave_spawn_limit
        g.update(0.016)
        m.boss_timer = 0.01
        g.update(0.05)
        self.assertEqual(g.state, self.G.STATE_GAME_OVER)
        self.key(pygame.K_r)  # retry level from checkpoint
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        self.assertEqual(g.manager.wave, 1)

    def test_f_keys_trigger_skills(self):
        g = self.game
        g.set_mode(S.MODE_ENDLESS)
        g.start_selected_mode()
        g.manager.wave = 5
        g.manager.ants = [make_ant("X", "worker", 300, 250)]
        self.key(pygame.K_F1)
        self.assertGreater(g.manager.slow_timer, 0)
        self.key(pygame.K_F3)
        self.assertGreater(g.manager.shield_timer, 0)
        self.key(pygame.K_F2)
        self.assertEqual(g.manager.ants, [])
        for i in range(3):
            self.assertGreater(g.manager.skill_cooldowns[i], 0)

    def test_settings_menu_persists_category_and_toggles(self):
        g = self.game
        self.key(pygame.K_s)
        self.assertEqual(g.state, self.G.STATE_SETTINGS)
        self.key(pygame.K_4)  # Programming
        self.assertEqual(g.settings.get("category"), "PROGRAMMING")
        self.assertEqual(g.manager.category, "PROGRAMMING")
        keys = g.settings_row_keys()
        g.activate_settings_row(keys.index("sfx_muted"))
        self.snd.set_sfx_muted.assert_called_with(True)
        g.activate_settings_row(keys.index("streak_popups"))
        self.assertFalse(g.settings.get("streak_popups"))
        self.key(pygame.K_ESCAPE)
        self.assertEqual(g.state, self.G.STATE_MENU)
        again = SettingsStore(g.settings.filepath)
        self.assertEqual(again.get("category"), "PROGRAMMING")
        self.assertTrue(again.get("sfx_muted"))

    def test_shop_purchase_via_keys(self):
        g = self.game
        g.set_mode(S.MODE_STORY)
        g.start_selected_mode()
        g.skip_cutscene()
        g.manager.coins = 100
        g.open_shop()
        self.key(pygame.K_5)  # Boss Timer Boost
        self.assertEqual(g.manager.upgrade_tier("boss_time"), 1)
        self.assertEqual(g.manager.coins, 100 - S.SHOP_ITEMS[4]["costs"][0])

    def test_every_state_draws(self):
        g = self.game
        for st in (self.G.STATE_MENU, self.G.STATE_SETTINGS, self.G.STATE_PAUSED,
                   self.G.STATE_GAME_OVER, self.G.STATE_LEVEL_CLEAR, self.G.STATE_SHOP):
            g.state = st
            g.draw()
        g.manager.streak_popup_text, g.manager.streak_popup_timer = "10 STREAK! ON FIRE!", 1.0
        g.state = self.G.STATE_PLAYING
        g.draw()
        g.start_intro()
        g.update(0.5)
        g.draw()


if __name__ == "__main__":
    unittest.main()

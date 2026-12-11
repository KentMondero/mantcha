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

    def test_wave_spawn_limit_and_seamless_rollover(self):
        self.assertEqual(self.gm.wave_spawn_limit, 6)
        self.assertEqual(self.gm.wave_spawned_count, 2)
        survivor = self.gm.ants[0]
        self.gm.wave_spawned_count = self.gm.wave_spawn_limit
        breached, game_over, level_cleared = self.gm.update(0.016)
        self.assertFalse(breached or game_over)
        self.assertFalse(level_cleared, "Endless never pauses for a level-clear screen")
        self.assertEqual(self.gm.wave, 2)
        self.assertEqual(self.gm.wave_spawn_limit, 8)
        self.assertIn(survivor, self.gm.ants, "ants keep marching across the wave boundary")
        self.assertEqual(self.gm.wave_banner_timer, 0.0, "no center-screen wave banner in Endless")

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
        self.assertFalse(level_cleared)
        self.assertEqual(self.gm.wave, S.BOSS_INTERVAL + 1)
        self.assertFalse(self.gm.is_boss_wave)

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
        self.assertGreater(thieves[0].speed, S.ANT_TYPES["scout"]["speed"] * S.ANT_SPEED_SCALE)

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
        self.game.settings.set("has_seen_tutorial", True)  # first-run tutorial has its own tests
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
        self.key(pygame.K_RETURN)  # MENU -> MODE_SELECT
        self.assertEqual(self.game.state, self.G.STATE_MODE_SELECT)
        self.key(pygame.K_RETURN)  # START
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

    def test_endless_mode_skips_intro_and_never_interrupts(self):
        g = self.game
        g.set_mode(S.MODE_ENDLESS)
        self.key(pygame.K_RETURN)  # MENU -> MODE_SELECT
        self.assertEqual(self.game.state, self.G.STATE_MODE_SELECT)
        self.key(pygame.K_RETURN)  # START
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        self.assertFalse(g.manager.is_story)
        for _ in range(3):
            g.manager.wave_spawned_count = g.manager.wave_spawn_limit
            g.update(0.016)
            self.assertEqual(g.state, self.G.STATE_PLAYING)
        self.assertEqual(g.manager.wave, 4)
        self.assertFalse(hasattr(self.G, "STATE_LEVEL_CLEAR"))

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
                   self.G.STATE_GAME_OVER, self.G.STATE_HOW_TO_PLAY, self.G.STATE_SHOP, self.G.STATE_CREDITS):
            g.state = st
            g.draw()
        for th in S.KEYBOARD_THEME_ORDER:
            g.set_keyboard_theme(th)
            g.state = self.G.STATE_SETTINGS
            g.draw()
        g.manager.streak_popup_text, g.manager.streak_popup_timer = "10 STREAK! ON FIRE!", 1.0
        g.state = self.G.STATE_PLAYING
        g.draw()
        g.start_intro()
        g.update(0.5)
        g.draw()


# ======================================================================
# UI/UX update: mistype reset, 88-key TKL, input isolation, themes,
# first-run tutorial, clickable buttons, SPACE retry, seamless Endless
# ======================================================================
class TestMistypePunishment(ManagerTestBase):
    def test_wrong_letter_mid_word_clears_buffer_and_streak(self):
        self.gm.ants = [make_ant("SUBNET", "worker", 200, 250), make_ant("ROUTER", "worker", 300, 280)]
        self.gm.streak = 7
        self.gm.handle_char("S")
        self.gm.handle_char("U")
        self.assertEqual(self.gm.typed_buffer, "SU")
        killed, _ = self.gm.handle_char("X")
        self.assertFalse(killed)
        self.assertEqual(self.gm.typed_buffer, "")
        self.assertEqual(self.gm.streak, 0)
        self.sound_mgr.play.assert_any_call("invalid")
        self.assertIn("mistype:SUX", self.gm.pop_events())
        # The wrong letter is discarded: player must restart from the first letter
        self.gm.handle_char("B")
        self.assertEqual(self.gm.typed_buffer, "")
        self.gm.handle_char("S")
        self.assertEqual(self.gm.typed_buffer, "S")

    def test_valid_switch_to_other_word_is_not_a_mistype(self):
        # "R" after "S" is wrong for SUBNET, and the buffer must reset even if ROUTER starts with R
        self.gm.ants = [make_ant("SUBNET", "worker", 200, 250), make_ant("ROUTER", "worker", 300, 280)]
        self.gm.handle_char("S")
        self.gm.handle_char("R")
        self.assertEqual(self.gm.typed_buffer, "")

    def test_accuracy_counts_mistype(self):
        self.gm.ants = [make_ant("DNS", "worker", 200, 250)]
        self.gm.handle_char("D")
        self.gm.handle_char("Q")
        self.assertEqual(self.gm.total_keystrokes, 2)
        self.assertEqual(self.gm.accurate_keystrokes, 1)

    def test_typed_text_alias_still_works(self):
        self.gm.typed_text = "AB"
        self.assertEqual(self.gm.typed_buffer, "AB")


class TestTKLKeyboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    def setUp(self):
        from entities import MechanicalKeyboard
        self.kb = MechanicalKeyboard()

    def test_has_88_unique_keys(self):
        self.assertEqual(len(S.KEYBOARD_TKL), 88)
        self.assertEqual(len(self.kb.keys), 88)
        self.assertEqual(len(self.kb.key_by_id), 88)

    def test_all_clusters_present(self):
        ids = set(self.kb.key_by_id)
        function = {"ESC", "PRT", "SCR", "PAU"} | {f"F{i}" for i in range(1, 13)}
        number = {"GRAVE", "MINUS", "EQUALS", "BKSP"} | set("1234567890")
        alpha = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ") | {"TAB", "CAPS", "ENTER", "LSHIFT", "RSHIFT", "SPACE",
                                                     "LCTRL", "RCTRL", "LALT", "RALT", "LWIN", "RWIN", "FN", "MENU"}
        nav = {"INS", "HOME", "PGUP", "DEL", "END", "PGDN"}
        arrows = {"UP", "LEFT", "DOWN", "RIGHT"}
        for group in (function, number, alpha, nav, arrows):
            self.assertTrue(group <= ids, group - ids)

    def test_geometry_fits_desk_and_inverted_t(self):
        screen = pygame.Rect(0, 0, S.WIDTH, S.HEIGHT)
        rects = [k["rect"] for k in self.kb.keys]
        for r in rects:
            self.assertTrue(self.kb.chassis_rect.contains(r))
            self.assertTrue(screen.contains(r))
        self.assertEqual(self.kb.chassis_rect.top, 344)
        self.assertEqual(self.kb.chassis_rect.bottom, 618)
        for i, a in enumerate(rects):
            for b in rects[i + 1:]:
                self.assertFalse(a.colliderect(b), "keycaps overlap")
        up, down = self.kb.key_by_id["UP"]["rect"], self.kb.key_by_id["DOWN"]["rect"]
        left, right = self.kb.key_by_id["LEFT"]["rect"], self.kb.key_by_id["RIGHT"]["rect"]
        self.assertEqual(up.centerx, down.centerx)
        self.assertLess(up.bottom, down.top)
        self.assertLess(left.right, down.left)
        self.assertLess(down.right, right.left)

    def test_key_at_hit_test(self):
        a = self.kb.key_by_id["A"]
        self.assertEqual(self.kb.key_at(a["rect"].center)["id"], "A")
        self.assertIsNone(self.kb.key_at((5, 5)))

    def test_reset_clears_all_timers(self):
        self.kb.trigger_key_code(pygame.K_a)
        self.kb.flash_error("XYZ")
        self.assertTrue(self.kb.key_timers)
        self.kb.reset()
        self.assertEqual(self.kb.key_timers, {})
        self.assertEqual(self.kb.key_modes, {})


class UIFlowBase(unittest.TestCase):
    first_run = False

    def setUp(self):
        from main import AntSwarmGame
        self.tmpdir = tempfile.TemporaryDirectory()
        self.snd = MagicMock()
        self.settings_path = os.path.join(self.tmpdir.name, "settings_config.json")
        self.hs_path = os.path.join(self.tmpdir.name, "highscore.json")
        self.G = AntSwarmGame
        self.game = self.new_game()
        if not self.first_run:
            self.game.settings.set("has_seen_tutorial", True)

    def new_game(self):
        return self.G(sound_mgr=self.snd, settings_path=self.settings_path, highscore_path=self.hs_path)

    def tearDown(self):
        self.tmpdir.cleanup()

    def key(self, k, uni=""):
        self.game.handle_key(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=uni, mod=0))

    def click(self, name):
        rect = self.game.layout_buttons()[name]
        self.game.handle_click(rect.center)

    def click_key(self, key_id):
        self.game.handle_click(self.game.keyboard.key_by_id[key_id]["rect"].center)

    def play_endless(self):
        self.game.set_mode(S.MODE_ENDLESS)
        self.game.start_selected_mode()
        self.assertEqual(self.game.state, self.G.STATE_PLAYING)


class TestClickToType(UIFlowBase):
    def test_clicking_keycaps_types_and_squishes(self):
        self.play_endless()
        m = self.game.manager
        m.ants = [make_ant("DNS", "worker", 300, 250)]
        self.click_key("D")
        self.assertEqual(m.typed_buffer, "D")
        self.assertIn("D", self.game.keyboard.key_timers, "keycap depression animation")
        self.click_key("N")
        self.click_key("S")
        self.assertEqual(m.ants, [])
        self.assertEqual(m.squished, 1)
        self.snd.play.assert_any_call("squish")

    def test_clicking_digits_bksp_enter_and_skills(self):
        self.play_endless()
        m = self.game.manager
        m.wave = 5
        m.ants = [make_ant("IPV4", "worker", 300, 250)]
        for k in ("I", "P", "V"):
            self.click_key(k)
        self.click_key("BKSP")
        self.assertEqual(m.typed_buffer, "IP")
        self.click_key("V")
        self.click_key("4")
        self.assertEqual(m.ants, [])
        m.ants = [make_ant("NAT", "worker", 300, 250)]
        self.click_key("N")
        self.click_key("ENTER")  # incomplete submit -> invalid, buffer cleared
        self.assertEqual(m.typed_buffer, "")
        self.click_key("F1")
        self.assertGreater(m.slow_timer, 0)
        self.click_key("F3")
        self.assertGreater(m.shield_timer, 0)

    def test_clicking_space_and_period_in_boss_paragraph(self):
        self.play_endless()
        m = self.game.manager
        m._setup_wave(S.BOSS_INTERVAL)
        for ch in m.boss_text[:12]:
            kid = {" ": "SPACE", ".": "PERIOD"}.get(ch, ch.upper())
            self.click_key(kid)
        self.assertEqual(m.boss_typed_index, 12)

    def test_clicking_keys_outside_play_does_nothing(self):
        self.game.handle_click(self.game.keyboard.key_by_id["A"]["rect"].center)
        self.assertEqual(self.game.keyboard.key_timers, {})


class TestKeyboardInputIsolation(UIFlowBase):
    def test_physical_keys_do_not_animate_outside_play(self):
        g = self.game
        for st in (self.G.STATE_MENU, self.G.STATE_SETTINGS, self.G.STATE_HOW_TO_PLAY, self.G.STATE_PAUSED,
                   self.G.STATE_SHOP, self.G.STATE_GAME_OVER, self.G.STATE_VICTORY):
            g.state = st
            if st == self.G.STATE_VICTORY:
                g._begin_cutscene("victory", self.G.VICTORY_BEATS)
                g.keyboard.reset()
            self.key(pygame.K_z, "z")  # harmless key in every state
            self.assertEqual(g.keyboard.key_timers, {}, st)

    def test_play_animates_and_transitions_clear_timers(self):
        self.play_endless()
        g = self.game
        self.key(pygame.K_z, "z")
        self.assertIn("Z", g.keyboard.key_timers)
        self.key(pygame.K_ESCAPE)
        self.assertEqual(g.state, self.G.STATE_PAUSED)
        self.assertEqual(g.keyboard.key_timers, {})
        g.keyboard.press_id("Q")  # stray timer while paused
        self.click("resume")
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        self.assertEqual(g.keyboard.key_timers, {}, "keyboard neutral when gameplay begins")

    def test_mistype_flashes_crimson(self):
        self.play_endless()
        m = self.game.manager
        m.ants = [make_ant("SUBNET", "worker", 300, 250)]
        self.key(pygame.K_s, "s")
        self.key(pygame.K_x, "x")
        self.assertEqual(m.typed_buffer, "")
        self.assertEqual(self.game.keyboard.key_modes.get("X"), "invalid")
        self.assertEqual(self.game.keyboard.key_modes.get("S"), "invalid")


class TestFirstRunTutorial(UIFlowBase):
    first_run = True

    def test_first_start_shows_tutorial_once_and_persists(self):
        g = self.game
        self.assertFalse(g.settings.get("has_seen_tutorial"))
        g.set_mode(S.MODE_STORY)
        self.click("play")
        self.click("start")
        self.assertEqual(g.state, self.G.STATE_HOW_TO_PLAY)
        self.click("close")
        self.assertEqual(g.state, self.G.STATE_INTRO, "launches the run after the tutorial")
        self.assertTrue(g.settings.get("has_seen_tutorial"))
        g.go_menu()
        g.start_selected_mode()
        self.assertEqual(g.state, self.G.STATE_INTRO, "not shown twice")
        # New session reads the flag from disk
        self.game = self.new_game()
        self.assertTrue(self.game.settings.get("has_seen_tutorial"))
        self.game.set_mode(S.MODE_ENDLESS)
        self.game.start_selected_mode()
        self.assertEqual(self.game.state, self.G.STATE_PLAYING)

    def test_how_to_play_buttons_on_menu_and_pause(self):
        g = self.game
        self.click("howto")
        self.assertEqual(g.state, self.G.STATE_HOW_TO_PLAY)
        self.key(pygame.K_ESCAPE)
        self.assertEqual(g.state, self.G.STATE_MENU)
        g.settings.set("has_seen_tutorial", True)
        g.set_mode(S.MODE_ENDLESS)
        g.start_selected_mode()
        self.key(pygame.K_ESCAPE)
        self.click("howto")
        self.assertEqual(g.state, self.G.STATE_HOW_TO_PLAY)
        self.click("close")
        self.assertEqual(g.state, self.G.STATE_PAUSED)


class TestKeyboardThemes(UIFlowBase):
    def test_five_themes_with_spec_colors(self):
        self.assertEqual(len(S.KEYBOARD_THEME_ORDER), 5)
        self.assertEqual(S.KEYBOARD_THEMES["classic"]["frame"], (0xD6, 0x82, 0x38))
        self.assertEqual(S.KEYBOARD_THEMES["classic"]["key"], (0xF5, 0xEE, 0xDC))
        self.assertEqual(S.KEYBOARD_THEMES["midnight_carbon"]["frame"], (0x1E, 0x29, 0x3B))
        self.assertEqual(S.KEYBOARD_THEMES["retro_cyber"]["key"], (0xE0, 0xE7, 0xFF))

    def test_theme_click_applies_and_persists(self):
        g = self.game
        self.click("settings")
        self.assertEqual(g.state, self.G.STATE_SETTINGS)
        self.click("theme:retro_cyber")
        self.assertEqual(g.keyboard.theme_key, "retro_cyber")
        self.click("back")
        self.assertEqual(g.state, self.G.STATE_MENU)
        again = SettingsStore(self.settings_path)
        self.assertEqual(again.get("keyboard_theme"), "retro_cyber")
        self.assertEqual(self.new_game().keyboard.theme_key, "retro_cyber")

    def test_invalid_theme_falls_back(self):
        with open(self.settings_path, "w", encoding="utf-8") as f:
            f.write('{"keyboard_theme": "neon_pink"}')
        self.assertEqual(SettingsStore(self.settings_path).get("keyboard_theme"), S.DEFAULT_KEYBOARD_THEME)

    def test_legacy_settings_file_migrates(self):
        fresh_dir = os.path.join(self.tmpdir.name, "legacy_case")
        os.makedirs(fresh_dir)
        legacy = os.path.join(fresh_dir, S.LEGACY_SETTINGS_FILE)
        with open(legacy, "w", encoding="utf-8") as f:
            f.write('{"category": "DATABASE"}')
        st = SettingsStore(os.path.join(fresh_dir, S.SETTINGS_FILE))
        self.assertEqual(st.get("category"), "DATABASE")
        self.assertTrue(os.path.exists(os.path.join(fresh_dir, S.SETTINGS_FILE)))


class TestClickableScreens(UIFlowBase):
    def test_menu_buttons(self):
        g = self.game
        self.click("play")
        self.assertEqual(g.state, self.G.STATE_MODE_SELECT)
        self.click("endless")
        self.assertEqual(g.selected_mode, S.MODE_ENDLESS)
        self.click("story")
        self.assertEqual(g.selected_mode, S.MODE_STORY)
        self.click("back")
        self.assertEqual(g.state, self.G.STATE_MENU)
        self.click("settings")
        self.assertEqual(g.state, self.G.STATE_SETTINGS)
        self.click("cat:DATABASE")
        self.assertEqual(g.settings.get("category"), "DATABASE")
        self.click("sfx_muted")
        self.snd.set_sfx_muted.assert_called_with(True)
        self.click("back")
        self.click("play")
        self.click("start")
        self.assertEqual(g.state, self.G.STATE_INTRO)

    def test_pause_buttons(self):
        self.play_endless()
        g = self.game
        self.key(pygame.K_ESCAPE)
        self.click("settings")
        self.assertEqual(g.state, self.G.STATE_SETTINGS)
        self.click("back")
        self.assertEqual(g.state, self.G.STATE_PAUSED, "settings returns to pause")
        self.click("restart")
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        self.key(pygame.K_ESCAPE)
        self.click("menu")
        self.assertEqual(g.state, self.G.STATE_MENU)

    def test_shop_buttons(self):
        g = self.game
        g.set_mode(S.MODE_STORY)
        g._launch_selected_mode()
        g.skip_cutscene()
        m = g.manager
        m.coins, m.lives = 100, 3
        g.open_shop()
        self.click("buy0")  # Heal / Refill
        self.assertEqual(m.lives, 4)
        self.click("buy4")  # Boss Timer Boost
        self.assertEqual(m.upgrade_tier("boss_time"), 1)
        self.click("next")
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        self.assertEqual(m.wave, 2)

    def test_game_over_space_retry_bank_and_menu(self):
        self.play_endless()
        g = self.game
        g.manager.lives = 0
        g.update(0.016)
        self.assertEqual(g.state, self.G.STATE_GAME_OVER)
        self.key(pygame.K_RETURN)
        self.assertEqual(g.state, self.G.STATE_GAME_OVER, "ENTER no longer retries")
        self.key(pygame.K_SPACE)
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        g.manager.lives = 0
        g.update(0.016)
        before = g.settings.get("category")
        self.click("bank")
        self.assertNotEqual(g.settings.get("category"), before)
        self.assertEqual(g.manager.category, g.settings.get("category"))
        self.click("retry")
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        g.manager.lives = 0
        g.update(0.016)
        self.click("menu")
        self.assertEqual(g.state, self.G.STATE_MENU)

    def test_credits_space_retries_and_buttons(self):
        g = self.game
        g.set_mode(S.MODE_STORY)
        g._launch_selected_mode()
        g.skip_cutscene()
        g.start_victory()
        self.key(pygame.K_ESCAPE)
        self.assertEqual(g.state, self.G.STATE_CREDITS)
        self.key(pygame.K_SPACE)
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        self.assertEqual(g.manager.wave, 1)
        g.start_victory()
        g.skip_cutscene()
        self.click("menu")
        self.assertEqual(g.state, self.G.STATE_MENU)

    def test_hover_highlight_does_not_crash(self):
        g = self.game
        for st in (self.G.STATE_MENU, self.G.STATE_SETTINGS, self.G.STATE_PAUSED, self.G.STATE_GAME_OVER,
                   self.G.STATE_SHOP, self.G.STATE_HOW_TO_PLAY, self.G.STATE_CREDITS):
            g.state = st
            for rect in g.layout_buttons().values():
                pygame.mouse.set_pos(rect.center)
                g.draw()
                break


# ======================================================================
# Two-step start flow, "Classic" theme, fullscreen / resizable scaling
# ======================================================================
class TestModeSelectFlow(UIFlowBase):
    def test_menu_play_mode_select_start(self):
        g = self.game
        self.assertEqual(set(g.layout_buttons()), {"play", "howto", "settings"})
        self.click("play")
        self.assertEqual(g.state, self.G.STATE_MODE_SELECT)
        self.assertEqual(set(g.layout_buttons()), {"story", "endless", "start", "back"})
        self.click("endless")
        self.click("start")
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        self.assertFalse(g.manager.is_story)
        g.go_menu()
        self.click("play")
        self.click("story")
        self.click("start")
        self.assertEqual(g.state, self.G.STATE_INTRO)

    def test_mode_select_keyboard_and_back(self):
        g = self.game
        self.key(pygame.K_SPACE)
        self.assertEqual(g.state, self.G.STATE_MODE_SELECT)
        self.key(pygame.K_2)
        self.assertEqual(g.selected_mode, S.MODE_ENDLESS)
        self.key(pygame.K_ESCAPE)
        self.assertEqual(g.state, self.G.STATE_MENU)
        self.key(pygame.K_RETURN)
        self.key(pygame.K_RETURN)
        self.assertEqual(g.state, self.G.STATE_PLAYING)

    def test_mode_select_draws(self):
        self.click("play")
        self.game.draw()

    def test_no_bottom_hint_strip_text(self):
        import inspect
        src = inspect.getsource(self.G)
        self.assertNotIn("click / tap any button", src)


class TestFirstRunFromModeSelect(UIFlowBase):
    first_run = True

    def test_start_shows_tutorial_then_launches(self):
        g = self.game
        self.click("play")
        self.click("endless")
        self.click("start")
        self.assertEqual(g.state, self.G.STATE_HOW_TO_PLAY)
        self.click("close")
        self.assertEqual(g.state, self.G.STATE_PLAYING)


class TestFontSafetyAndSpeed(UIFlowBase):
    def test_no_font_risky_symbols_in_ui(self):
        import glob
        for path in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "*.py")):
            if path.endswith("test_antswarm.py"):
                continue
            with open(path, encoding="utf-8") as f:
                text = f.read()
            for ch in "▶◀★":
                self.assertNotIn(ch, text, path)

    def test_how_to_play_ants_animate(self):
        g = self.game
        g.open_how_to_play(self.G.STATE_MENU)
        g.time = 0.0
        g.draw()
        a = pygame.image.tostring(g.canvas.subsurface(self.G.HOWTO_PANEL), "RGB")
        g.time = 0.37
        g.draw()
        b = pygame.image.tostring(g.canvas.subsurface(self.G.HOWTO_PANEL), "RGB")
        self.assertNotEqual(a, b, "ants should move between frames")

    def test_ants_walk_at_scaled_speed(self):
        a = make_ant("DNS", "worker", 0, 250)
        self.assertAlmostEqual(a.speed, S.ANT_TYPES["worker"]["speed"] * S.ANT_SPEED_SCALE)
        self.assertLess(S.ANT_SPEED_SCALE, 1.0)
        boss = make_ant("BOSS", "boss", 0, 250)
        self.assertEqual(boss.speed, S.ANT_TYPES["boss"]["speed"])


class TestClassicTheme(UIFlowBase):
    def test_first_theme_is_classic(self):
        first = S.KEYBOARD_THEME_ORDER[0]
        self.assertEqual(first, "classic")
        self.assertEqual(S.KEYBOARD_THEMES[first]["name"], "Classic")
        self.assertEqual(S.KEYBOARD_THEMES[first]["frame"], (0xD6, 0x82, 0x38))
        self.assertEqual(S.KEYBOARD_THEMES[first]["key"], (0xF5, 0xEE, 0xDC))
        self.assertEqual(S.DEFAULT_KEYBOARD_THEME, "classic")
        self.assertNotIn("Matcha Classic", [t["name"] for t in S.KEYBOARD_THEMES.values()])

    def test_old_matcha_classic_save_migrates(self):
        with open(self.settings_path, "w", encoding="utf-8") as f:
            f.write('{"keyboard_theme": "matcha_classic"}')
        self.assertEqual(SettingsStore(self.settings_path).get("keyboard_theme"), "classic")


class TestDisplayScaling(UIFlowBase):
    def test_fit_viewport_letterbox_and_pillarbox(self):
        fit = self.G.fit_viewport
        self.assertEqual(fit(960, 640), (1.0, 0, 0))
        scale, ox, oy = fit(1920, 1080)          # 16:9 monitor -> pillarbox
        self.assertAlmostEqual(scale, 1080 / 640)
        self.assertEqual(oy, 0)
        self.assertEqual(ox, round((1920 - 960 * scale) / 2))
        scale, ox, oy = fit(1200, 1000)          # tall window -> letterbox
        self.assertAlmostEqual(scale, 1.25)
        self.assertEqual((ox, oy), (0, 100))

    def test_screen_to_virtual_fullscreen_1080p(self):
        g = self.game
        g.update_viewport((1920, 1080))
        s, ox, oy = g.scale, g.offset_x, g.offset_y
        for vx, vy in [(0, 0), (480, 320), (959, 639), (865, 118)]:
            phys = (ox + vx * s + 0.5, oy + vy * s + 0.5)
            self.assertEqual(g.screen_to_virtual(phys), (vx, vy))

    def test_screen_to_virtual_resized_window(self):
        g = self.game
        g.update_viewport((1200, 1000))          # scale 1.25, 100 px bars top/bottom
        self.assertEqual(g.screen_to_virtual((600, 500)), (480, 320))
        self.assertEqual(g.screen_to_virtual((0, 100)), (0, 0))
        vx, vy = g.screen_to_virtual((600, 50))  # click on the letterbox bar
        self.assertLess(vy, 0)

    def test_scaled_clicks_hit_buttons_and_keycaps(self):
        g = self.game
        g.update_viewport((1920, 1080))
        to_phys = lambda p: (g.offset_x + (p[0] + 0.5) * g.scale, g.offset_y + (p[1] + 0.5) * g.scale)
        g.handle_click(g.screen_to_virtual(to_phys(g.layout_buttons()["play"].center)))
        self.assertEqual(g.state, self.G.STATE_MODE_SELECT)
        g.handle_click(g.screen_to_virtual(to_phys(g.layout_buttons()["endless"].center)))
        g.handle_click(g.screen_to_virtual(to_phys(g.layout_buttons()["start"].center)))
        self.assertEqual(g.state, self.G.STATE_PLAYING)
        m = g.manager
        m.ants = [make_ant("DNS", "worker", 300, 250)]
        for k in "DNS":
            g.handle_click(g.screen_to_virtual(to_phys(g.keyboard.key_by_id[k]["rect"].center)))
        self.assertEqual(m.ants, [])
        g.present()  # scaled blit path

    def test_mouse_button_event_is_mapped(self):
        g = self.game
        g.update_viewport((1920, 1080))
        target = g.layout_buttons()["play"].center
        phys = (int(g.offset_x + (target[0] + 0.5) * g.scale), int(g.offset_y + (target[1] + 0.5) * g.scale))
        pygame.event.clear()
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=phys))
        g.handle_events()
        self.assertEqual(g.state, self.G.STATE_MODE_SELECT)

    def test_fullscreen_toggle_button_f11_alt_enter_persist(self):
        g = self.game
        g.open_settings()
        self.click("fullscreen")
        state_after_click = g.fullscreen
        self.assertEqual(SettingsStore(self.settings_path).get("fullscreen"), state_after_click)
        g.set_fullscreen(False)
        self.key(pygame.K_F11)
        self.assertEqual(g.settings.get("fullscreen"), g.fullscreen)
        g.set_fullscreen(False)
        g.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="\r", mod=pygame.KMOD_LALT))
        self.assertEqual(g.settings.get("fullscreen"), g.fullscreen)
        self.assertEqual(g.state, self.G.STATE_SETTINGS, "Alt+Enter never acts as ENTER")
        g.set_fullscreen(False)
        self.assertFalse(g.fullscreen)
        self.assertEqual(g.screen.get_size(), g.windowed_size)


if __name__ == "__main__":
    unittest.main()
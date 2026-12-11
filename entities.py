import math
import random
import pygame
import settings as S


class DeskBackground:
    """Pre-renders a warm top-down wooden desk surface with subtle grain."""

    def __init__(self):
        self.surface = pygame.Surface((S.WIDTH, S.HEIGHT))
        self._render()

    def _render(self):
        self.surface.fill(S.DESK_BASE)
        rng = random.Random(42)

        plank_heights = [110, 115, 105, 110, 100, 100]
        y_cursor = 0
        for idx, h in enumerate(plank_heights):
            shade_shift = (idx % 2) * 4 - 2
            plank_col = (
                max(0, min(255, S.DESK_BASE[0] + shade_shift)),
                max(0, min(255, S.DESK_BASE[1] + shade_shift)),
                max(0, min(255, S.DESK_BASE[2] + shade_shift)),
            )
            pygame.draw.rect(self.surface, plank_col, (0, y_cursor, S.WIDTH, h))

            for _ in range(38):
                gy = y_cursor + rng.randint(4, h - 4)
                gx = rng.randint(0, S.WIDTH - 120)
                gw = rng.randint(60, 260)
                col = S.DESK_GRAIN_DARK if rng.random() < 0.6 else S.DESK_GRAIN_LIGHT
                pygame.draw.line(self.surface, col, (gx, gy), (gx + gw, gy), 1)

            y_cursor += h
            if y_cursor < S.HEIGHT:
                pygame.draw.line(
                    self.surface, S.DESK_SHADOW, (0, y_cursor), (S.WIDTH, y_cursor), 2
                )


class NotepadHUD:
    """Top-left yellow lined notepad displaying Score, Lives, Streak, Acc/WPM, and Wave Progress."""

    def __init__(self):
        self.rect = pygame.Rect(22, 14, 260, 158)
        self.font_title = pygame.font.SysFont("consolas", 15, bold=True)
        self.font_body = pygame.font.SysFont("consolas", 16, bold=True)
        self.font_small = pygame.font.SysFont("consolas", 13, bold=True)

    def draw(
        self,
        surface: pygame.Surface,
        score: int,
        lives: int,
        category: str,
        wave: int,
        streak: int,
        multiplier: float,
        accuracy: float,
        wpm: float,
        muted: bool,
        is_boss: bool = False,
        wave_cleared: int = 0,
        wave_total: int = 0,
        max_lives: int = S.STARTING_LIVES,
        mode: str = S.MODE_ENDLESS,
        coins: int = 0,
        show_metrics: bool = True,
        is_final: bool = False,
    ):
        pygame.draw.rect(surface, S.DESK_SHADOW, self.rect.move(5, 6), border_radius=6)
        pygame.draw.rect(surface, S.NOTEPAD_PAPER, self.rect, border_radius=6)

        header_col = S.BOSS_CRIMSON if is_boss else S.NOTEPAD_HEADER
        header_rect = pygame.Rect(self.rect.x, self.rect.y, self.rect.w, 24)
        pygame.draw.rect(
            surface, header_col, header_rect, border_top_left_radius=6, border_top_right_radius=6
        )
        for rx in range(self.rect.x + 22, self.rect.right - 16, 42):
            pygame.draw.circle(surface, (60, 45, 42), (rx, self.rect.y + 12), 3)
        for ly in range(self.rect.y + 44, self.rect.bottom - 6, 21):
            pygame.draw.line(surface, S.NOTEPAD_LINE, (self.rect.x + 8, ly), (self.rect.right - 8, ly), 1)
        margin_x = self.rect.x + 26
        pygame.draw.line(
            surface, S.NOTEPAD_MARGIN, (margin_x, self.rect.y + 24), (margin_x, self.rect.bottom - 4), 1
        )

        if mode == S.MODE_STORY:
            wave_tag = f"LV {wave}/{S.STORY_LEVELS} · BOSS" if is_boss else f"LV {wave}/{S.STORY_LEVELS} ({wave_cleared}/{wave_total})"
        else:
            wave_tag = f"BOSS · WAVE {wave}" if is_boss else f"WAVE {wave} ({wave_cleared}/{wave_total})"
        title_surf = self.font_title.render(wave_tag, True, (255, 248, 240))
        surface.blit(title_surf, (self.rect.x + 10, self.rect.y + 4))

        sfx_txt = "AUDIO:OFF" if muted else "AUDIO:ON"
        sfx_col = (255, 210, 210) if muted else (210, 255, 220)
        sfx_surf = self.font_small.render(sfx_txt, True, sfx_col)
        surface.blit(sfx_surf, (self.rect.right - sfx_surf.get_width() - 8, self.rect.y + 5))

        x_text = margin_x + 8
        score_surf = self.font_body.render(f"SCORE:{score:05d}", True, S.INK_DARK)
        surface.blit(score_surf, (x_text, self.rect.y + 27))
        mult_col = (188, 92, 24) if streak >= 3 else S.INK_MUTED
        mult_surf = self.font_small.render(f"x{multiplier:.1f} ({streak})", True, mult_col)
        surface.blit(mult_surf, (self.rect.right - mult_surf.get_width() - 8, self.rect.y + 29))

        lives_lbl = self.font_body.render("LIVES:", True, S.INK_DARK)
        surface.blit(lives_lbl, (x_text, self.rect.y + 48))
        spacing = 17 if max_lives <= 8 else 14
        for i in range(max_lives):
            pip_x = x_text + 68 + i * spacing
            pip_y = self.rect.y + 56
            col = (94, 152, 62) if i < lives else (205, 198, 162)
            pygame.draw.circle(surface, col, (pip_x, pip_y), 6)
            if i < lives:
                pygame.draw.circle(surface, (186, 224, 154), (pip_x - 2, pip_y - 2), 2)

        if show_metrics:
            metrics_surf = self.font_small.render(f"ACC:{accuracy:5.1f}%  WPM:{wpm:4.1f}", True, S.INK_DARK)
        else:
            metrics_surf = self.font_small.render("ACC/WPM hidden (Settings)", True, S.INK_MUTED)
        surface.blit(metrics_surf, (x_text, self.rect.y + 70))

        badge_col = S.BOSS_CRIMSON if is_boss else S.CATEGORY_COLORS.get(category, S.ACCENT_AMBER)
        badge_rect = pygame.Rect(x_text, self.rect.y + 92, 212, 22)
        pygame.draw.rect(surface, badge_col, badge_rect, border_radius=4)
        if is_boss:
            cat_label = "FINAL BOSS: QUEEN ANT" if is_final else "BOSS PARAGRAPH MODE"
        else:
            cat_label = f"BANK: {S.CATEGORY_LABELS.get(category, category)}"
        mode_surf = self.font_small.render(cat_label, True, (255, 255, 255))
        surface.blit(mode_surf, (badge_rect.x + 8, badge_rect.y + 4))

        if mode == S.MODE_STORY:
            cx, cy = x_text + 7, self.rect.y + 125
            pygame.draw.circle(surface, (176, 128, 30), (cx, cy + 1), 7)
            pygame.draw.circle(surface, S.COIN_GOLD, (cx, cy), 7)
            pygame.draw.circle(surface, (255, 236, 150), (cx - 2, cy - 2), 2)
            coin_surf = self.font_small.render(f"{coins} COINS", True, S.INK_DARK)
            surface.blit(coin_surf, (x_text + 18, self.rect.y + 118))
            hint = "[F1-F3] Skills"
            hint_surf = self.font_small.render(hint, True, S.INK_MUTED)
            surface.blit(hint_surf, (self.rect.right - hint_surf.get_width() - 8, self.rect.y + 118))
        else:
            hint_surf = self.font_small.render("[F1-F3] Skills", True, S.INK_MUTED)
            surface.blit(hint_surf, (x_text, self.rect.y + 118))
        hint2 = self.font_small.render("[ESC] Pause  [CTRL+M] Audio", True, S.INK_MUTED)
        surface.blit(hint2, (x_text, self.rect.y + 139))


class BossTerminalScreen:
    """
    Compact mini-monitor situated between the yellow notepad and matcha mug during Boss Levels.
    Displays the paragraph to copy and highlights sentence keywords that deal damage to the Boss Ant.
    """

    def __init__(self):
        self.rect = pygame.Rect(*S.BOSS_SCREEN_RECT)
        self.font_header = pygame.font.SysFont("consolas", 13, bold=True)
        self.font_para = pygame.font.SysFont("consolas", 15, bold=True)
        self.cursor_timer = 0.0

    def update(self, dt: float):
        self.cursor_timer += dt

    def draw(
        self,
        surface: pygame.Surface,
        boss_number: int,
        full_text: str,
        typed_index: int,
        keyword_spans: list[tuple[int, int, str, bool]],
        boss_hp: int,
        boss_max_hp: int,
        error_flash: bool = False,
        is_final: bool = False,
    ):
        # Desk shadow & outer monitor bezel
        pygame.draw.rect(surface, S.DESK_SHADOW, self.rect.move(4, 6), border_radius=10)
        pygame.draw.rect(surface, S.MONITOR_BEZEL_EDGE, self.rect, border_radius=10)
        bezel_inner = self.rect.inflate(-6, -6)
        pygame.draw.rect(surface, S.MONITOR_BEZEL, bezel_inner, border_radius=8)

        # Top status bar inside monitor
        header_h = 22
        crt_rect = pygame.Rect(
            bezel_inner.x + 8,
            bezel_inner.y + header_h + 4,
            bezel_inner.w - 16,
            bezel_inner.h - header_h - 12,
        )
        crt_bg = (68, 26, 26) if error_flash else S.MONITOR_CRT_BG
        pygame.draw.rect(surface, crt_bg, crt_rect, border_radius=6)
        border_col = S.INPUT_INVALID if error_flash else S.ACCENT_AMBER
        pygame.draw.rect(surface, border_col, crt_rect, width=2, border_radius=6)

        # Header title & Boss HP pips
        title = "FINAL BOSS · QUEEN ANT" if is_final else f"BOSS #{boss_number} · TYPE IT (GOLD = DAMAGE)"
        lbl = self.font_header.render(title, True, (255, 224, 130))
        surface.blit(lbl, (bezel_inner.x + 10, bezel_inner.y + 5))

        hp_lbl = self.font_header.render(f"HP:{boss_hp}/{boss_max_hp}", True, (255, 128, 128))
        surface.blit(hp_lbl, (bezel_inner.right - hp_lbl.get_width() - 10, bezel_inner.y + 5))

        # Build per-character color map
        n = len(full_text)
        char_colors = [S.MONITOR_TEXT_UNTYPED] * n
        for i in range(min(typed_index, n)):
            char_colors[i] = S.MONITOR_TEXT_TYPED

        for start, end, _kw, defeated in keyword_spans:
            for idx in range(start, min(end, n)):
                if defeated:
                    char_colors[idx] = S.MONITOR_KEYWORD_DONE
                elif idx < typed_index:
                    char_colors[idx] = (180, 255, 140)
                else:
                    char_colors[idx] = S.MONITOR_KEYWORD

        # Word-wrap paragraph characters into lines inside crt_rect
        pad_x = 10
        pad_y = 8
        max_w = crt_rect.w - pad_x * 2
        char_w = self.font_para.size("A")[0]
        line_h = 20
        max_cols = max(10, max_w // char_w)

        lines: list[list[int]] = []
        cur_line: list[int] = []
        i = 0
        while i < n:
            # Find next word boundary (including trailing space)
            j = i
            while j < n and full_text[j] != " ":
                j += 1
            while j < n and full_text[j] == " ":
                j += 1
            word_len = j - i
            if cur_line and len(cur_line) + word_len > max_cols:
                lines.append(cur_line)
                cur_line = []
            for k in range(i, j):
                cur_line.append(k)
            i = j
        if cur_line:
            lines.append(cur_line)

        # Auto-scroll vertically if paragraph exceeds visible lines (5 lines fit comfortably)
        visible_rows = max(1, (crt_rect.h - pad_y * 2) // line_h)
        cursor_row = 0
        for r_idx, idxs in enumerate(lines):
            if idxs and idxs[0] <= typed_index <= idxs[-1] + 1:
                cursor_row = r_idx
                break
        start_row = max(0, min(len(lines) - visible_rows, cursor_row - 1))
        shown_lines = lines[start_row : start_row + visible_rows]

        blink_on = int(self.cursor_timer * 4) % 2 == 0
        for r_offset, char_idxs in enumerate(shown_lines):
            y = crt_rect.y + pad_y + r_offset * line_h
            x = crt_rect.x + pad_x
            for c_idx in char_idxs:
                ch = full_text[c_idx]
                col = char_colors[c_idx]

                # Draw active cursor highlight box on the next expected character
                if c_idx == typed_index:
                    cursor_rect = pygame.Rect(x - 1, y - 1, char_w + 2, line_h - 2)
                    box_col = S.MONITOR_KEYWORD if blink_on else (74, 118, 92)
                    pygame.draw.rect(surface, box_col, cursor_rect, border_radius=3)
                    ch_col = (20, 28, 22) if blink_on else (255, 255, 255)
                    ch_surf = self.font_para.render(ch, True, ch_col)
                else:
                    ch_surf = self.font_para.render(ch, True, col)

                surface.blit(ch_surf, (x, y))
                x += char_w


    def draw_timer(self, surface: pygame.Surface, remaining: float, total: float, slowed: bool = False):
        """Boss countdown bar directly under the mini-monitor."""
        bar = pygame.Rect(self.rect.x, self.rect.bottom + 6, self.rect.w, 18)
        pygame.draw.rect(surface, S.DESK_SHADOW, bar.move(2, 3), border_radius=8)
        pygame.draw.rect(surface, (32, 26, 24), bar, border_radius=8)
        ratio = max(0.0, min(1.0, remaining / total)) if total > 0 else 0.0
        if ratio > 0.5:
            col = (88, 196, 104)
        elif ratio > 0.25:
            col = (232, 170, 48)
        else:
            col = (226, 64, 58)
        if remaining <= 5.0 and int(self.cursor_timer * 6) % 2 == 0:
            col = (255, 110, 96)
        if slowed:
            col = (120, 200, 150)
        fill = bar.inflate(-4, -4)
        fill.w = int(fill.w * ratio)
        if fill.w > 0:
            pygame.draw.rect(surface, col, fill, border_radius=6)
        pygame.draw.rect(surface, (238, 226, 200), bar, width=2, border_radius=8)
        txt = f"BOSS TIMER {remaining:4.1f}s" + ("  (SLOWED)" if slowed else "")
        t_surf = self.font_header.render(txt, True, (255, 255, 255))
        sh = self.font_header.render(txt, True, (20, 16, 14))
        surface.blit(sh, sh.get_rect(center=(bar.centerx + 1, bar.centery + 1)))
        surface.blit(t_surf, t_surf.get_rect(center=bar.center))


class MatchaMug:
    """Top-right ceramic mug filled with frothy green Matcha Latte; vibrates when breached."""

    def __init__(self):
        self.center = S.MUG_CENTER
        self.radius = S.MUG_RADIUS
        self.shake_timer = 0.0
        self.shake_duration = 0.65
        self.ripple_timer = 0.0

    def trigger_breach(self):
        self.shake_timer = self.shake_duration
        self.ripple_timer = 0.85

    def update(self, dt: float):
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
        if self.ripple_timer > 0:
            self.ripple_timer = max(0.0, self.ripple_timer - dt)

    def draw(
        self,
        surface: pygame.Surface,
        lives: int = S.STARTING_LIVES,
        max_lives: int = S.STARTING_LIVES,
        shield: float = 0.0,
        t: float = 0.0,
    ):
        ox, oy = 0, 0
        if self.shake_timer > 0:
            decay = self.shake_timer / self.shake_duration
            amp = 9.0 * decay
            ox = int(round(math.sin(self.shake_timer * 95.0) * amp))
            oy = int(round(math.cos(self.shake_timer * 82.0) * (amp * 0.75)))

        cx = self.center[0] + ox
        cy = self.center[1] + oy

        # Wooden coaster
        pygame.draw.circle(surface, S.DESK_SHADOW, (self.center[0] + 5, self.center[1] + 7), self.radius + 12)
        pygame.draw.circle(surface, (186, 146, 102), self.center, self.radius + 10)
        pygame.draw.circle(surface, (158, 118, 78), self.center, self.radius + 10, 3)

        # Mug handle
        handle_rect = pygame.Rect(cx + self.radius - 10, cy - 16, 30, 32)
        pygame.draw.rect(surface, S.MUG_CERAMIC, handle_rect, width=9, border_radius=12)
        pygame.draw.rect(surface, (205, 198, 186), handle_rect, width=2, border_radius=12)

        # Outer ceramic wall & interior base
        pygame.draw.circle(surface, S.MUG_CERAMIC, (cx, cy), self.radius)
        inner_r = self.radius - 8
        pygame.draw.circle(surface, S.MUG_INTERIOR, (cx, cy), inner_r)

        # Matcha Latte fill level (shrinks as lives are lost)
        fill_ratio = max(0.0, min(1.0, lives / float(max(1, max_lives))))
        if fill_ratio > 0:
            liquid_r = max(10, int(inner_r * (0.28 + 0.72 * fill_ratio)))
            if fill_ratio < 1.0:
                pygame.draw.circle(surface, (162, 188, 134), (cx, cy), inner_r - 3, 2)
            pygame.draw.circle(surface, S.MATCHA_BASE, (cx, cy), liquid_r)
            pygame.draw.circle(surface, S.MATCHA_DEEP, (cx, cy), liquid_r, 3)

            # Frothy matcha latte art swirl & micro-foam bubbles
            if liquid_r >= 22:
                swirl_box = (
                    cx - int(liquid_r * 0.56),
                    cy - int(liquid_r * 0.56),
                    int(liquid_r * 1.12),
                    int(liquid_r * 1.12),
                )
                pygame.draw.arc(surface, S.MATCHA_SWIRL, swirl_box, 0.2, 4.1, 4)
                pygame.draw.circle(surface, S.MATCHA_FOAM, (cx - 11, cy - 10), 5)
                pygame.draw.circle(surface, S.MATCHA_FOAM, (cx + 10, cy - 12), 4)
                pygame.draw.circle(surface, S.MATCHA_FOAM, (cx + 5, cy + 11), 4)
                pygame.draw.circle(surface, S.MATCHA_FOAM, (cx - 6, cy + 14), 3)

        # Ceramic top rim
        pygame.draw.circle(surface, S.MUG_RIM, (cx, cy), self.radius, 5)

        # Breach shockwave ripple inside mug
        if self.ripple_timer > 0:
            prog = 1.0 - (self.ripple_timer / 0.85)
            rip_r = int(10 + prog * (inner_r - 10))
            pygame.draw.circle(surface, (238, 102, 86), (cx, cy), rip_r, 3)

        # Sugar Shield bubble
        if shield > 0 and (shield >= 2.0 or int(t * 8) % 2 == 0):
            pulse = 0.5 + 0.5 * math.sin(t * 6.0)
            r = self.radius + 18 + int(pulse * 4)
            bub = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
            c = r + 4
            pygame.draw.circle(bub, (150, 210, 255, 60), (c, c), r)
            pygame.draw.circle(bub, (200, 236, 255, 210), (c, c), r, 3)
            for k in range(6):
                ang = t * 1.4 + k * (math.tau / 6)
                sx = c + int(math.cos(ang) * (r - 8))
                sy = c + int(math.sin(ang) * (r - 8))
                pygame.draw.rect(bub, (255, 255, 255, 220), (sx - 2, sy - 2, 5, 5), border_radius=1)
            surface.blit(bub, (self.center[0] - c, self.center[1] - c))


class MechanicalKeyboard:
    """
    88-key Tenkeyless (TKL) mechanical keyboard: function row + PRT/SCR/PAU, full number row,
    QWERTY/ASDF/ZXCV, modifiers + spacebar, INS/HOME/PGUP/DEL/END/PGDN nav cluster and inverted-T arrows.
    Themeable, mouse/touch hit-testable (key_at), with per-key press / kill / error flashes.
    """

    FLASH_TIME = 0.36

    def __init__(self, theme: str = S.DEFAULT_KEYBOARD_THEME):
        self.keys: list[dict] = []
        self.key_by_id: dict[str, dict] = {}
        self.key_by_code: dict[int, str] = {}
        self.key_by_char: dict[str, str] = {}
        self.key_timers: dict[str, float] = {}
        self.key_modes: dict[str, str] = {}   # "press" | "valid" | "invalid"
        self.hover_id: str | None = None
        self.theme_key = S.DEFAULT_KEYBOARD_THEME
        self.theme = S.KEYBOARD_THEMES[self.theme_key]
        self.set_theme(theme)

        self.font_key = pygame.font.SysFont("consolas", 13, bold=True)
        self.font_mod = pygame.font.SysFont("consolas", 10, bold=True)
        self.font_skill = pygame.font.SysFont("consolas", 10, bold=True)

        self.chassis_rect = pygame.Rect(*S.KB_RECT)
        self._build_layout()

    # Backwards-compatible alias
    @property
    def active_timers(self) -> dict[str, float]:
        return self.key_timers

    def set_theme(self, theme_key: str):
        if theme_key in S.KEYBOARD_THEMES:
            self.theme_key = theme_key
            self.theme = S.KEYBOARD_THEMES[theme_key]

    def _build_layout(self):
        pad_x, pad_top, pad_bot, gap = 14, 12, 12, 4
        fn_gap = 6  # extra breathing room under the function row
        inner_w = self.chassis_rect.w - pad_x * 2
        inner_h = self.chassis_rect.h - pad_top - pad_bot - fn_gap
        ux = inner_w / S.KB_GRID_UNITS
        uy = inner_h / 6.0
        for kid, label, code, x_u, row, w_u, ch in S.KEYBOARD_TKL:
            x = self.chassis_rect.x + pad_x + x_u * ux
            y = self.chassis_rect.y + pad_top + row * uy + (fn_gap if row > 0 else 0)
            rect = pygame.Rect(int(round(x + gap / 2)), int(round(y + gap / 2)),
                               int(round(w_u * ux - gap)), int(round(uy - gap)))
            entry = {
                "id": kid, "label": label, "code": code, "rect": rect, "char": ch, "row": row,
                "is_mod": not (len(label) == 1 and label.isalnum()),
            }
            self.keys.append(entry)
            self.key_by_id[kid] = entry
            if code is not None:
                self.key_by_code[code] = kid
            if ch is not None:
                self.key_by_char[ch.upper()] = kid

    # ------------------------------------------------------------------
    def key_at(self, pos) -> dict | None:
        """Mouse / touch hit-test: returns the key dict under `pos`, or None."""
        if not self.chassis_rect.collidepoint(pos):
            return None
        for key in self.keys:
            if key["rect"].collidepoint(pos):
                return key
        return None

    def set_hover(self, pos):
        key = self.key_at(pos) if pos is not None else None
        self.hover_id = key["id"] if key else None

    def reset(self):
        """Neutral keyboard: no pressed keys, no flashes (used on every PLAYING enter/exit)."""
        self.key_timers.clear()
        self.key_modes.clear()
        self.hover_id = None

    def press_id(self, key_id: str, duration: float = 0.22, mode: str = "press"):
        if key_id in self.key_by_id:
            self.key_timers[key_id] = max(self.key_timers.get(key_id, 0.0), duration)
            if mode != "press" or self.key_modes.get(key_id) not in ("valid", "invalid"):
                self.key_modes[key_id] = mode

    def trigger_key_code(self, key_code: int, duration: float = 0.22):
        key_id = self.key_by_code.get(key_code)
        if key_id:
            self.press_id(key_id, duration)

    def trigger_word_flash(self, word: str, valid: bool):
        mode = "valid" if valid else "invalid"
        for ch in word.upper():
            key_id = self.key_by_char.get(ch)
            if key_id:
                self.key_timers[key_id] = self.FLASH_TIME
                self.key_modes[key_id] = mode
        if valid and "ENTER" in self.key_by_id:
            self.key_timers["ENTER"] = self.FLASH_TIME
            self.key_modes["ENTER"] = mode

    def flash_error(self, chars: str):
        """Crimson flash on the keys of a mistyped prefix (no ENTER)."""
        for ch in chars.upper():
            key_id = self.key_by_char.get(ch)
            if key_id:
                self.key_timers[key_id] = self.FLASH_TIME
                self.key_modes[key_id] = "invalid"

    def update(self, dt: float):
        for key_id in list(self.key_timers):
            nt = self.key_timers[key_id] - dt
            if nt <= 0:
                del self.key_timers[key_id]
                self.key_modes.pop(key_id, None)
            else:
                self.key_timers[key_id] = nt

    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface, skill_states: list[dict] | None = None, t: float = 0.0):
        th = self.theme
        pygame.draw.rect(surface, S.DESK_SHADOW, self.chassis_rect.move(0, 8), border_radius=14)
        pygame.draw.rect(surface, th["frame_edge"], self.chassis_rect, border_radius=12)
        inner_case = self.chassis_rect.inflate(-8, -8)
        pygame.draw.rect(surface, th["frame"], inner_case, border_radius=10)

        skill_ids = {"F1": 0, "F2": 1, "F3": 2}
        for key in self.keys:
            rect = key["rect"]
            lit = key["id"] in self.key_timers
            mode = self.key_modes.get(key["id"], "press")
            press_offset = 2 if lit else 0
            if lit and mode == "valid":
                face_col, bevel_col = S.KEY_VALID_FACE, (68, 168, 92)
            elif lit and mode == "invalid":
                face_col, bevel_col = S.KEY_INVALID_FACE, (182, 62, 62)
            elif lit:
                face_col, bevel_col = S.KEY_ACTIVE_FACE, S.KEY_ACTIVE_BEVEL
            elif key["is_mod"]:
                face_col, bevel_col = th["mod"], th["mod_bevel"]
            else:
                face_col, bevel_col = th["key"], th["key_bevel"]

            pygame.draw.rect(surface, bevel_col, rect, border_radius=5)
            top_rect = pygame.Rect(rect.x + 2, rect.y + 1 + press_offset, rect.w - 4, rect.h - 5)
            pygame.draw.rect(surface, face_col, top_rect, border_radius=4)
            if key["id"] == self.hover_id and not lit:
                hl = pygame.Surface(top_rect.size, pygame.SRCALPHA)
                hl.fill((255, 255, 255, 60))
                surface.blit(hl, top_rect.topleft)
                pygame.draw.rect(surface, S.ACCENT_AMBER, top_rect, width=2, border_radius=4)

            sk_idx = skill_ids.get(key["id"])
            if skill_states is not None and sk_idx is not None and sk_idx < len(skill_states):
                self._draw_skill_cap(surface, top_rect, key["label"], skill_states[sk_idx], t)
                continue

            legend = th["legend"] if not lit else S.KEY_TEXT
            font = self.font_mod if key["is_mod"] else self.font_key
            if key["id"] in ("UP", "DOWN", "LEFT", "RIGHT"):
                self._draw_arrow(surface, top_rect, key["id"], legend)
                continue
            lbl_surf = font.render(key["label"], True, legend)
            surface.blit(lbl_surf, lbl_surf.get_rect(center=top_rect.center))

    @staticmethod
    def _draw_arrow(surface, r: pygame.Rect, direction: str, col):
        cx, cy, s = r.centerx, r.centery, 5
        pts = {
            "UP": [(cx, cy - s), (cx - s, cy + s - 1), (cx + s, cy + s - 1)],
            "DOWN": [(cx, cy + s), (cx - s, cy - s + 1), (cx + s, cy - s + 1)],
            "LEFT": [(cx - s, cy), (cx + s - 1, cy - s), (cx + s - 1, cy + s)],
            "RIGHT": [(cx + s, cy), (cx - s + 1, cy - s), (cx - s + 1, cy + s)],
        }[direction]
        pygame.draw.polygon(surface, col, pts)

    def _draw_skill_cap(self, surface: pygame.Surface, r: pygame.Rect, fkey: str, st: dict, t: float):
        """Skill keycap: colored face, cooldown curtain + gauge, padlock when locked, ready glow."""
        col = st["color"]
        locked = st["locked"]
        charge = st["charge"]
        face = (92, 90, 96) if locked else tuple(min(255, int(c * 0.55 + 255 * 0.45)) for c in col)
        pygame.draw.rect(surface, face, r, border_radius=4)
        if not locked and charge < 1.0:
            cover_h = int(r.h * (1.0 - charge))
            veil = pygame.Surface((r.w, max(1, cover_h)), pygame.SRCALPHA)
            veil.fill((20, 18, 24, 150))
            surface.blit(veil, (r.x, r.y))
            pygame.draw.rect(surface, (40, 36, 40), (r.x + 3, r.bottom - 5, r.w - 6, 3))
            pygame.draw.rect(surface, col, (r.x + 3, r.bottom - 5, int((r.w - 6) * charge), 3))
        if not locked and charge >= 1.0:
            glow = 2 + int(1.0 + 1.0 * math.sin(t * 6.0))
            pygame.draw.rect(surface, col, r.inflate(2, 2), width=glow, border_radius=5)
        if st.get("active"):
            pygame.draw.rect(surface, (255, 246, 160), r.inflate(4, 4), width=2, border_radius=6)

        txt_col = (230, 228, 232) if locked else S.KEY_TEXT
        surface.blit(self.font_skill.render(fkey, True, txt_col), (r.x + 3, r.y + 1))
        if locked:
            name = self.font_skill.render(f"LV{st['unlock']}", True, (255, 210, 120))
            lx, ly = r.right - 11, r.y + 3
            pygame.draw.rect(surface, (255, 210, 120), (lx, ly + 3, 7, 6), border_radius=1)
            pygame.draw.arc(surface, (255, 210, 120), (lx + 1, ly - 1, 5, 7), 0, math.pi, 2)
        elif charge < 1.0:
            name = self.font_skill.render(f"{st['remaining']:.0f}s", True, (255, 255, 255))
        else:
            short = {"SPLASH": "SPLASH", "ESPRESSO": "ESPRSO", "SHIELD": "SHIELD"}.get(st["short"], st["short"])
            name = self.font_skill.render(short, True, S.KEY_TEXT)
        surface.blit(name, name.get_rect(center=(r.centerx, r.centery + 5)))


def draw_keyboard_preview(surface: pygame.Surface, rect: pygame.Rect, theme_key: str, t: float = 0.0):
    """Live mini-preview of a keyboard theme (frame + 4 rows of keycaps, one amber-pressed key)."""
    th = S.KEYBOARD_THEMES.get(theme_key, S.KEYBOARD_THEMES[S.DEFAULT_KEYBOARD_THEME])
    pygame.draw.rect(surface, S.DESK_SHADOW, rect.move(0, 4), border_radius=9)
    pygame.draw.rect(surface, th["frame_edge"], rect, border_radius=9)
    pygame.draw.rect(surface, th["frame"], rect.inflate(-6, -6), border_radius=7)
    rows = [[1] * 10 + [1.6], [1.4] + [1] * 9 + [1.4], [1.8] + [1] * 8 + [1.9], [1.3, 1.3, 6.0, 1.3, 1.3]]
    inner = rect.inflate(-16, -14)
    kh = (inner.h - 3 * 3) / 4
    pressed = int(t * 2.5) % 10
    font = pygame.font.SysFont("consolas", 9, bold=True)
    legends = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]
    for ri, units in enumerate(rows):
        uw = (inner.w - 3 * (len(units) - 1)) / sum(units)
        x = float(inner.x)
        y = inner.y + ri * (kh + 3)
        for ki, u in enumerate(units):
            w = u * uw
            kr = pygame.Rect(int(x), int(y), int(w), int(kh))
            is_mod = u > 1.05 or ri == 0 and ki == len(units) - 1
            lit = ri == 1 and ki == 1 + pressed % 9
            face = S.KEY_ACTIVE_FACE if lit else (th["mod"] if is_mod else th["key"])
            bev = S.KEY_ACTIVE_BEVEL if lit else (th["mod_bevel"] if is_mod else th["key_bevel"])
            pygame.draw.rect(surface, bev, kr, border_radius=3)
            pygame.draw.rect(surface, face, kr.inflate(-2, -3).move(0, -1), border_radius=3)
            if 0 < ri < 4 and not is_mod:
                idx = ki - 1
                if 0 <= idx < len(legends[ri - 1]) if ri - 1 < 3 else False:
                    ls = font.render(legends[ri - 1][idx], True, S.KEY_TEXT if lit else th["legend"])
                    surface.blit(ls, ls.get_rect(center=kr.center))
            x += w + 3


class ExplosionEffect:
    """Exploding Ant AoE blast: flash, shockwave ring at blast radius, flying debris."""

    def __init__(self, x: float, y: float, radius: float):
        self.x, self.y = x, y
        self.radius = radius
        self.max_timer = 0.55
        self.timer = self.max_timer
        rng = random.Random()
        self.debris = [
            (rng.uniform(0, math.tau), rng.uniform(0.5, 1.0), rng.randint(2, 5)) for _ in range(16)
        ]

    def update(self, dt: float) -> bool:
        self.timer -= dt
        return self.timer > 0

    def draw(self, surface: pygame.Surface):
        p = 1.0 - max(0.0, self.timer) / self.max_timer
        cx, cy = int(self.x), int(self.y)
        r = int(self.radius * (0.25 + 0.75 * min(1.0, p * 1.6)))
        size = int(self.radius * 2 + 20)
        layer = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        alpha = int(170 * (1.0 - p))
        pygame.draw.circle(layer, (255, 180, 60, alpha // 2), (c, c), r)
        pygame.draw.circle(layer, (255, 236, 160, alpha), (c, c), max(4, int(r * 0.45 * (1.0 - p))))
        pygame.draw.circle(layer, (255, 120, 40, alpha), (c, c), r, 4)
        surface.blit(layer, (cx - c, cy - c))
        for ang, spd, rad in self.debris:
            d = self.radius * spd * p
            dx = cx + int(math.cos(ang) * d)
            dy = cy + int(math.sin(ang) * d)
            pygame.draw.circle(surface, (70, 40, 26) if rad % 2 else (255, 150, 50), (dx, dy), max(1, int(rad * (1 - p))))


class StudentPortrait:
    """
    Procedural VN bust portrait: student in a blue school uniform (white collar, blue polo/blazer).
    Expressions: neutral, happy, worried, shocked, determined. Mouth flaps while `talking`.
    """

    def draw(
        self,
        surface: pygame.Surface,
        cx: int,
        base_y: int,
        expression: str = "neutral",
        talking: bool = False,
        t: float = 0.0,
        scale: float = 1.0,
    ):
        s = scale
        bob = int(math.sin(t * 2.2) * 2 * s)
        by = base_y + bob

        def R(x, y, w, h):
            return pygame.Rect(int(cx + x * s), int(by + y * s), int(w * s), int(h * s))

        def P(x, y):
            return (int(cx + x * s), int(by + y * s))

        # Soft drop shadow behind bust
        shadow = pygame.Surface((int(260 * s), int(60 * s)), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 70), shadow.get_rect())
        surface.blit(shadow, (cx - int(130 * s), base_y - int(18 * s)))

        # --- Torso: blue school uniform ---
        torso = [P(-118, 0), P(-104, -78), P(-62, -112), P(62, -112), P(104, -78), P(118, 0)]
        pygame.draw.polygon(surface, S.UNIFORM_BLUE, torso)
        pygame.draw.polygon(surface, S.UNIFORM_BLUE_DARK, torso, max(2, int(3 * s)))
        # Sleeve seams
        pygame.draw.line(surface, S.UNIFORM_BLUE_DARK, P(-78, -96), P(-86, 0), max(1, int(2 * s)))
        pygame.draw.line(surface, S.UNIFORM_BLUE_DARK, P(78, -96), P(86, 0), max(1, int(2 * s)))
        # Neck
        pygame.draw.rect(surface, S.SKIN_SHADE, R(-18, -132, 36, 30), border_radius=int(6 * s))
        # White collar wings
        pygame.draw.polygon(surface, S.UNIFORM_COLLAR, [P(-46, -112), P(-4, -112), P(-8, -78), P(-34, -88)])
        pygame.draw.polygon(surface, S.UNIFORM_COLLAR, [P(46, -112), P(4, -112), P(8, -78), P(34, -88)])
        pygame.draw.polygon(surface, (196, 200, 214), [P(-46, -112), P(-4, -112), P(-8, -78), P(-34, -88)], 2)
        pygame.draw.polygon(surface, (196, 200, 214), [P(46, -112), P(4, -112), P(8, -78), P(34, -88)], 2)
        # Placket & buttons
        pygame.draw.line(surface, S.UNIFORM_BLUE_DARK, P(0, -104), P(0, -40), max(1, int(2 * s)))
        for yy in (-92, -70, -50):
            pygame.draw.circle(surface, (236, 236, 244), P(0, yy), max(2, int(3 * s)))
        # Generic school patch (no logo)
        pygame.draw.circle(surface, (238, 196, 64), P(-56, -64), int(11 * s))
        pygame.draw.circle(surface, S.UNIFORM_BLUE_DARK, P(-56, -64), int(11 * s), max(1, int(2 * s)))
        pygame.draw.circle(surface, (255, 236, 160), P(-56, -64), int(4 * s))

        # --- Head ---
        head = R(-58, -258, 116, 132)
        pygame.draw.ellipse(surface, S.SKIN, head)
        # Ears
        pygame.draw.ellipse(surface, S.SKIN_SHADE, R(-66, -200, 16, 26))
        pygame.draw.ellipse(surface, S.SKIN_SHADE, R(50, -200, 16, 26))
        # Hair: cap + bangs
        pygame.draw.ellipse(surface, S.HAIR, R(-64, -282, 128, 66))
        pygame.draw.rect(surface, S.HAIR, R(-64, -250, 12, 46), border_radius=int(5 * s))
        pygame.draw.rect(surface, S.HAIR, R(52, -250, 12, 46), border_radius=int(5 * s))
        bangs = [P(-62, -214), P(-52, -246), P(-30, -236), P(-20, -252), P(2, -232),
                 P(18, -250), P(34, -232), P(52, -246), P(62, -214), P(60, -236), P(0, -272), P(-60, -236)]
        pygame.draw.polygon(surface, S.HAIR, bangs)
        pygame.draw.arc(surface, (82, 70, 72), R(-40, -268, 50, 30), 0.6, 2.4, max(1, int(2 * s)))

        # --- Brows ---
        brow_w = max(2, int(4 * s))
        if expression in ("worried", "shocked"):
            pygame.draw.line(surface, S.HAIR, P(-38, -212), P(-14, -220), brow_w)
            pygame.draw.line(surface, S.HAIR, P(38, -212), P(14, -220), brow_w)
        elif expression == "determined":
            pygame.draw.line(surface, S.HAIR, P(-38, -222), P(-12, -212), brow_w)
            pygame.draw.line(surface, S.HAIR, P(38, -222), P(12, -212), brow_w)
        else:
            pygame.draw.line(surface, S.HAIR, P(-38, -216), P(-14, -219), brow_w)
            pygame.draw.line(surface, S.HAIR, P(38, -216), P(14, -219), brow_w)

        # --- Eyes ---
        blink = (t % 3.4) < 0.12 and expression != "happy"
        for side in (-1, 1):
            ex = 26 * side
            if expression == "happy":
                pygame.draw.arc(surface, (40, 30, 30), R(ex - 11, -206, 22, 16), 0.2, math.pi - 0.2, max(2, int(3 * s)))
            elif blink:
                pygame.draw.line(surface, (40, 30, 30), P(ex - 10, -196), P(ex + 10, -196), max(2, int(3 * s)))
            elif expression == "shocked":
                pygame.draw.ellipse(surface, (255, 255, 255), R(ex - 11, -208, 22, 24))
                pygame.draw.ellipse(surface, (40, 30, 30), R(ex - 11, -208, 22, 24), max(1, int(2 * s)))
                pygame.draw.circle(surface, (40, 30, 30), P(ex, -196), max(2, int(4 * s)))
            else:
                h = 14 if expression == "determined" else 20
                pygame.draw.ellipse(surface, (40, 30, 30), R(ex - 9, -205 + (20 - h) // 2, 18, h))
                pygame.draw.circle(surface, (110, 82, 60), P(ex, -195), max(2, int(5 * s)))
                pygame.draw.circle(surface, (255, 255, 255), P(ex - 3, -199), max(1, int(3 * s)))

        # Blush / sweat
        if expression == "happy":
            for side in (-1, 1):
                blush = pygame.Surface((int(24 * s), int(12 * s)), pygame.SRCALPHA)
                pygame.draw.ellipse(blush, (240, 120, 120, 110), blush.get_rect())
                surface.blit(blush, P(side * 38 - 12, -182))
        if expression in ("worried", "shocked"):
            sx, sy = P(50, -226)
            pygame.draw.polygon(surface, (150, 210, 255), [(sx, sy - int(10 * s)), (sx - int(6 * s), sy + int(4 * s)), (sx + int(6 * s), sy + int(4 * s))])
            pygame.draw.circle(surface, (150, 210, 255), (sx, sy + int(4 * s)), int(6 * s))

        # --- Mouth ---
        mouth_open = talking and int(t * 11) % 2 == 0
        if mouth_open:
            h = 14 if expression in ("shocked",) else 10
            pygame.draw.ellipse(surface, (120, 40, 44), R(-9, -158, 18, h))
            pygame.draw.ellipse(surface, (232, 110, 110), R(-6, -158 + h - 5, 12, 4))
        elif expression == "happy":
            pygame.draw.arc(surface, (120, 40, 44), R(-14, -166, 28, 20), math.pi + 0.3, 2 * math.pi - 0.3, max(2, int(3 * s)))
        elif expression == "shocked":
            pygame.draw.ellipse(surface, (120, 40, 44), R(-7, -160, 14, 16))
        elif expression == "worried":
            pts = [P(-12, -150), P(-6, -154), P(0, -150), P(6, -154), P(12, -150)]
            pygame.draw.lines(surface, (120, 40, 44), False, pts, max(2, int(2 * s)))
        elif expression == "determined":
            pygame.draw.line(surface, (120, 40, 44), P(-12, -152), P(12, -154), max(2, int(3 * s)))
        else:
            pygame.draw.arc(surface, (120, 40, 44), R(-10, -160, 20, 12), math.pi + 0.4, 2 * math.pi - 0.4, max(2, int(2 * s)))


class Ant:
    """
    Marching ant entity (Worker, Scout, Tank, or Giant Boss Ant).
    Carries its target word pill and HP bar (for multi-HP ants/bosses).
    """

    def __init__(
        self,
        target_word: str,
        archetype: str,
        y_pos: float,
        speed_mult: float = 1.0,
        custom_hp: int | None = None,
    ):
        self.target_word = target_word.upper()
        self.archetype = archetype
        spec = S.ANT_TYPES[archetype]
        self.scale = spec["scale"]
        scale = 1.0 if archetype == "boss" else S.ANT_SPEED_SCALE
        self.speed = spec["speed"] * speed_mult * scale
        self.points = spec["points"]
        self.coins = spec.get("coins", 1)
        self.is_final = False
        hp_val = custom_hp if custom_hp is not None else spec["hp"]
        self.max_hp = hp_val
        self.hp = hp_val
        self.body_color = spec["body_color"]
        self.accent_color = spec["accent_color"]

        self.x = float(S.SPAWN_X)
        self.y = float(y_pos)
        self.base_y = float(y_pos)
        self.phase = random.uniform(0.0, math.tau)
        self.pulse_timer = 0.0
        self.hit_flash_timer = 0.0
        self.alive = True
        self.font_tag = pygame.font.SysFont("consolas", 16, bold=True)

    def take_hit(self, new_word: str) -> bool:
        self.hp -= 1
        self.pulse_timer = 0.40
        if self.hp <= 0:
            self.alive = False
            return True
        self.hit_flash_timer = 0.35
        knockback = 58.0 if self.archetype == "boss" else 42.0
        self.x = max(24.0, self.x - knockback)
        self.target_word = new_word.upper()
        return False

    def update(self, dt: float, speed_scale: float = 1.0) -> bool:
        self.x += self.speed * dt * speed_scale
        self.phase += dt * (self.speed * 0.28) * (speed_scale if speed_scale > 0 else 0.5)
        wobble = 2.0 if self.archetype == "boss" else 3.0
        self.y = self.base_y + math.sin(self.phase * 0.45) * wobble

        if self.pulse_timer > 0:
            self.pulse_timer = max(0.0, self.pulse_timer - dt)
        if self.hit_flash_timer > 0:
            self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)

        if self.x >= S.ANT_BREACH_X:
            self.alive = False
            return True
        return False

    def draw(self, surface: pygame.Surface, typed_prefix: str = "", slowed: bool = False, t: float = 0.0):
        s = self.scale
        cx, cy = int(self.x), int(self.y)

        if slowed:
            goo = pygame.Surface((int(52 * s), int(22 * s)), pygame.SRCALPHA)
            pygame.draw.ellipse(goo, (108, 170, 72, 120), goo.get_rect())
            surface.blit(goo, (cx - int(26 * s), cy + int(1 * s)))

        if self.archetype == "exploder":
            glow_r = int((20 + 5 * math.sin(t * 9.0 + self.phase)) * s)
            glow = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 140, 30, 70), (glow_r, glow_r), glow_r)
            surface.blit(glow, (cx - int(12 * s) - glow_r, cy - glow_r))

        if self.pulse_timer > 0:
            ring_r = int(26 * s + (1.0 - self.pulse_timer) * 18)
            ring_col = (255, 224, 96) if self.hp <= 0 else (120, 210, 255)
            pygame.draw.circle(surface, ring_col, (cx, cy), ring_r, 3)

        pygame.draw.ellipse(
            surface,
            S.DESK_SHADOW,
            (cx - int(18 * s), cy + int(5 * s), int(36 * s), int(10 * s)),
        )

        body_col = (232, 92, 68) if self.hit_flash_timer > 0 else self.body_color
        accent_col = (255, 148, 108) if self.hit_flash_timer > 0 else self.accent_color

        leg_offsets = [-7 * s, 0, 7 * s]
        for idx, lx in enumerate(leg_offsets):
            swing = math.sin(self.phase + idx * 1.4) * (4.5 * s)
            pygame.draw.line(
                surface,
                body_col,
                (cx + lx, cy - int(2 * s)),
                (cx + lx + swing, cy - int(13 * s)),
                max(1, int(2 * s)),
            )
            pygame.draw.line(
                surface,
                body_col,
                (cx + lx, cy + int(2 * s)),
                (cx + lx - swing, cy + int(13 * s)),
                max(1, int(2 * s)),
            )

        pygame.draw.ellipse(
            surface,
            body_col,
            (cx - int(20 * s), cy - int(7 * s), int(16 * s), int(14 * s)),
        )
        pygame.draw.ellipse(
            surface,
            accent_col,
            (cx - int(17 * s), cy - int(4 * s), int(9 * s), int(6 * s)),
        )

        if self.archetype == "exploder":
            ab = pygame.Rect(cx - int(20 * s), cy - int(7 * s), int(16 * s), int(14 * s))
            flick = 0.5 + 0.5 * math.sin(t * 12.0 + self.phase)
            hot = (255, int(150 + 80 * flick), 40)
            pygame.draw.ellipse(surface, hot, ab)
            for k in range(3):
                sx = ab.x + int((3 + k * 5) * s)
                pygame.draw.line(surface, (30, 24, 20), (sx, ab.y + 2), (sx - int(3 * s), ab.bottom - 2), max(1, int(2 * s)))
            pygame.draw.ellipse(surface, (90, 40, 20), ab, 1)
            # Fuse + spark
            fx, fy = ab.x - int(6 * s), cy - int(6 * s)
            pygame.draw.line(surface, (60, 50, 40), (ab.x + 2, cy - 2), (fx, fy), 2)
            spark_r = max(2, int((3 + 2 * flick) * s))
            pygame.draw.circle(surface, (255, 240, 120), (fx, fy), spark_r)
            pygame.draw.circle(surface, (255, 255, 255), (fx, fy), max(1, spark_r - 2))

        if self.archetype == "tank" and self.hp > 1:
            pygame.draw.arc(
                surface,
                (176, 184, 214),
                (cx - int(19 * s), cy - int(6 * s), int(14 * s), int(12 * s)),
                0.6,
                2.5,
                2,
            )

        pygame.draw.circle(surface, accent_col, (cx, cy), max(3, int(5.5 * s)))
        head_x = cx + int(10 * s)
        pygame.draw.circle(surface, body_col, (head_x, cy), max(3, int(5.5 * s)))

        if self.archetype == "thief":
            # Bandit mask across the head
            pygame.draw.rect(surface, (16, 14, 20), (head_x - int(6 * s), cy - int(3 * s), int(12 * s), max(2, int(4 * s))))
            pygame.draw.circle(surface, (255, 255, 255), (head_x + int(2 * s), cy - int(1 * s)), 1)

        # Boss Crown & glowing eyes
        if self.archetype == "boss":
            crown_pts = [
                (head_x - 8, cy - int(6 * s)),
                (head_x - 5, cy - int(14 * s)),
                (head_x, cy - int(9 * s)),
                (head_x + 5, cy - int(14 * s)),
                (head_x + 8, cy - int(6 * s)),
            ]
            pygame.draw.polygon(surface, (255, 206, 64), crown_pts)
            if self.is_final:
                for gx in (-5, 0, 5):
                    pygame.draw.circle(surface, (180, 60, 220), (head_x + gx, cy - int(9 * s)), 2)
                pygame.draw.circle(surface, (255, 80, 200), (head_x + 4, cy - 3), 4)
            else:
                pygame.draw.circle(surface, (255, 240, 120), (head_x + 4, cy - 3), 3)

        twitch = math.sin(self.phase * 1.3) * (2.0 * s)
        pygame.draw.line(
            surface,
            body_col,
            (head_x + int(4 * s), cy - int(2 * s)),
            (head_x + int(12 * s), cy - int(8 * s) + twitch),
            max(1, int(1.5 * s)),
        )
        pygame.draw.line(
            surface,
            body_col,
            (head_x + int(4 * s), cy + int(2 * s)),
            (head_x + int(12 * s), cy + int(8 * s) - twitch),
            max(1, int(1.5 * s)),
        )

        tag_y = cy - int(24 * s)
        if self.archetype == "boss":
            hud_x = max(96, min(S.WIDTH - 96, cx))
            self._draw_boss_hp_bar(surface, hud_x, tag_y - 22)
            self._draw_word_tag(surface, hud_x, tag_y, typed_prefix)
        else:
            self._draw_word_tag(surface, cx, tag_y, typed_prefix)

    BAR_COLORS = [(236, 68, 68), (240, 146, 46), (170, 82, 220), (250, 206, 60)]

    def _draw_boss_hp_bar(self, surface: pygame.Surface, cx: int, bar_y: int):
        """Multiple HP bars side by side: each bar holds BOSS_HP_PER_BAR hit points."""
        per = S.BOSS_HP_PER_BAR
        bars = max(1, math.ceil(self.max_hp / per))
        seg_w, gap, bar_h = 40, 5, 9
        total_w = bars * seg_w + (bars - 1) * gap
        x0 = cx - total_w // 2
        for b in range(bars):
            cap = min(per, self.max_hp - b * per)
            filled = max(0, min(cap, self.hp - b * per))
            r = pygame.Rect(x0 + b * (seg_w + gap), bar_y, seg_w, bar_h)
            pygame.draw.rect(surface, (32, 22, 22), r.inflate(4, 4), border_radius=4)
            if filled > 0:
                fr = pygame.Rect(r.x, r.y, int(seg_w * filled / cap), bar_h)
                pygame.draw.rect(surface, self.BAR_COLORS[b % len(self.BAR_COLORS)], fr, border_radius=3)
            for k in range(1, cap):
                tx = r.x + int(seg_w * k / cap)
                pygame.draw.line(surface, (32, 22, 22), (tx, r.y), (tx, r.bottom - 1), 1)

    def _draw_word_tag(self, surface: pygame.Surface, cx: int, tag_y: int, typed_prefix: str):
        word = self.target_word
        if not word:
            return
        is_boss = self.archetype == "boss"
        is_matching = bool(typed_prefix) and word.startswith(typed_prefix)
        matched_len = len(typed_prefix) if is_matching else 0

        full_surf = self.font_tag.render(word, True, (255, 255, 255))
        pill_rect = full_surf.get_rect(center=(cx, tag_y)).inflate(14, 6)

        pygame.draw.rect(surface, (42, 28, 18), pill_rect.move(1, 2), border_radius=6)
        if is_boss:
            bg_col = (64, 24, 28)
            border_col = S.MONITOR_KEYWORD
        else:
            bg_col = (34, 48, 40) if is_matching else (36, 32, 30)
            border_col = (118, 232, 146) if is_matching else (235, 226, 206)

        pygame.draw.rect(surface, bg_col, pill_rect, border_radius=6)
        pygame.draw.rect(surface, border_col, pill_rect, width=2, border_radius=6)

        text_x = pill_rect.x + 7
        text_y = pill_rect.y + 3
        if matched_len > 0:
            m_surf = self.font_tag.render(word[:matched_len], True, (118, 242, 148))
            r_surf = self.font_tag.render(word[matched_len:], True, (255, 250, 240))
            surface.blit(m_surf, (text_x, text_y))
            surface.blit(r_surf, (text_x + m_surf.get_width(), text_y))
        else:
            text_col = S.MONITOR_KEYWORD if is_boss else (255, 250, 240)
            w_surf = self.font_tag.render(word, True, text_col)
            surface.blit(w_surf, (text_x, text_y))


class SplatEffect:
    """Visual splat + floating score popup when an ant dies."""

    def __init__(self, x: float, y: float, points: int, color: tuple[int, int, int]):
        self.x = x
        self.y = y
        self.points = points
        self.color = color
        self.timer = 0.65
        self.max_timer = 0.65
        self.font = pygame.font.SysFont("consolas", 18, bold=True)
        rng = random.Random()
        self.droplets = [
            (rng.uniform(0, math.tau), rng.uniform(10, 26), rng.randint(3, 6))
            for _ in range(9)
        ]

    def update(self, dt: float) -> bool:
        self.timer -= dt
        return self.timer > 0

    def draw(self, surface: pygame.Surface):
        progress = 1.0 - (self.timer / self.max_timer)
        cx, cy = int(self.x), int(self.y)

        pygame.draw.circle(surface, self.color, (cx, cy), int(12 * (1.0 - progress * 0.4)))
        for angle, dist, rad in self.droplets:
            dx = cx + int(math.cos(angle) * dist * (0.4 + progress * 0.7))
            dy = cy + int(math.sin(angle) * dist * (0.4 + progress * 0.7))
            r = max(1, int(rad * (1.0 - progress * 0.6)))
            pygame.draw.circle(surface, self.color, (dx, dy), r)

        if self.points <= 0:
            return
        pts_surf = self.font.render(f"+{self.points}", True, (255, 244, 140))
        pts_shadow = self.font.render(f"+{self.points}", True, (45, 30, 18))
        py = cy - int(16 + progress * 24)
        surface.blit(pts_shadow, (cx - pts_surf.get_width() // 2 + 1, py + 1))
        surface.blit(pts_surf, (cx - pts_surf.get_width() // 2, py))
# audio.py
# One audio module for desktop AND the pygbag web build (replaces audio-pygbag.py).
# Desktop prefers .wav overrides; in the browser (sys.platform == "emscripten") it prefers .ogg.
import array
import math
import os
import random
import sys
import pygame
import settings as S


class SoundManager:
    """
    Audio manager with built-in procedural PCM SFX & chill coffee-shop lo-fi BGM,
    plus optional .wav/.ogg file overrides in assets/sfx/.
    SFX and BGM can be muted independently (persisted via SettingsStore).
    """

    SAMPLE_RATE = 44100
    IS_WEB = sys.platform == "emscripten"      
    SOUND_EXT = ".ogg" if IS_WEB else ".wav"

    SOUND_NAMES = (
        "key_1", "key_2", "key_3", "backspace", "squish", "armor", "invalid",
        "breach", "wave", "gameover", "boss", "explode", "splash", "espresso",
        "shield", "shield_block", "streak", "coin", "buy", "victory", "tick",
        "locked",
    )

    def __init__(self, sfx_dir: str = S.ASSETS_SFX_DIR, sfx_muted: bool = False, bgm_muted: bool = False):
        self.sfx_dir = sfx_dir
        self.sfx_muted = sfx_muted
        self.bgm_muted = bgm_muted
        self.enabled = False
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.bgm_tracks: dict[str, pygame.mixer.Sound] = {}
        self.bgm_channel: pygame.mixer.Channel | None = None
        self.current_bgm = ""

        self._init_mixer()
        if self.enabled:
            self._build_procedural_sounds()
            self._load_file_overrides()
            self.play_bgm("cafe")

    # ------------------------------------------------------------------
    @property
    def muted(self) -> bool:
        return self.sfx_muted and self.bgm_muted

    def _init_mixer(self):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=self.SAMPLE_RATE, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(14)
            self.enabled = True
        except pygame.error:
            self.enabled = False

    def _make_sound(self, samples: array.array, volume: float = 0.45) -> pygame.mixer.Sound:
        snd = pygame.mixer.Sound(buffer=samples.tobytes())
        snd.set_volume(volume)
        return snd

    def _synth_tone(
        self,
        freq_start: float,
        freq_end: float,
        duration: float,
        wave: str = "sine",
        gain: float = 0.35,
    ) -> array.array:
        n = int(self.SAMPLE_RATE * duration)
        buf = array.array("h")
        phase = 0.0
        rng = random.Random(int(freq_start * 7 + duration * 1000))
        for i in range(n):
            t = i / max(1, n - 1)
            freq = freq_start + (freq_end - freq_start) * t
            phase += (2.0 * math.pi * freq) / self.SAMPLE_RATE
            env = math.sin(math.pi * min(1.0, t * 14.0)) * ((1.0 - t) ** 1.6)
            if wave == "sine":
                val = math.sin(phase)
            elif wave == "triangle":
                val = (2.0 / math.pi) * math.asin(math.sin(phase))
            elif wave == "noise_pop":
                val = 0.65 * math.sin(phase) + 0.35 * math.sin(phase * 2.4 + math.sin(phase * 5.0))
            elif wave == "noise":
                val = 0.55 * (rng.random() * 2.0 - 1.0) + 0.45 * math.sin(phase)
            else:
                val = 1.0 if math.sin(phase) >= 0 else -1.0
            buf.append(int(max(-32767, min(32767, val * env * gain * 32767))))
        return buf

    def _seq(self, notes: list[tuple[float, float]], wave: str = "sine", gain: float = 0.34) -> array.array:
        out = array.array("h")
        for freq, dur in notes:
            out += self._synth_tone(freq, freq, dur, wave, gain)
        return out

    def _build_procedural_sounds(self):
        mk, tone = self._make_sound, self._synth_tone
        # Tactile mechanical key clicks with subtle pitch variation
        self.sounds["key_1"] = mk(tone(780, 320, 0.032, "triangle", 0.28), 0.38)
        self.sounds["key_2"] = mk(tone(840, 350, 0.030, "triangle", 0.28), 0.38)
        self.sounds["key_3"] = mk(tone(720, 300, 0.034, "triangle", 0.28), 0.38)
        self.sounds["backspace"] = mk(tone(460, 220, 0.045, "triangle", 0.25), 0.35)

        self.sounds["squish"] = mk(
            tone(340, 95, 0.085, "noise_pop", 0.55) + tone(587.33, 880.0, 0.11, "sine", 0.42), 0.65
        )
        self.sounds["armor"] = mk(tone(420, 180, 0.12, "triangle", 0.45), 0.55)
        self.sounds["invalid"] = mk(tone(185, 130, 0.09, "triangle", 0.30), 0.40)
        self.sounds["breach"] = mk(
            tone(240, 110, 0.16, "triangle", 0.55) + tone(190, 82, 0.20, "triangle", 0.55), 0.70
        )
        self.sounds["wave"] = mk(self._seq([(440.0, 0.09), (554.37, 0.09), (659.25, 0.16)]), 0.55)
        self.sounds["gameover"] = mk(
            self._seq([(392.0, 0.16), (349.23, 0.16), (261.63, 0.30)], "triangle", 0.38), 0.60
        )

        # Boss alarm: two-tone siren
        self.sounds["boss"] = mk(
            self._seq([(330, 0.14), (247, 0.14), (330, 0.14), (247, 0.22)], "square", 0.16), 0.50
        )
        # Exploding ant: noisy boom with falling pitch
        self.sounds["explode"] = mk(tone(160, 40, 0.42, "noise", 0.62), 0.75)
        # Skills
        self.sounds["splash"] = mk(tone(900, 260, 0.30, "noise_pop", 0.40), 0.55)
        self.sounds["espresso"] = mk(tone(220, 1320, 0.12, "triangle", 0.42) + tone(1320, 660, 0.08, "sine", 0.36), 0.60)
        self.sounds["shield"] = mk(self._seq([(523.25, 0.07), (659.25, 0.07), (783.99, 0.07), (1046.5, 0.16)]), 0.50)
        self.sounds["shield_block"] = mk(tone(1200, 600, 0.18, "sine", 0.45) + tone(600, 300, 0.12, "triangle", 0.35), 0.60)
        self.sounds["locked"] = mk(tone(140, 120, 0.10, "square", 0.14), 0.35)
        # Streak & coins
        self.sounds["streak"] = mk(self._seq([(659.25, 0.07), (783.99, 0.07), (987.77, 0.07), (1318.5, 0.18)]), 0.55)
        self.sounds["coin"] = mk(self._seq([(987.77, 0.05), (1318.5, 0.12)], "square", 0.12), 0.40)
        self.sounds["buy"] = mk(self._seq([(783.99, 0.06), (1046.5, 0.06), (1567.98, 0.14)], "triangle", 0.34), 0.55)
        self.sounds["tick"] = mk(tone(1500, 1400, 0.035, "sine", 0.30), 0.40)
        # Victory fanfare
        self.sounds["victory"] = mk(
            self._seq([(523.25, 0.14), (659.25, 0.14), (783.99, 0.14), (1046.5, 0.40),
                       (987.77, 0.14), (1046.5, 0.50)], "triangle", 0.38), 0.65
        )

        # Chill coffee-shop lo-fi Rhodes chord progression (Fmaj7 -> Em7 -> Dm7 -> Cmaj7)
        self.bgm_tracks["cafe"] = self._build_lofi_loop(
            [
                [174.61, 220.00, 261.63, 329.63],
                [164.81, 196.00, 246.94, 293.66],
                [146.83, 174.61, 220.00, 261.63],
                [130.81, 164.81, 196.00, 246.94],
            ],
            chord_dur=2.4,
            volume=0.36,
        )

    def _build_lofi_loop(self, chords: list[list[float]], chord_dur: float, volume: float,
                         melody: list[float] | None = None) -> pygame.mixer.Sound:
        samples_per_chord = int(self.SAMPLE_RATE * chord_dur)
        buf = array.array("h")
        two_pi = 2.0 * math.pi
        for c_idx, freqs in enumerate(chords):
            mel_f = melody[c_idx] if melody else 0.0
            for i in range(samples_per_chord):
                t = i / self.SAMPLE_RATE
                norm = i / samples_per_chord
                env = min(1.0, t / 0.08) * (0.82 + 0.18 * math.cos(math.pi * norm))
                lfo = 1.0 + 0.003 * math.sin(two_pi * 1.8 * t)
                mix = 0.0
                for idx, f in enumerate(freqs):
                    note_t = t - idx * 0.035
                    if note_t > 0.0:
                        w = f * lfo
                        mix += 0.65 * math.sin(two_pi * w * note_t) + 0.22 * math.sin(
                            two_pi * (w * 2.0) * note_t
                        ) * math.exp(-note_t * 1.6)
                bass_env = math.exp(-(t % (chord_dur / 2.0)) * 2.4)
                mix += 0.45 * math.sin(two_pi * freqs[0] * 0.5 * t) * bass_env
                if mel_f:
                    mt = t % (chord_dur / 2.0)
                    mix += 0.5 * math.sin(two_pi * mel_f * t) * math.exp(-mt * 2.8)
                buf.append(int(max(-32767, min(32767, (mix / 5.2) * env * 0.24 * 32767))))
        return self._make_sound(buf, volume=volume)

    def prepare_credits_bgm(self):
        """Pre-build the credits loop (~1s of synthesis) at a calm moment, e.g. in the shop."""
        self._ensure_credits_track()

    def _ensure_credits_track(self):
        if "credits" in self.bgm_tracks or not self.enabled:
            return
        # Mellow end-credits lo-fi (Ebmaj7 -> Cm7 -> Abmaj7 -> Bb6) with soft bell melody
        self.bgm_tracks["credits"] = self._build_lofi_loop(
            [
                [155.56, 196.00, 233.08, 293.66],
                [130.81, 155.56, 196.00, 233.08],
                [207.65, 261.63, 311.13, 392.00],
                [233.08, 293.66, 349.23, 392.00],
            ],
            chord_dur=2.6,
            volume=0.38,
            melody=[622.25, 587.33, 523.25, 698.46],
        )

    def _load_file_overrides(self):
        for name in self.SOUND_NAMES:
            for ext in (self.SOUND_EXT, ".ogg", ".wav"):
                path = os.path.join(self.sfx_dir, name + ext)
                if os.path.isfile(path):
                    try:
                        snd = pygame.mixer.Sound(path)
                        snd.set_volume(0.60)
                        self.sounds[name] = snd
                        break
                    except pygame.error:
                        pass
        for track, files in (("cafe", ("cafe_bgm.ogg", "cafe_bgm.wav")),
                             ("credits", ("credits_bgm.ogg", "credits_bgm.wav"))):
            for fname in files:
                path = os.path.join(self.sfx_dir, fname)
                if os.path.isfile(path):
                    try:
                        snd = pygame.mixer.Sound(path)
                        snd.set_volume(0.36)
                        self.bgm_tracks[track] = snd
                        break
                    except pygame.error:
                        pass

    # ------------------------------------------------------------------
    # BGM control
    # ------------------------------------------------------------------
    def play_bgm(self, track: str = "cafe"):
        if not self.enabled:
            return
        if track == "credits":
            self._ensure_credits_track()
        snd = self.bgm_tracks.get(track) or self.bgm_tracks.get("cafe")
        if snd is None:
            return
        if track == self.current_bgm and self.bgm_channel is not None and self.bgm_channel.get_busy():
            return
        try:
            self.bgm_channel = pygame.mixer.Channel(0)
            self.bgm_channel.play(snd, loops=-1, fade_ms=600)
            self.current_bgm = track
            if self.bgm_muted:
                self.bgm_channel.pause()
        except pygame.error:
            pass

    def set_bgm_muted(self, muted: bool):
        self.bgm_muted = muted
        if not self.enabled or self.bgm_channel is None:
            return
        try:
            if muted:
                self.bgm_channel.pause()
            elif not self.bgm_channel.get_busy():
                track = self.current_bgm or "cafe"
                self.current_bgm = ""
                self.play_bgm(track)
            else:
                self.bgm_channel.unpause()
        except pygame.error:
            pass

    def set_sfx_muted(self, muted: bool):
        self.sfx_muted = muted

    def toggle_mute(self) -> bool:
        """CTRL+M: mute both if anything is audible, otherwise unmute both."""
        target = not self.muted
        self.set_sfx_muted(target)
        self.set_bgm_muted(target)
        return self.muted

    # ------------------------------------------------------------------
    def play(self, name: str):
        if self.sfx_muted or not self.enabled:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except pygame.error:
                pass

    def play_keystroke(self):
        variants = [k for k in ("key_1", "key_2", "key_3") if k in self.sounds]
        if variants:
            self.play(random.choice(variants))
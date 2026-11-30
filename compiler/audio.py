"""
GPX 8-Bit Audio & Sound Synthesizer Engine.
Pure algorithmic waveform synthesis and PCM WAV generation for retro games,
creative coding, and pedagogical audio feedback.
"""

import math
import struct
import sys
import os
import random
from typing import Optional


# Waveform type constants
SOUND_WAVE_SQUARE = 0
SOUND_WAVE_SINE = 1
SOUND_WAVE_TRIANGLE = 2
SOUND_WAVE_SAWTOOTH = 3
SOUND_WAVE_NOISE = 4

DEFAULT_SAMPLE_RATE = 22050  # 22.05 kHz retro chiptune rate


NOTE_SEMITONES = {
    "C": 0, "B#": 0,
    "C#": 1, "DB": 1, "CS": 1,
    "D": 2,
    "D#": 3, "EB": 3, "DS": 3,
    "E": 4, "FB": 4,
    "F": 5, "E#": 5,
    "F#": 6, "GB": 6, "FS": 6,
    "G": 7,
    "G#": 8, "AB": 8, "GS": 8,
    "A": 9,
    "A#": 10, "BB": 10, "AS": 10,
    "B": 11, "CB": 11
}


def note_to_freq(note_str: str) -> int:
    """Convert musical notation (e.g. 'C4', 'A4', 'F#3', 'REST') to frequency in Hz."""
    if not note_str:
        return 0
    clean = note_str.strip().upper()
    if clean in ("REST", "PAUSE", "NONE", "0"):
        return 0

    octave = 4
    note_name = ""
    i = 0
    while i < len(clean) and not clean[i].isdigit() and clean[i] != '-':
        note_name += clean[i]
        i += 1
    if i < len(clean):
        try:
            octave = int(clean[i:])
        except ValueError:
            octave = 4

    if note_name not in NOTE_SEMITONES:
        return 0

    semitone = NOTE_SEMITONES[note_name]
    midi = (octave + 1) * 12 + semitone
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    return int(round(freq))


def generate_pcm(
    wave_type: int,
    start_freq: float,
    end_freq: float,
    duration_ms: int,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    volume: float = 0.5
) -> bytes:
    """Generate 16-bit mono signed PCM bytes with frequency sweep and waveform shape."""
    if duration_ms <= 0:
        return b""

    num_samples = int((sample_rate * duration_ms) / 1000)
    if num_samples <= 0:
        return b""

    samples = bytearray(num_samples * 2)
    max_amp = 32767.0 * max(0.0, min(1.0, volume))
    phase = 0.0

    # Noise state
    noise_seed = 0x55AA

    for i in range(num_samples):
        progress = i / max(1, num_samples - 1)
        freq = start_freq + (end_freq - start_freq) * progress

        if freq <= 0.0:
            sample_val = 0.0
        else:
            phase_inc = freq / sample_rate
            phase = (phase + phase_inc) % 1.0

            if wave_type == SOUND_WAVE_SQUARE:
                sample_val = max_amp if phase < 0.5 else -max_amp
            elif wave_type == SOUND_WAVE_SINE:
                sample_val = max_amp * math.sin(2.0 * math.pi * phase)
            elif wave_type == SOUND_WAVE_TRIANGLE:
                sample_val = max_amp * (2.0 * abs(2.0 * phase - 1.0) - 1.0)
            elif wave_type == SOUND_WAVE_SAWTOOTH:
                sample_val = max_amp * (2.0 * phase - 1.0)
            elif wave_type == SOUND_WAVE_NOISE:
                # 16-bit Galois LFSR for authentic retro noise
                lsb = noise_seed & 1
                noise_seed >>= 1
                if lsb:
                    noise_seed ^= 0xB400
                decay = 1.0 - progress
                sample_val = (float((noise_seed % 65536) - 32768) / 32768.0) * max_amp * decay
            else:
                sample_val = max_amp if phase < 0.5 else -max_amp

        # Apply short linear envelope to eliminate audio clicks at edges
        ramp_samples = min(int(sample_rate * 0.005), num_samples // 4)
        if ramp_samples > 0:
            if i < ramp_samples:
                sample_val *= (i / ramp_samples)
            elif i > num_samples - ramp_samples:
                sample_val *= ((num_samples - i) / ramp_samples)

        s_int = max(-32768, min(32767, int(sample_val)))
        struct.pack_into("<h", samples, i * 2, s_int)

    return bytes(samples)


def create_wav_header(pcm_len: int, sample_rate: int = DEFAULT_SAMPLE_RATE) -> bytes:
    """Create a standard 44-byte RIFF WAVE header for 16-bit mono PCM audio."""
    byte_rate = sample_rate * 2  # 1 channel * 2 bytes per sample
    block_align = 2
    bits_per_sample = 16
    riff_chunk_size = 36 + pcm_len

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        riff_chunk_size,
        b"WAVE",
        b"fmt ",
        16,             # Subchunk1Size for PCM
        1,              # AudioFormat 1 = PCM
        1,              # NumChannels = 1 (Mono)
        sample_rate,
        byte_rate,
        block_align,
        bits_per_sample,
        b"data",
        pcm_len
    )
    return header


def create_wav_file(pcm_data: bytes, sample_rate: int = DEFAULT_SAMPLE_RATE) -> bytes:
    """Create complete in-memory .wav file bytes from PCM audio data."""
    header = create_wav_header(len(pcm_data), sample_rate)
    return header + pcm_data


def export_wav(filepath: str, pcm_data: bytes, sample_rate: int = DEFAULT_SAMPLE_RATE) -> bool:
    """Save PCM data as a valid .wav file to disk."""
    try:
        wav_bytes = create_wav_file(pcm_data, sample_rate)
        with open(filepath, "wb") as f:
            f.write(wav_bytes)
        return True
    except Exception:
        return False


def play_audio(wav_bytes: bytes, async_play: bool = True) -> bool:
    """Play audio bytes across Windows, Linux, and macOS platforms."""
    if not wav_bytes:
        return False

    # Windows playback
    if sys.platform == "win32":
        try:
            import winsound
            flags = winsound.SND_MEMORY
            winsound.PlaySound(wav_bytes, flags)
            return True
        except Exception:
            return False

    # Linux / macOS playback via tempfile and aplay/paplay/afplay
    import tempfile
    import subprocess
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(wav_bytes)
            tmp = f.name

        players = ["aplay", "paplay", "afplay", "play"]
        for p in players:
            import shutil
            if shutil.which(p):
                cmd = [p, tmp]
                if p == "aplay":
                    cmd = [p, "-q", tmp]
                if async_play:
                    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
        return False
    except Exception:
        return False
    finally:
        # Note: if async, file may be cleaned up by OS temp directory
        pass


def play_beep(freq_hz: int, duration_ms: int) -> bool:
    """Fast tone playback."""
    if freq_hz <= 0 or duration_ms <= 0:
        return True
    if sys.platform == "win32":
        try:
            import winsound
            winsound.Beep(max(37, min(32767, int(freq_hz))), int(duration_ms))
            return True
        except Exception:
            pass

    pcm = generate_pcm(SOUND_WAVE_SQUARE, freq_hz, freq_hz, duration_ms, volume=0.4)
    return play_audio(create_wav_file(pcm), async_play=False)


# ---------------------------------------------------------------------------
# 8-Bit Retro Chiptune & Arcade SFX Presets
# ---------------------------------------------------------------------------

def sfx_laser() -> bytes:
    """Classic 8-bit arcade laser zap (frequency sweep down 950Hz -> 120Hz)."""
    return generate_pcm(SOUND_WAVE_SQUARE, 950.0, 120.0, 120, volume=0.5)


def sfx_jump() -> bytes:
    """Classic retro platformer jump sound (sweep up 140Hz -> 620Hz)."""
    return generate_pcm(SOUND_WAVE_SQUARE, 140.0, 620.0, 150, volume=0.5)


def sfx_coin() -> bytes:
    """Classic 2-tone shining coin sound (B5 988Hz followed by E6 1319Hz)."""
    pcm1 = generate_pcm(SOUND_WAVE_SQUARE, 988.0, 988.0, 70, volume=0.45)
    pcm2 = generate_pcm(SOUND_WAVE_SQUARE, 1319.0, 1319.0, 220, volume=0.5)
    return pcm1 + pcm2


def sfx_explosion() -> bytes:
    """Explosion rumble with decaying noise."""
    pcm1 = generate_pcm(SOUND_WAVE_NOISE, 180.0, 40.0, 280, volume=0.6)
    return pcm1


def sfx_powerup() -> bytes:
    """Rising triumphant 4-note powerup chime (G4 -> C5 -> E5 -> G5)."""
    notes = [392.0, 523.0, 659.0, 784.0]
    res = bytearray()
    for n in notes:
        res.extend(generate_pcm(SOUND_WAVE_SINE, n, n, 65, volume=0.5))
    return bytes(res)


def sfx_gameover() -> bytes:
    """Descending minor triad game over sound (E4 -> C4 -> A3)."""
    notes = [(329.6, 140), (261.6, 140), (220.0, 320)]
    res = bytearray()
    for freq, dur in notes:
        res.extend(generate_pcm(SOUND_WAVE_TRIANGLE, freq, freq, dur, volume=0.55))
    return bytes(res)


def get_preset_sfx(sfx_id: int) -> bytes:
    """Map integer ID (0: laser, 1: jump, 2: coin, 3: explosion, 4: powerup, 5: gameover) to PCM."""
    table = {
        0: sfx_laser,
        1: sfx_jump,
        2: sfx_coin,
        3: sfx_explosion,
        4: sfx_powerup,
        5: sfx_gameover
    }
    fn = table.get(sfx_id, sfx_coin)
    return fn()

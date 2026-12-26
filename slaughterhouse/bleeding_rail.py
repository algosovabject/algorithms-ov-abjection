# Open the flesh so that blood spills forth, now free of the confines of veins.

from pathlib import Path
import subprocess
import tempfile

import numpy as np
import pygame
from scipy.io import wavfile


# --------------------------------
# CONFIGURATION
# --------------------------------

INPUT_AUDIO = "maiden_sacrifice.wav"
IMAGE_FILE = None

# AUDIO SETTINGS

MIN_INTERVAL = 0.65
MAX_INTERVAL = 2.5

MIN_GAP_DURATION = 0.08
MAX_GAP_DURATION = 0.35

THUMP_PROBABILITY = 0.7

MIN_THUMP_FREQUENCY = 35
MAX_THUMP_FREQUENCY = 65

MIN_THUMP_VOLUME = 0.2
MAX_THUMP_VOLUME = 0.4

# VISUAL SETTINGS

WIDTH = 1280
HEIGHT = 720
FPS = 30

MIN_SPAWN_INTERVAL = 0.08
MAX_SPAWN_INTERVAL = 0.30

MIN_GROWTH_SPEED = 80
MAX_GROWTH_SPEED = 280

MIN_LINE_WIDTH = 1
MAX_LINE_WIDTH = 4


# --------------------------------
# DIRECTORIES
# --------------------------------

ROOT = Path(__file__).resolve().parent

INPUT_DIR = ROOT / "inputs"
IMAGE_DIR = ROOT / "images"
OUTPUT_DIR = ROOT / "outputs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

INPUT_PATH = INPUT_DIR / INPUT_AUDIO

OUTPUT_AUDIO = OUTPUT_DIR / f"{Path(INPUT_AUDIO).stem}_bleeding_rail.wav"
OUTPUT_VIDEO = OUTPUT_DIR / f"{Path(INPUT_AUDIO).stem}_bleeding_rail.mp4"


# --------------------------------
# AUDIO LOADING
# --------------------------------

def load_audio(input_path):
    """Decode an audio file through FFmpeg and load its samples."""

    with tempfile.TemporaryDirectory() as temp_dir:

        decoded_path = Path(temp_dir) / "decoded.wav"

        command = [
            "ffmpeg",
            "-y",
            "-i", str(input_path),
            "-vn",
            "-c:a", "pcm_f32le",
            str(decoded_path)
        ]

        subprocess.run(command, check=True)

        sample_rate, audio = wavfile.read(decoded_path)

    return sample_rate, audio


def convert_to_float(audio):
    """Convert audio samples to floating-point values."""

    if audio.dtype.kind == "i":

        info = np.iinfo(audio.dtype)
        scale = max(abs(info.min), info.max)

        audio = audio.astype(np.float32) / scale

    elif audio.dtype.kind == "u":

        info = np.iinfo(audio.dtype)
        midpoint = (info.max + 1) / 2

        audio = (
            audio.astype(np.float32) - midpoint
        ) / midpoint

    elif audio.dtype.kind == "f":

        audio = audio.astype(np.float32)

    else:

        raise TypeError(
            f"Unsupported audio format: {audio.dtype}"
        )

    return np.clip(audio, -1.0, 1.0)


# --------------------------------
# BLEEDING RAIL: AUDIO INTERRUPTIONS
# --------------------------------

def bleeding_audio(input_path, output_path):

    sample_rate, audio = load_audio(input_path)
    audio = convert_to_float(audio)

    total_samples = len(audio)
    duration = total_samples / sample_rate

    rng = np.random.default_rng()

    # Begin with an uninterrupted signal.

    gate = np.ones(total_samples, dtype=np.float32)

    # Store the starting sample and ending sample
    # of each interruption.

    interruptions = []

    current_time = 0.0

    while current_time < duration:

        current_time += rng.uniform(
            MIN_INTERVAL,
            MAX_INTERVAL
        )

        if current_time >= duration:
            break

        gap_duration = rng.uniform(
            MIN_GAP_DURATION,
            MAX_GAP_DURATION
        )

        start = int(current_time * sample_rate)

        end = min(
            total_samples,
            int((current_time + gap_duration) * sample_rate)
        )

        gate[start:end] = 0.0

        interruptions.append((start, end))

    # Apply interruptions to the original recording.

    if audio.ndim == 1:

        processed = audio * gate

    else:

        processed = audio * gate[:, np.newaxis]

    # Introduce occasional low-frequency thumps
    # inside the interruptions.

    for start, end in interruptions:

        if rng.random() > THUMP_PROBABILITY:
            continue

        gap_samples = end - start

        if gap_samples < 2:
            continue

        thump_duration = min(
            rng.uniform(0.08, 0.22),
            gap_samples / sample_rate
        )

        thump_samples = min(
            gap_samples,
            int(thump_duration * sample_rate)
        )

        if thump_samples < 2:
            continue

        frequency = rng.uniform(
            MIN_THUMP_FREQUENCY,
            MAX_THUMP_FREQUENCY
        )

        volume = rng.uniform(
            MIN_THUMP_VOLUME,
            MAX_THUMP_VOLUME
        )

        t = np.arange(thump_samples) / sample_rate

        # A low-frequency impact with rapid decay.

        envelope = np.exp(-18 * t)

        thump = (
            np.cos(2 * np.pi * frequency * t)
            * envelope
            * volume
        )

        if processed.ndim == 1:

            processed[start:start + thump_samples] += thump

        else:

            processed[
                start:start + thump_samples, :
            ] += thump[:, np.newaxis]

    processed = np.clip(processed, -1.0, 1.0)

    output_samples = (
        processed * 32767
    ).astype(np.int16)

    wavfile.write(
        output_path,
        sample_rate,
        output_samples
    )

    print(f"Sample rate: {sample_rate} Hz")
    print(f"Duration: {duration:.2f} seconds")
    print(f"Interruptions: {len(interruptions)}")
    print(f"Output audio: {output_path}")

    return duration


# --------------------------------
# BLEEDING RAIL: VISUAL GENERATION
# --------------------------------

def generate_video(duration):

    pygame.init()

    screen = pygame.Surface((WIDTH, HEIGHT))

    # Optional background image.

    background = None

    if IMAGE_FILE is not None:

        image_path = IMAGE_DIR / IMAGE_FILE

        if not image_path.is_file():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        background = pygame.image.load(str(image_path))

        background = pygame.transform.smoothscale(
            background,
            (WIDTH, HEIGHT)
        )

    # Independent random generator for the visual process.

    rng = np.random.default_rng()

    # Each streak is represented by its own properties.

    streaks = []

    next_spawn = 0.0

    total_frames = round(duration * FPS)

    with tempfile.TemporaryDirectory() as temp_dir:

        frame_dir = Path(temp_dir)

        for frame_number in range(total_frames):

            current_time = frame_number / FPS

            # Background.

            if background is not None:

                screen.blit(background, (0, 0))

                overlay = pygame.Surface(
                    (WIDTH, HEIGHT)
                )

                overlay.fill((0, 0, 0))
                overlay.set_alpha(160)

                screen.blit(overlay, (0, 0))

            else:

                screen.fill((0, 0, 0))

            # Spawn new streaks at irregular intervals.

            while current_time >= next_spawn:

                x = int(rng.integers(0, WIDTH))

                start_y = int(
                    rng.uniform(0, HEIGHT * 0.65)
                )

                growth_speed = rng.uniform(
                    MIN_GROWTH_SPEED,
                    MAX_GROWTH_SPEED
                )

                max_length = rng.uniform(
                    50,
                    HEIGHT - start_y
                )

                line_width = int(
                    rng.integers(
                        MIN_LINE_WIDTH,
                        MAX_LINE_WIDTH + 1
                    )
                )

                streaks.append({
                    "x": x,
                    "y": start_y,
                    "spawn_time": next_spawn,
                    "speed": growth_speed,
                    "max_length": max_length,
                    "width": line_width
                })

                next_spawn += rng.uniform(
                    MIN_SPAWN_INTERVAL,
                    MAX_SPAWN_INTERVAL
                )

            # Extend and draw every existing streak.

            for streak in streaks:

                elapsed = (
                    current_time - streak["spawn_time"]
                )

                length = min(
                    elapsed * streak["speed"],
                    streak["max_length"]
                )

                end_y = min(
                    HEIGHT,
                    int(streak["y"] + length)
                )

                # Draw the growing vertical streak.

                pygame.draw.line(
                    screen,
                    (255, 255, 255),
                    (streak["x"], streak["y"]),
                    (streak["x"], end_y),
                    streak["width"]
                )

            frame_path = (
                frame_dir /
                f"frame_{frame_number:06d}.png"
            )

            pygame.image.save(
                screen,
                str(frame_path)
            )

        # Combine the frames and processed audio.

        command = [
            "ffmpeg",
            "-y",
            "-framerate", str(FPS),
            "-i", str(frame_dir / "frame_%06d.png"),
            "-i", str(OUTPUT_AUDIO),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            str(OUTPUT_VIDEO)
        ]

        subprocess.run(command, check=True)

    pygame.quit()

    print(f"Output video: {OUTPUT_VIDEO}")


# --------------------------------
# EXECUTION
# --------------------------------

def main():

    if not INPUT_PATH.is_file():
        raise FileNotFoundError(
            f"Input audio not found: {INPUT_PATH}"
        )

    print("\n======== BLEEDING RAIL ========\n")

    duration = bleeding_audio(
        INPUT_PATH,
        OUTPUT_AUDIO
    )

    generate_video(duration)

    print("\n======== BLEEDOUT COMPLETE ========\n")


if __name__ == "__main__":
    main()
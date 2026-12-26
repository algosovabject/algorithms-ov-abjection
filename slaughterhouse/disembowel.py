# Disembowel the carcass, blood flows ecstatic from the gaping wound.

from pathlib import Path
import subprocess
import tempfile

import numpy as np
import pygame
from scipy.io import wavfile


# --------------------------------
# CONFIGURATION
# --------------------------------

IMAGE_FILE = None

EXPANSION = 0.5

WIDTH = 1280
HEIGHT = 720
FPS = 30

WINDOW_SECONDS = 0.08


# --------------------------------
# DIRECTORIES
# --------------------------------

ROOT = Path(__file__).resolve().parent

INPUT_DIR = ROOT / "inputs"
IMAGE_DIR = ROOT / "images"
OUTPUT_DIR = ROOT / "outputs"

INPUT_AUDIO = INPUT_DIR / "maiden_sacrifice.wav"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_AUDIO = OUTPUT_DIR / f"{INPUT_AUDIO.stem}_disembowel.wav"
OUTPUT_VIDEO = OUTPUT_DIR / f"{INPUT_AUDIO.stem}_disembowel.mp4"


# --------------------------------
# AUDIO LOADING
# --------------------------------

def load_audio(input_path):
    """Decode an audio file through FFmpeg and load its samples."""

    input_path = Path(input_path)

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
# DISEMBOWEL: AMPLITUDE EXPANSION
# --------------------------------

def disembowel_audio(input_path, output_path):
    """Expand audio amplitude through nonlinear waveshaping."""

    sample_rate, audio = load_audio(input_path)

    audio = convert_to_float(audio)

    print(f"Sample rate: {sample_rate} Hz")
    print(f"Input samples: {len(audio)}")
    print(f"Input data type: {audio.dtype}")

    original_rms = np.sqrt(np.mean(audio ** 2))

    # Nonlinear waveshaping.
    # Samples are pushed away from zero while retaining
    # their positive or negative polarity.

    processed = (
        np.sign(audio) *
        np.abs(audio) ** EXPANSION
    )

    processed = np.clip(processed, -1.0, 1.0)

    processed_rms = np.sqrt(np.mean(processed ** 2))

    # Convert to 16-bit PCM.

    output_samples = (
        processed * 32767
    ).astype(np.int16)

    wavfile.write(
        output_path,
        sample_rate,
        output_samples
    )

    duration = len(processed) / sample_rate

    print(f"Original RMS: {original_rms:.4f}")
    print(f"Processed RMS: {processed_rms:.4f}")
    print(f"Duration: {duration:.2f} seconds")
    print(f"Output audio: {output_path}")

    return audio, processed, sample_rate, duration


# --------------------------------
# VISUAL PROCESSING
# --------------------------------

def get_visual_signal(audio):
    """Use the first channel if the recording is stereo."""

    if audio.ndim == 2:
        return audio[:, 0]

    return audio


def draw_waveform(
    screen,
    signal,
    start,
    sample_rate,
    center_y,
    amplitude_height,
    thickness
):
    """Draw a short section of the waveform."""

    window_samples = max(
        2,
        int(sample_rate * WINDOW_SECONDS)
    )

    end = min(
        start + window_samples,
        len(signal)
    )

    segment = signal[start:end]

    if len(segment) < 2:
        return

    sample_indices = np.linspace(
        0,
        len(segment) - 1,
        num=min(WIDTH, len(segment)),
        dtype=int
    )

    values = segment[sample_indices]

    x_positions = np.linspace(
        0,
        WIDTH - 1,
        len(values),
        dtype=int
    )

    y_positions = (
        center_y - values * amplitude_height
    ).astype(int)

    points = list(zip(x_positions, y_positions))

    pygame.draw.lines(
        screen,
        (255, 255, 255),
        False,
        points,
        thickness
    )


def generate_video(original, processed, sample_rate, duration):
    """Generate a video showing the original and expanded waveforms."""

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

    original = get_visual_signal(original)
    processed = get_visual_signal(processed)

    total_frames = round(duration * FPS)

    center_y = HEIGHT // 2
    amplitude_height = HEIGHT * 0.42

    with tempfile.TemporaryDirectory() as temp_dir:

        frame_dir = Path(temp_dir)

        for frame_number in range(total_frames):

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

            # Current position in the recording.

            current_time = frame_number / FPS

            start = int(current_time * sample_rate)

            # Centerline.

            pygame.draw.line(
                screen,
                (255, 255, 255),
                (0, center_y),
                (WIDTH, center_y),
                1
            )

            # Original signal: thin waveform.

            draw_waveform(
                screen,
                original,
                start,
                sample_rate,
                center_y,
                amplitude_height,
                1
            )

            # Disemboweled signal: expanded waveform.

            draw_waveform(
                screen,
                processed,
                start,
                sample_rate,
                center_y,
                amplitude_height,
                3
            )

            frame_path = (
                frame_dir /
                f"frame_{frame_number:06d}.png"
            )

            pygame.image.save(
                screen,
                str(frame_path)
            )

        # Assemble video and audio.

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

    if not INPUT_AUDIO.is_file():
        raise FileNotFoundError(
            f"Input audio not found: {INPUT_AUDIO}"
        )

    print("\n======== DISEMBOWELING ========\n")

    original, processed, sample_rate, duration = (
        disembowel_audio(INPUT_AUDIO, OUTPUT_AUDIO)
    )

    generate_video(
        original,
        processed,
        sample_rate,
        duration
    )

    print("\n======== DISEMBOWELMENT COMPLETE ========\n")


if __name__ == "__main__":
    main()

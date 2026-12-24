#four horizontal bars flash in unison

from curses import flash

import numpy as np
import pygame
import subprocess
import tempfile
from pathlib import Path
from scipy.io import wavfile

# CONFIGURATION
BPM = 120
BEATS_PER_BAR = 4
SAMPLE_RATE = 44100
FPS = 30
WIDTH = 1280
HEIGHT = 720

FLASH_DURATION = 0.1  # seconds

# HORIZONTAL BAR GEOMETRY
BAR_WIDTH = 900
BAR_HEIGHT = 24
BAR_COUNT = 4

# TIMING
BEAT_DURATION = 60 / BPM
BAR_DURATION = BEAT_DURATION * BEATS_PER_BAR
TOTAL_FRAMES = round(BAR_DURATION * FPS)

# AUDIO GENERATION
def generate_audio():
    total_samples = round(BAR_DURATION * SAMPLE_RATE)
    audio = np.zeros(total_samples)

    hit_duration = 0.25
    hit_samples = round(hit_duration * SAMPLE_RATE)

    t = np.arange(hit_samples) / SAMPLE_RATE

    # A descending low-frequency tone
    frequency = 75 - 35 * (t / hit_duration)
    phase = 2 * np.pi * np.cumsum(frequency) / SAMPLE_RATE
    envelope = np.exp(-12 * t)
    hit = np.sin(phase) * envelope

    transient = np.random.normal(0, 0.08, hit_samples)
    transient *= np.exp(-80 * t)

    # Place the hit sound at the start of each bar
    for bar in range(BEATS_PER_BAR):
        hit_start = round(bar * BEAT_DURATION * SAMPLE_RATE)
        hit_end = hit_start + hit_samples
        audio[hit_start:hit_end] += hit

    audio = np.clip(audio, -1, 1)
    audio = (audio * 32767).astype(np.int16)

    return audio


# VISUAL GENERATION
def generate_frames(frame_directory):
    pygame.init()

    screen = pygame.Surface((WIDTH, HEIGHT))

    # Calculate the position of each horizontal bar
    bar_x = (WIDTH - BAR_WIDTH) // 2
    total_bar_height = BAR_COUNT * BAR_HEIGHT
    spacing = (HEIGHT - total_bar_height) // (BAR_COUNT + 1)

    bar_positions = []

    for i in range(BAR_COUNT):
        y = spacing + i * (BAR_HEIGHT + spacing)
        bar_positions.append(y)

    for frame_number in range(TOTAL_FRAMES):
        frame_time = frame_number / FPS

        # Entire frame begins black
        screen.fill((0, 0, 0))

        # Determine whether the current frame falls within a beat flash
        for beat in range(BEATS_PER_BAR):
            beat_start_time = beat * BEAT_DURATION
            
            if beat_start_time <= frame_time < beat_start_time + FLASH_DURATION:

                # All four bars activate simultaneously
                for y in bar_positions:
                    pygame.draw.rect(screen, (255, 255, 255), (bar_x, y, BAR_WIDTH, BAR_HEIGHT))

        filename = frame_directory / f"frame_{frame_number:04d}.png"
        pygame.image.save(screen, str(filename))

    pygame.quit()


# VIDEO ASSEMBLY
def assemble_video(frame_directory, audio_path, video_path):
    command = [
        "ffmpeg",
        "-y",
        "-framerate", str(FPS),
        "-i", str(frame_directory / "frame_%04d.png"),
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-shortest",
        str(video_path)
    ]

    subprocess.run(command, check=True)


# MAIN
def main():
    output_directory = Path(__file__).resolve().parent / "outputs"
    output_directory.mkdir(exist_ok=True)

    audio_path = output_directory / "vaults_unison.wav"
    video_path = output_directory / "vaults_unison.mp4"

    audio = generate_audio()
    wavfile.write(audio_path, SAMPLE_RATE, audio)

    with tempfile.TemporaryDirectory() as temp_dir:
        frame_directory = Path(temp_dir)
        generate_frames(frame_directory)
        assemble_video(frame_directory, audio_path, video_path)

    print("Cathedral program complete.")
    print(f"Audio: {audio_path}")
    print(f"Video: {video_path}")

if __name__ == "__main__":
    main()

# Black screen, vacuum of silence.

import numpy as np
import pygame
import subprocess
import tempfile
from pathlib import Path
from scipy.io import wavfile

# CONFIGURATION
DURATION = 10
SAMPLE_RATE = 44100
FPS = 30
WIDTH = 1280
HEIGHT = 720

# TIMING
TOTAL_SAMPLES = round(DURATION * SAMPLE_RATE)
TOTAL_FRAMES = round(DURATION * FPS)

# AUDIO GENERATION
def generate_audio():
    # An array of zeros: digital silence
    audio = np.zeros(TOTAL_SAMPLES, dtype=np.int16)
    return audio


# VISUAL GENERATION
def generate_frames(frame_directory):
    pygame.init()

    # Entire screen remains black.
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    screen.fill((0, 0, 0))

    for frame_number in range(TOTAL_FRAMES):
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

    audio_path = output_directory / "null.wav"
    video_path = output_directory / "null.mp4"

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
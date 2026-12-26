# Cools down the meat to prevent spoilage and maintain quality.

from pathlib import Path
from fractions import Fraction
import subprocess

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly


# --------------------------------
# CONFIGURATION
# --------------------------------

INPUT_AUDIO = "maiden_sacrifice.wav"
IMAGE_FILE = None

SLOWDOWN = 0.5

WIDTH = 1280
HEIGHT = 720
FPS = 30

# --------------------------------
# DIRECTORIES
# --------------------------------

ROOT = Path(__file__).resolve().parent

INPUT_DIR = ROOT / "inputs"
IMAGE_DIR = ROOT / "images"
OUTPUT_DIR = ROOT / "outputs"

INPUT_AUDIO = INPUT_DIR / "maiden_sacrifice.wav"
OUTPUT_AUDIO = OUTPUT_DIR / "maiden_sacrifice.wav"


# --------------------------------
# AUDIO PROCESSING
# --------------------------------

def load_audio(input_path):
    """Decode an audio file through FFMPEG and load its samples."""

    with tempfile.TemporaryDirectory() as temp_dir:

        decoded_path = Path(temp_dir) / "decoded.wav"

        command = [
            "ffmpeg",
            "-y",
            "-i",
            "-vn",
            "-acodec", "pcm_s16le",
            str(decoded_path)
        ]

        subprocess.run(command, check=True)

        sample_rate, audio = wavfile.read(decoded_path)

    return sample_rate, audio

def convert_to_float(audio):
    """Convert audio into floating-point samples."""

    if audio.dtype == "i":
        info = np.iinfo(audio.dtype)
        scale = max(abs(info.min), info.max)
        audio = audio.astype(np.float32) / scale

    elif audio.dtype.kind == "u":
        info = np.iinfo(audio.dtype)
        midpoint = (info.max + 1) / 2
        audio = (audio.astype(np.float32) - midpoint) / midpoint

    elif audio.dtype.kind == "f":
        audio = audio.astype(np.float32)

    else:
        raise ValueError(f"Unsupported audio data type: {audio.dtype}")

    return np.clip(audio, -1.0, 1.0)

def cool_audio(input_path, output_path):
    """Slow down the audio and save it to a new file."""

    if not 0 < SLOWDOWN <= 1:
        raise ValueError("SLOWDOWN must be between 0 and 1.")

    # Read the input audio file
    sample_rate, audio = wavfile.read(input_path)

    print(f"Input sample rate: {sample_rate} Hz")
    print(f"Input samples: {len(audio)}")

    # Convert audio to floating-point samples
    audio = convert_to_float(audio)

    # Calculate the new sample rate for slowing down
    ratio = Fraction(SLOWDOWN).limit_denominator(1000)

    slowed_audio = resample_poly(
        audio,
        up=ratio.denominator,
        down=ratio.numerator,
        axis=0
    )

    slowed_audio = np.clip(slowed_audio, -1.0, 1.0)
    slowed_audio = (slowed_audio * 32767).astype(np.int16)

    wavfile.write(output_path, sample_rate, slowed_audio)

    original_duration = len(audio) / sample_rate
    new_duration = len(slowed_audio) / sample_rate

    print(f"Original duration: {original_duration:.2f} seconds")
    print(f"Cooled duration: {new_duration:.2f} seconds")
    print(f"Output audio: {output_path}")

    return new_duration
    
    
# --------------------------------
# VIDEO GENERATION
# --------------------------------

def generate_video(duration):
    """Create a video with an optional image background."""

    if IMAGE_FILE is not None:
        image_path = IMAGE_DIR / IMAGE_FILE
        
        if not image_path.is_file():
            raise FileNotFoundError(f"Image file not found: {image_path}")

        video_input = [
            "-loop", "1",
            "-framerate", str(FPS),
            "-i", str(image_path)
        ]

        video_filter = (
            f"scale={WIDTH}:{HEIGHT}:"
            "force_original_aspect_ratio=decrease,"
            f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2"
            "format=yuv420p"
        )

    else:
        video_input = [
            "-f", "lavfi",
            "-i", f"color=c=black:s={WIDTH}x{HEIGHT}:r={FPS}"
        ]

        video_filter = f"format=yuv420p"

    command = [
        "ffmpeg",
        "-y",
        *video_input,
        "-i", str(OUTPUT_AUDIO),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-vf", video_filter,
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "192k",
        "-t", str(duration),
        "-shortest",
        "-movflags", "+faststart",
        str(OUTPUT_VIDEO)
    ]

    subprocess.run(command, check=True)

    print(f"Output video: {OUTPUT_VIDEO}")


# --------------------------------
# EXECUTION
# --------------------------------

def main():
    if not INPUT_AUDIO.is_file():
        raise FileNotFoundError(f"Input audio file not found: {INPUT_AUDIO}")

    print("\n========= COOLING ==========\n")

    duration = cool_audio(INPUT_AUDIO, OUTPUT_AUDIO)

    generate_video(duration)

    print("\n========= COOLING COMPLETE ==========\n")


if __name__ == "__main__":
    main()
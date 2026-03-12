import subprocess
from pathlib import Path
import sys


def extract_frames(
    video_dir_path, output_dir_name="extracted_frames", timestamp="00:00:15"
):
    # 1. Define paths
    video_dir = Path(video_dir_path)
    output_dir = video_dir / output_dir_name

    # Check if the video directory exists
    if not video_dir.exists() or not video_dir.is_dir():
        print(f"Error: The directory '{video_dir}' does not exist.")
        sys.exit(1)

    # 2. Create the output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)

    # 3. Find all .mp4 files in the directory
    mp4_files = list(video_dir.glob("*.mp4"))

    if not mp4_files:
        print(f"No .mp4 files found in {video_dir}")
        return

    print(f"Found {len(mp4_files)} video(s). Starting extraction...")

    # 4. Loop through each file and run the ffmpeg command
    for video_file in mp4_files:
        # Create a matching output filename (e.g., video1.mp4 -> video1_15s.jpg)
        output_file = output_dir / f"{video_file.stem}_15s.jpg"

        # Construct the ffmpeg command
        # -ss before -i is used for fast seeking
        # -frames:v 1 ensures only one frame is extracted
        # -q:v 2 gives high-quality JPEG output
        command = [
            "ffmpeg",
            "-ss",
            timestamp,
            "-i",
            str(video_file),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            "-y",  # Overwrite output file if it already exists
            str(output_file),
        ]

        print(f"Processing: {video_file.name} -> {output_file.name}")

        # Execute the command
        try:
            # We use stdout=subprocess.DEVNULL and stderr=subprocess.DEVNULL
            # to hide the verbose ffmpeg output logs. Remove them if you want to see ffmpeg errors.
            subprocess.run(
                command,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except subprocess.CalledProcessError as e:
            print(
                f"Failed to extract frame from {video_file.name}. Is ffmpeg installed?"
            )
        except FileNotFoundError:
            print(
                "Error: 'ffmpeg' command not found. Please ensure ffmpeg is installed and added to your system PATH."
            )
            break

    print("\nExtraction complete!")


# --- Usage Example ---
if __name__ == "__main__":
    # Replace this with the path to your folder containing the .mp4 files
    DIRECTORY_PATH = "./cropped"

    extract_frames(DIRECTORY_PATH, output_dir_name="./cropped_frames")

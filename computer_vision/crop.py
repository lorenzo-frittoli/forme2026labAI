import cv2
import os
import argparse


def crop_media(input_path, margin):
    # Check if the file exists
    if not os.path.exists(input_path):
        print(f"Error: File {input_path} not found.")
        return

    # Determine file type
    ext = os.path.splitext(input_path)[1].lower()
    video_extensions = [".mp4", ".avi", ".mov", ".mkv", ".wmv"]

    if ext in video_extensions:
        process_video(input_path, margin)
    else:
        process_image(input_path, margin)


def process_image(path, margin):
    img = cv2.imread(path)
    if img is None:
        print(f"Error: Could not read image {path}.")
        return

    h, w = img.shape[:2]

    # Ensure margin isn't larger than the image itself
    if margin * 2 >= h or margin * 2 >= w:
        print("Error: Margin is too large for the image dimensions.")
        return

    # Slice: [y_start:y_end, x_start:x_end]
    cropped = img[margin : h - margin, margin : w - margin]

    output_path = f"cropped_{os.path.basename(path)}"
    cv2.imwrite(output_path, cropped)
    print(f"Success! Image saved to: {output_path}")


def process_video(path, margin):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        print(f"Error: Could not open video file {path}.")
        return

    # FIXED: Corrected the typo in 'CAP_PROP_FRAME_WIDTH'
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    # Calculate new dimensions
    new_w = width - (2 * margin)
    new_h = height - (2 * margin)

    if new_w <= 0 or new_h <= 0:
        print("Error: Margin is too large for the video dimensions.")
        cap.release()
        return

    # Setup Video Writer (mp4v is a standard, widely supported codec)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    output_path = f"cropped_{os.path.basename(path)}"
    out = cv2.VideoWriter(output_path, fourcc, fps, (new_w, new_h))

    print(f"Processing video... New resolution: {new_w}x{new_h}")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # Crop the frame using the same slicing logic as images
        cropped_frame = frame[margin : height - margin, margin : width - margin]
        out.write(cropped_frame)

    cap.release()
    out.release()
    print(f"Success! Video saved to: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Crop images or videos by a specific margin."
    )
    parser.add_argument("input", help="Path to the image or video file")
    parser.add_argument(
        "--margin",
        type=int,
        default=50,
        help="Margin to crop from all sides (in pixels)",
    )

    args = parser.parse_args()
    crop_media(args.input, args.margin)

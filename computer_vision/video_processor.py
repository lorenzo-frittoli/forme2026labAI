import cv2
import numpy as np
import os

fgbg = cv2.createBackgroundSubtractorMOG2(
    history=500, varThreshold=10, detectShadows=True
)

aisles = [
    np.array([[280, 240], [350, 230], [360, 440], [270, 450]], np.int32),
    np.array([[420, 230], [470, 230], [510, 415], [430, 430]], np.int32),
    np.array([[540, 225], [600, 225], [660, 400], [580, 400]], np.int32),
    np.array([[650, 220], [710, 210], [800, 360], [720, 375]], np.int32),
    np.array([[760, 200], [810, 200], [940, 340], [860, 370]], np.int32),
]


def process_frame(frame):
    # Remove static elements (background)
    backgound_mask = fgbg.apply(frame, learningRate=0.001)

    # Remove noise using kernel smoothing
    noise_removal = apply_basic_morphology(backgound_mask)

    # Find object contours
    contours, _ = cv2.findContours(
        noise_removal, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    # Find centroid of contours
    shopper_data = filter_and_count_contours(contours)

    # Sort people into zones
    aisle_data = count_people_in_zones(shopper_data, aisles)

    # Render contours
    contour_og = cv2.drawContours(frame.copy(), contours, -1, (255, 0, 0), 2)

    # Render labels
    aisle_labeled = render_aisle_labels(contour_og.copy(), aisle_data)
    fully_labeled = render_shopper_labels(aisle_labeled.copy(), shopper_data)

    # =======================================
    # USELESS TO LOGIC - just to render steps
    # =======================================
    noise_removal_color_canvas = cv2.cvtColor(noise_removal, cv2.COLOR_GRAY2BGR)

    # BW contours
    contour_bw = cv2.drawContours(
        noise_removal_color_canvas.copy(), contours, -1, (255, 0, 0), 2
    )

    # Shopper Labels
    shopper_labeled_bw = render_shopper_labels(contour_bw.copy(), shopper_data)
    shopper_labeled_og = render_shopper_labels(contour_og.copy(), shopper_data)

    # ---> NEW MASKING LOGIC HERE <---
    # cv2.bitwise_and uses the binary mask as a "cookie cutter" on the original frame
    masked_raw_bg = cv2.bitwise_and(frame, frame, mask=backgound_mask)
    masked_clean_bg = cv2.bitwise_and(frame, frame, mask=noise_removal)

    return {
        "0_original": frame,
        "1_background_mask": backgound_mask,
        "1a_masked_raw_bg": masked_raw_bg,  # <-- NEW
        "2_noise_removal": noise_removal,
        "2a_masked_clean_bg": masked_clean_bg,  # <-- NEW
        "3_contours_bw": contour_bw,
        "4_contours_og": contour_og,
        "5_shopper_labels_bw": shopper_labeled_bw,
        "6_shopper_labels_og": shopper_labeled_og,
        "7_final": fully_labeled,
    }


def apply_basic_morphology(fg_mask):
    # Gentle (small kernel) opening (erosion, dilation) to remove noise
    kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (4, 4))
    mask_no_noise = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel_small)

    # Aggressive (large kernel) closing operation (dilation, erosion) to fill in missing chunks
    kernel_large = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    cleaned_mask = cv2.morphologyEx(mask_no_noise, cv2.MORPH_CLOSE, kernel_large)

    return cleaned_mask


def filter_and_count_contours(contours):
    blob_data = []
    min_area = 400  # Minimum area for a blob to be considered a person
    expected_person_area = (
        900  # Area that a person occupies on average (for multi-person blobs)
    )

    for contour in contours:
        blob_area = cv2.contourArea(contour)

        if blob_area < min_area:
            continue

        # This is the "image moment" of the blob.
        # It is used to calculate the center of mass (centroid) of a blob
        M = cv2.moments(contour)
        number_of_pixels = M["m00"]
        sum_of_x_coordinates = M[
            "m10"
        ]  # Sum of x coordinates of all pixels in the blob
        sum_of_y_coordinates = M[
            "m01"
        ]  # Sum of y coordinates of all pixels in the blob

        # To avoid division by zero
        if number_of_pixels == 0:
            continue

        cX = int(sum_of_x_coordinates / number_of_pixels)  # Average x coordinate
        cY = int(sum_of_y_coordinates / number_of_pixels)  # Average y coordinate

        # Count how many people are in a blob
        raw_count = blob_area / expected_person_area
        estimated_count = max(
            1, round(raw_count)
        )  # Ensure there is at least 1 person per valid blob

        blob_data.append((cX, cY, estimated_count, contour))

    return blob_data


def count_people_in_zones(blob_data, aisles):
    """
    Checks each person's centroid against the defined zones.
    Returns a list of totals for each zone.
    """
    # Number of people per zone
    zone_totals = [0] * len(aisles)

    for cX, cY, count, contour in blob_data:
        for i, aisle in enumerate(aisles):
            # The 'False' argument means we only care IF it is inside,
            # not the exact mathematical distance to the edge.
            is_inside = cv2.pointPolygonTest(aisle, (cX, cY), measureDist=False)

            if is_inside >= 0:  # 1 (Inside) or 0 (On the edge)
                zone_totals[i] += count
                break

    return zone_totals


def render_aisle_labels(frame, aisle_data):
    for i, zone in enumerate(aisles):
        # Draw the polygon outline in yellow
        cv2.polylines(frame, [zone], isClosed=True, color=(0, 255, 255), thickness=2)

        # Draw lane label + counter
        text_x = zone[0][0]
        text_y = zone[0][1] - 10

        cv2.putText(
            frame,
            f"Lane {i+1}: {aisle_data[i]}",
            (text_x, text_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 255),
            2,
        )
    return frame


def render_shopper_labels(frame, shopper_data):
    for cX, cY, count, contour in shopper_data:
        # Draw the the center dot
        cv2.circle(frame, (cX, cY), 5, (0, 255, 0), -1)

        # Draw label
        cv2.putText(
            frame,
            f"{count}",
            (cX + 10, cY - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            fontScale=0.75,
            color=(0, 255, 0),
            thickness=2,
        )
    return frame


def make_path(directory, name):
    return os.path.join(directory, name)


def save_video(filename, frames, fps):
    """
    Takes a list of OpenCV frames and saves them as a video file.
    Automatically handles both Color (3-channel) and Grayscale (1-channel) frames.
    """
    if not frames:
        print("Error: The frame list is empty. Nothing to save.")
        return

    if not filename.lower().endswith((".mp4", ".avi", ".mov")):
        filename += ".mp4"

    # 1. Check if the frame is Grayscale (2 values) or Color (3 values)
    frame_shape = frames[0].shape

    if len(frame_shape) == 2:
        height, width = frame_shape
        is_color = False  # It's a 1-channel mask
    else:
        height, width, channels = frame_shape
        is_color = True  # It's a 3-channel color frame

    frame_size = (width, height)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    # 2. Pass the 'isColor' flag to the VideoWriter
    out = cv2.VideoWriter(filename, fourcc, fps, frame_size, isColor=is_color)

    print(f"Saving {len(frames)} frames to {filename} at {fps} FPS...")

    for frame in frames:
        out.write(frame)

    out.release()
    print(f"Video saved successfully: {filename}")


def process_video(input_path, output_path):
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        print(f"Error: Could not open video at {input_path}")
        return

    print("Processing video... Press 'q' to stop.")

    frames_by_name = {}

    while True:
        ret, frame = cap.read()
        if not ret:
            print("End of video stream.")
            break  # Video is finished

        for name, image in process_frame(frame).items():
            if name not in frames_by_name:
                frames_by_name[name] = [image]
            else:
                frames_by_name[name].append(image)

    fps = cap.get(cv2.CAP_PROP_FPS)

    for name, frames in frames_by_name.items():
        save_video(make_path(output_path, name), frames, fps)

    cap.release()


def main(input_path, output_path):
    """
    Loads an image or video, applies process_frame(),
    and displays the result on the screen.
    """
    process_video(input_path, output_path)


if __name__ == "__main__":
    input_file = "./test.mp4"
    output_path = "./output"

    main(input_file, output_path)

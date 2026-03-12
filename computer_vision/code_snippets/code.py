for contour in contours:
    blob_area = cv2.contourArea(contour)

    # This is the "image moment" of the blob.
    # It is used to calculate the center of mass (centroid) of a blob
    M = cv2.moments(contour)

    # Total number of pixels in the blob
    number_of_pixels = M["m00"]

    # Sum of x,y coordinates of all pixels in the blob
    sum_of_x_coordinates = M["m10"]
    sum_of_y_coordinates = M["m01"]

    # Average x,y coordinate (centroid position)
    cX = int(sum_of_x_coordinates / number_of_pixels)
    cY = int(sum_of_y_coordinates / number_of_pixels)

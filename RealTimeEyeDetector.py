import cv2
import numpy as np


def detect_red_eyes():
    """
    Captures video from the webcam and detects red areas in real-time.
    This is a basic implementation for demonstration purposes.
    For a real application, you would need to use more advanced
    techniques like face and eye detection.
    """
    # Initialize webcam capture
    cap = cv2.VideoCapture(0)

    # Check if the webcam is opened correctly
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    print("Press 'q' to exit the video stream.")

    while True:
        # Read a new frame from the webcam
        ret, frame = cap.read()

        # If the frame was not read successfully, break the loop
        if not ret:
            print("Error: Failed to read frame from webcam.")
            break

        # Convert the frame from BGR to HSV color space.
        # HSV is often better for color-based detection.
        hsv_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # Define the lower and upper bounds for the color red in HSV.
        # Red has a dual range in HSV, wrapping around the 180-degree mark.
        # This range can be adjusted based on the specific type of redness you are looking for.
        lower_red_1 = np.array([0, 100, 100])
        upper_red_1 = np.array([10, 255, 255])
        lower_red_2 = np.array([160, 100, 100])
        upper_red_2 = np.array([180, 255, 255])

        # Create masks to detect the red color
        mask_1 = cv2.inRange(hsv_frame, lower_red_1, upper_red_1)
        mask_2 = cv2.inRange(hsv_frame, lower_red_2, upper_red_2)
        red_mask = cv2.addWeighted(mask_1, 1.0, mask_2, 1.0, 0.0)

        # Use morphological operations to clean up the mask (remove small noise)
        kernel = np.ones((5, 5), np.uint8)
        red_mask = cv2.morphologyEx(red_mask, cv2.MORPH_OPEN, kernel)
        red_mask = cv2.morphologyEx(red_mask, cv2.MORPH_CLOSE, kernel)

        # Find contours in the red mask to identify red areas
        contours, _ = cv2.findContours(red_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

        is_red_detected = False
        # Iterate through the detected contours
        for contour in contours:
            # Filter out small contours which are likely just noise
            area = cv2.contourArea(contour)
            if area > 100:  # Adjust this threshold as needed
                is_red_detected = True
                # Get the bounding box for the red area and draw it on the frame
                x, y, w, h = cv2.boundingRect(contour)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)

        # Display the status message on the frame
        if is_red_detected:
            status_text = "Possible redness detected!"
            color = (0, 0, 255)  # Red
        else:
            status_text = "Normal eyes."
            color = (0, 255, 0)  # Green

        # Put the status text on the top of the frame
        cv2.putText(frame, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

        # Display the resulting frame
        cv2.imshow('Eye Detector', frame)

        # Break the loop if the 'q' key is pressed
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Release the webcam and destroy all windows
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    detect_red_eyes()

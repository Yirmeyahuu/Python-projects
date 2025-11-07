import cv2
import numpy as np
import tensorflow as tf


# --- IMPORTANT SETUP INSTRUCTIONS ---
# Before running this script, you must:
# 1. Install dependencies: pip install opencv-python tensorflow numpy
# 2. Train a TensorFlow model and save it as 'object_classifier_model.h5'.
#    (See the 'setup_and_training.md' file for guidance on this.)
# 3. Place the 'object_classifier_model.h5' file in the same directory as this script.
# ------------------------------------

def main():
    """
    Main function to run the real-time object classification from a webcam feed.
    """
    try:
        # Load the pre-trained model. This is where your custom-trained model goes.
        model = tf.keras.models.load_model('object_classifier_model.h5')

        # Define the labels in the same order as your model's output.
        # Ensure this matches the order used during training.
        labels = ['Plastic', 'Paper', 'Metal']

    except OSError:
        print("Error: Model file 'object_classifier_model.h5' not found.")
        print("Please train a model and save it to this directory before running.")
        return
    except Exception as e:
        print(f"An error occurred while loading the model: {e}")
        return

    # Start video capture from the default camera (index 0)
    cap = cv2.VideoCapture(0)

    # Check if the webcam is opened correctly
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    print("Live camera feed started. Press 'q' to exit.")

    while True:
        # Read a frame from the webcam
        ret, frame = cap.read()

        # If the frame was not read successfully, break the loop
        if not ret:
            print("Error: Failed to read frame.")
            break

        # --- Image Pre-processing for the model ---
        # Resize the frame to the input size required by the model (e.g., 224x224)
        processed_frame = cv2.resize(frame, (224, 224))

        # Convert the frame to a format the model can use:
        # 1. Add a batch dimension (e.g., from (224, 224, 3) to (1, 224, 224, 3))
        # 2. Normalize the pixel values to be between 0 and 1
        processed_frame = np.expand_dims(processed_frame, axis=0)
        processed_frame = processed_frame / 255.0

        # --- Make a Prediction ---
        prediction = model.predict(processed_frame)

        # Get the index of the class with the highest probability
        predicted_class_index = np.argmax(prediction[0])
        predicted_label = labels[predicted_class_index]
        confidence = prediction[0][predicted_class_index]

        # --- Display the results on the video feed ---
        # Prepare the text to display
        display_text = f"Prediction: {predicted_label} ({confidence:.2%})"

        # Set the color based on the prediction (optional but helpful)
        if predicted_label == 'Plastic':
            color = (255, 0, 0)  # Blue
        elif predicted_label == 'Paper':
            color = (0, 255, 0)  # Green
        else:  # Metal
            color = (0, 0, 255)  # Red

        # Put the text on the frame
        cv2.putText(frame, display_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)

        # Display the resulting frame
        cv2.imshow('Object Classifier', frame)

        # Break the loop if the 'q' key is pressed
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Release the webcam and destroy all windows
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

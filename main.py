import cv2
import numpy as np


def main():
    print("OpenCV version:", cv2.__version__)
    print("NumPy version:", np.__version__)

    camera = cv2.VideoCapture(0)
    window_name = "Camera Preview"

    try:
        if not camera.isOpened():
            print("Unable to open camera.")
            return

        while True:
            success, frame = camera.read()

            if not success:
                print("Unable to read camera frame.")
                break

            cv2.imshow(window_name, frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

            try:
                if cv2.getWindowProperty(window_name, cv2.WND_PROP_VISIBLE) < 1:
                    break
            except cv2.error:
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
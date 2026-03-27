import cv2
import numpy as np
import sys
import time
import process

def main():
    # 初始化模型
    face_detector, eye_detector, detector = process.init_cv()

    # 使用摄像头作为输入源（可以替换为网络请求接收的图像）
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("无法打开摄像头")
        return

    previous_right_keypoints = None
    previous_left_keypoints = None
    previous_right_blob_area = None
    previous_left_blob_area = None
    is_closing_eyes = False
    closing_start_time = None
    over_20s_warned = False  # 改成2秒了哈

    print("开始运行，按 Ctrl+C 退出...")

    while True:
        ret, base_image = cap.read()
        if not ret:
            print("无法读取图像帧")
            break

        processed_image = cv2.cvtColor(base_image, cv2.COLOR_RGB2GRAY)

        # 检测人脸
        face_frame, face_frame_gray, left_eye_estimated_position, right_eye_estimated_position, _, _ = process.detect_face(
            base_image, processed_image, face_detector)

        left_keypoints = None
        right_keypoints = None

        if face_frame is not None:
            # 检测双眼
            left_eye_frame, right_eye_frame, left_eye_frame_gray, right_eye_frame_gray = process.detect_eyes(
                face_frame, face_frame_gray, left_eye_estimated_position,
                right_eye_estimated_position, eye_detector)

            if right_eye_frame is not None:
                # 处理右眼
                right_keypoints, previous_right_keypoints, previous_right_blob_area = get_keypoints(
                    right_eye_frame, right_eye_frame_gray, threshold=50,
                    detector = detector,
                    previous_keypoint=previous_right_keypoints,
                    previous_area=previous_right_blob_area
                )

            if left_eye_frame is not None:
                # 处理左眼
                left_keypoints, previous_left_keypoints, previous_left_blob_area = get_keypoints(
                    left_eye_frame, left_eye_frame_gray, threshold=50,
                    detector = detector,
                    previous_keypoint=previous_left_keypoints,
                    previous_area=previous_left_blob_area
                )

        # 判断是否闭眼并记录时间
        if left_keypoints is None and right_keypoints is None:
            if not is_closing_eyes:
                is_closing_eyes = True
                closing_start_time = time.time()
                over_20s_warned = False
            else:
                current_time = time.time()
                closing_duration = current_time - closing_start_time
                if closing_duration > 2 and not over_20s_warned:
                    print("[警告] 闭眼时间已超过 2 秒！")
                    over_20s_warned = True
        else:
            if is_closing_eyes:
                is_closing_eyes = False
                closing_end_time = time.time()
                closing_duration = closing_end_time - closing_start_time
                print(f"[信息] 闭眼时长: {closing_duration:.2f} 秒")

        # 可选：显示图像（调试用）
        # cv2.imshow('Frame', base_image)
        if cv2.waitKey(1) == 27:
            break

    cap.release()
    cv2.destroyAllWindows()


def get_keypoints(frame, frame_gray, threshold, detector, previous_keypoint, previous_area):
    keypoints = process.process_eye(frame_gray, threshold, detector, prevArea=previous_area)
    if keypoints:
        previous_keypoint = keypoints
        previous_area = keypoints[0].size
    else:
        keypoints = previous_keypoint
    return keypoints, previous_keypoint, previous_area


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n程序终止。")
        sys.exit(0)
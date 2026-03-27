from flask import Flask, request, jsonify
import cv2
import numpy as np
import time
import process

app = Flask(__name__)

# 初始化模型
face_detector, eye_detector, detector = process.init_cv()

# 用于保存用户状态（闭眼状态）
eye_status = {
    "is_closing_eyes": False,
    "closing_start_time": None,
    "over_2s_warned": False
}

@app.route('/eyes', methods=['POST'])
def analyze():
    # 接收图像
    # file = request.files['image']
    # img = cv2.imdecode(np.frombuffer(file.read(), np.uint8), cv2.IMREAD_COLOR)

    data = request.data
    if not data:
        return None
    nparr = np.frombuffer(data, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return None

    # 图像预处理
    processed_image = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

    # 检测人脸
    face_frame, face_frame_gray, left_eye_pos, right_eye_pos, _, _ = process.detect_face(
        img, processed_image, face_detector)

    result = {"isAlert": False}  # 只返回是否警告
    left_keypoints = None
    right_keypoints = None

    if face_frame is not None:
        # 检测双眼
        left_eye_frame, right_eye_frame, left_eye_frame_gray, right_eye_frame_gray = process.detect_eyes(
            face_frame, face_frame_gray, left_eye_pos, right_eye_pos, eye_detector)

        if right_eye_frame is not None:
            # 处理右眼
            right_keypoints, _, _ = get_keypoints(
                right_eye_frame, right_eye_frame_gray, threshold=50,
                detector=detector,
                previous_keypoint=None,
                previous_area=None
            )

        if left_eye_frame is not None:
            # 处理左眼
            left_keypoints, _, _ = get_keypoints(
                left_eye_frame, left_eye_frame_gray, threshold=50,
                detector=detector,
                previous_keypoint=None,
                previous_area=None
            )

    # 判断是否闭眼
    if left_keypoints is None and right_keypoints is None:
        if not eye_status["is_closing_eyes"]:
            eye_status["is_closing_eyes"] = True
            eye_status["closing_start_time"] = time.time()
            eye_status["over_2s_warned"] = False
        else:
            duration = time.time() - eye_status["closing_start_time"]
            if duration >= 2 and not eye_status["over_2s_warned"]:
                result["isAlert"] = True
                eye_status["over_2s_warned"] = True
    else:
        if eye_status["is_closing_eyes"]:
            eye_status["is_closing_eyes"] = False
            eye_status["closing_start_time"] = None
            eye_status["over_2s_warned"] = False

    return result


def get_keypoints(frame, frame_gray, threshold, detector, previous_keypoint, previous_area):
    keypoints = process.process_eye(frame_gray, threshold, detector, prevArea=previous_area)
    if keypoints:
        previous_keypoint = keypoints
        previous_area = keypoints[0].size
    else:
        keypoints = previous_keypoint
    return keypoints, previous_keypoint, previous_area


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=True)
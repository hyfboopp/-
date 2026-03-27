import cv2
import numpy as np
import process
import requests
import time

def send_command_to_backend():
    try:
        url = "http://127.0.0.1:5000/api/eye_status"
        data = {"status": "eye_closed_over_2s"}
        response = requests.post(url, json=data)
        if response.status_code == 200:
            print("✅ 指令已成功发送给后端")
        else:
            print(f"❌ 发送失败，状态码: {response.status_code}")
    except Exception as e:
        print(f"🚫 发送指令时发生错误: {e}")

def main():
    # 初始化模型
    face_detector, eye_detector, detector = process.init_cv()

    # 打开摄像头
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("🚫 无法打开摄像头")
        return

    previous_right_keypoints = None
    previous_left_keypoints = None
    previous_right_blob_area = None
    previous_left_blob_area = None
    is_closing_eyes = False
    closing_start_time = None
    sent_2s_command = False
    over_20s_warned = False

    while True:
        ret, base_image = cap.read()
        if not ret:
            print("🚫 读取摄像头失败")
            break

        processed_image = cv2.cvtColor(base_image, cv2.COLOR_RGB2GRAY)

        face_frame, face_frame_gray, left_eye_pos, right_eye_pos, _, _ = process.detect_face(
            base_image, processed_image, face_detector)

        left_keypoints = None
        right_keypoints = None

        if face_frame is not None:
            left_eye_frame, right_eye_frame, left_eye_gray, right_eye_gray = process.detect_eyes(
                face_frame, face_frame_gray, left_eye_pos, right_eye_pos, eye_detector)

            # 检测右眼
            if right_eye_frame is not None:
                #right_eye_gray = cv2.cvtColor(right_eye_frame, cv2.COLOR_BGR2GRAY)
                right_keypoints = process.process_eye(right_eye_gray, 60, detector, prevArea=previous_right_blob_area)
                if right_keypoints:
                    previous_right_keypoints = right_keypoints
                    previous_right_blob_area = right_keypoints[0].size
                else:
                    right_keypoints = previous_right_keypoints

            # 检测左眼
            if left_eye_frame is not None:
               # left_eye_gray = cv2.cvtColor(left_eye_frame, cv2.COLOR_BGR2GRAY)
                left_keypoints = process.process_eye(left_eye_gray, 60, detector, prevArea=previous_left_blob_area)
                if left_keypoints:
                    previous_left_keypoints = left_keypoints
                    previous_left_blob_area = left_keypoints[0].size
                else:
                    left_keypoints = previous_left_keypoints

        # 判断闭眼时间
        if not left_keypoints and not right_keypoints:
            if not is_closing_eyes:
                is_closing_eyes = True
                closing_start_time = time.time()
                sent_2s_command = False
                over_20s_warned = False
            else:
                closing_duration = time.time() - closing_start_time
                if closing_duration > 5 and not sent_2s_command:
                    # send_command_to_backend()
                    sent_2s_command = True
                if closing_duration > 20 and not over_20s_warned:
                    print("⚠️ 提示：闭眼超过 20 秒！")
                    over_20s_warned = True
        else:
            if is_closing_eyes:
                is_closing_eyes = False
                print(f"👁️‍🗨️ 闭眼时长: {time.time() - closing_start_time:.2f} 秒")
                sent_2s_command = False

        # 可选：显示摄像头画面
        # cv2.imshow("frame", base_image)
        # if cv2.waitKey(1) & 0xFF == ord('q'):
        #     break

        time.sleep(0.01)  # 相当于 QTimer 的 10ms 周期

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

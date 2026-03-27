from flask import Flask, request, jsonify
from flask_cors import CORS
import cv2
import numpy as np
import process
import time
from datetime import datetime

app = Flask(__name__)
CORS(app)  # 启用CORS支持

# 初始化模型
try:
    face_detector, eye_detector, detector = process.init_cv()
    print("眼球追踪模型初始化成功")
except Exception as e:
    print(f"模型初始化失败: {e}")
    face_detector, eye_detector, detector = None, None, None

previous_right_keypoints = None
previous_left_keypoints = None
previous_right_blob_area = None
previous_left_blob_area = None
is_closing_eyes = False
closing_start_time = None
sent_alert_command = False
alert_dismissed = False  # 新增：标记用户是否已关闭提示框
last_time = None

# 配置参数
ALERT_THRESHOLD = 3  # 闭眼超过3秒触发警告
RESET_TIMEOUT = 2    # 超时重置时间

@app.route('/eyes', methods=['POST'])
def analyze():
    try:
        global previous_right_keypoints, previous_left_keypoints
        global previous_right_blob_area, previous_left_blob_area
        global is_closing_eyes, closing_start_time, sent_alert_command, alert_dismissed
        global last_time

        # 检查模型是否已初始化
        if face_detector is None or eye_detector is None or detector is None:
            return jsonify({
                "error": "眼球追踪模型未初始化", 
                "isAlert": False,
                "showDialog": False
            }), 500

        data = request.data
        if not data:
            return jsonify({
                "error": "没有接收到图像数据", 
                "isAlert": False,
                "showDialog": False
            }), 400
            
        nparr = np.frombuffer(data, np.uint8)
        base_image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if base_image is None:
            return jsonify({
                "error": "无法解码图像", 
                "isAlert": False,
                "showDialog": False
            }), 400
            
        processed_image = cv2.cvtColor(base_image, cv2.COLOR_RGB2GRAY)

        try:
            face_frame, face_frame_gray, left_eye_pos, right_eye_pos, _, _ = process.detect_face(
                base_image, processed_image, face_detector)
        except Exception as e:
            print(f"人脸检测错误: {e}")
            return jsonify({
                "isAlert": False, 
                "showDialog": False,
                "error": "人脸检测失败"
            })

        left_keypoints = None
        right_keypoints = None

        if face_frame is not None:
            try:
                left_eye_frame, right_eye_frame, left_eye_gray, right_eye_gray = process.detect_eyes(
                    face_frame, face_frame_gray, left_eye_pos, right_eye_pos, eye_detector)

                # 检测右眼
                if right_eye_frame is not None:
                    right_keypoints = process.process_eye(right_eye_gray, 60, detector, prevArea=previous_right_blob_area)
                    if right_keypoints:
                        previous_right_keypoints = right_keypoints
                        previous_right_blob_area = right_keypoints[0].size
                    else:
                        right_keypoints = previous_right_keypoints

                # 检测左眼
                if left_eye_frame is not None:
                    left_keypoints = process.process_eye(left_eye_gray, 60, detector, prevArea=previous_left_blob_area)
                    if left_keypoints:
                        previous_left_keypoints = left_keypoints
                        previous_left_blob_area = left_keypoints[0].size
                    else:
                        left_keypoints = previous_left_keypoints
            except Exception as e:
                print(f"眼部检测错误: {e}")

        # 超时重置逻辑
        if last_time is not None and time.time() - last_time > RESET_TIMEOUT:
            last_time = time.time()
            previous_right_keypoints = None
            previous_left_keypoints = None
            previous_right_blob_area = None
            previous_left_blob_area = None
            is_closing_eyes = False
            closing_start_time = None
            sent_alert_command = False
            alert_dismissed = False
            print("超时重置")
            return jsonify({
                "isAlert": False,
                "showDialog": False,
                "closingDuration": 0
            })

        last_time = time.time()
        
        # 判断闭眼状态
        eyes_closed = not left_keypoints and not right_keypoints
        current_time = time.time()
        
        if eyes_closed:
            if not is_closing_eyes:
                # 开始闭眼
                is_closing_eyes = True
                closing_start_time = current_time
                sent_alert_command = False
                alert_dismissed = False
                print("检测到开始闭眼")
                
                return jsonify({
                    "isAlert": False,
                    "showDialog": False,
                    "closingDuration": 0,
                    "eyesClosed": True
                })
            else:
                # 持续闭眼
                closing_duration = current_time - closing_start_time
                print(f"持续闭眼: {closing_duration:.1f} 秒")
                
                # 检查是否需要触发警告
                if closing_duration > ALERT_THRESHOLD and not sent_alert_command:
                    sent_alert_command = True
                    print(f"⚠️ 提示：闭眼超过 {ALERT_THRESHOLD} 秒！触发警告")
                    
                    return jsonify({
                        "isAlert": True,
                        "showDialog": True,
                        "closingDuration": round(closing_duration, 1),
                        "eyesClosed": True,
                        "message": f"检测到您已闭眼 {round(closing_duration, 1)} 秒，请注意安全！"
                    })
                
                # 如果已经发送过警告但用户还没关闭提示框
                if sent_alert_command and not alert_dismissed:
                    return jsonify({
                        "isAlert": True,
                        "showDialog": True,
                        "closingDuration": round(closing_duration, 1),
                        "eyesClosed": True,
                        "message": f"检测到您已闭眼 {round(closing_duration, 1)} 秒，请注意安全！"
                    })
                
                return jsonify({
                    "isAlert": closing_duration > ALERT_THRESHOLD,
                    "showDialog": False,
                    "closingDuration": round(closing_duration, 1),
                    "eyesClosed": True
                })
        else:
            # 睁眼状态
            if is_closing_eyes:
                # 从闭眼状态转为睁眼
                final_duration = current_time - closing_start_time
                print(f"👁️ 闭眼结束，总时长: {final_duration:.1f} 秒")
                
                # 重置状态
                is_closing_eyes = False
                sent_alert_command = False
                alert_dismissed = False
                closing_start_time = None
            
            return jsonify({
                "isAlert": False,
                "showDialog": False,
                "closingDuration": 0,
                "eyesClosed": False
            })
        
    except Exception as e:
        print(f"API错误: {e}")
        return jsonify({
            "error": f"服务器内部错误: {str(e)}", 
            "isAlert": False,
            "showDialog": False
        }), 500

@app.route('/dismiss_alert', methods=['POST'])
def dismiss_alert():
    """用户关闭警告提示框的端点"""
    global alert_dismissed
    alert_dismissed = True
    print("用户已关闭警告提示框")
    return jsonify({"success": True, "message": "警告已关闭"})

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy", "service": "eye_tracking"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=True) 
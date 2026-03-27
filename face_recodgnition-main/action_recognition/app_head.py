from flask import Flask, request, jsonify
import cv2
import numpy as np
from action_recognition.headPostEstimation import HeadPostEstimation

app = Flask(__name__)
head_post = HeadPostEstimation()
img_buffer = []

@app.route('/head', methods=['POST'])
def handle_image():
    image_data = request.data
    nparr = np.frombuffer(image_data, np.int8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return jsonify({"error": "无法解码图像"}), 400

    # Add frame to buffer
    img_buffer.append(img)
    if len(img_buffer) > 50: #控制缓冲区大小，避免内存溢出
        img_buffer.pop(0)

    # 检测动作
    is_pass, act = head_post.detect_pose_by_img_list(img_list=img_buffer, poses=head_post.SHAKE_ACTION)
    # print(act)

    if not is_pass:
        return {"action": "Unknown"}
    if act:
        # img_buffer.clear()
        return {"action": "Shake" } #    NOD_ACTION =1, SHAKE_ACTION = 0
    else:
        return {"action": "Nod"}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5003)
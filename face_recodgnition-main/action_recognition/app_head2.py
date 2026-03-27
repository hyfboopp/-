import threading
import cv2
import numpy as np
from flask import Flask, request, jsonify
from action_recognition.headPostEstimation import HeadPostEstimation


app = Flask(__name__)
task_results = {}  # 存储任务结果 {task_id: result}
current_task_id = 0
buffer_lock = threading.Lock()
head_post = HeadPostEstimation()
img_buffer = []


# 模拟耗时检测函数
def detect_pose_async(task_id, img_buffer):
    is_pass, act = head_post.detect_pose_by_img_list(img_list=img_buffer, poses=head_post.SHAKE_ACTION)
    with buffer_lock:
        task_results[task_id] = {"is_pass": is_pass, "act": act}

@app.route('/head', methods=['POST'])
def handle_image():
    global current_task_id

    image_data = request.data
    nparr = np.frombuffer(image_data, np.int8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return jsonify({"error": "无法解码图像"}), 400

    # 添加到缓冲区
    img_buffer.append(img)
    if len(img_buffer) > 50:
        img_buffer.pop(0)

    # 分配任务ID
    with buffer_lock:
        task_id = current_task_id
        current_task_id += 1

    # 启动线程处理检测
    thread = threading.Thread(target=detect_pose_async, args=(task_id, img_buffer.copy()))
    thread.start()

    return jsonify({"task_id": task_id}), 202  # 返回接受请求，处理中

@app.route('/result/<int:task_id>', methods=['GET'])
def get_result(task_id):
    with buffer_lock:
        result = task_results.get(task_id)

    if result is None:
        return jsonify({"status": "processing"})
    else:
        if not result["is_pass"]:
            return jsonify({"action": "Unknown"})
        if result["act"]:
            return jsonify({"action": "Shake"})
        else:
            return jsonify({"action": "Nod"})
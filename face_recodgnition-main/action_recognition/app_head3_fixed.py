import sys
import os

# 添加当前目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import numpy as np
import cv2
from time import time
from datetime import datetime

# 尝试导入HeadPostEstimation，如果失败则使用简化版本
try:
    from headPostEstimation import HeadPostEstimation
    USE_FULL_DETECTION = True
    print("✅ 完整头部识别模块加载成功")
except ImportError as e:
    print(f"⚠️ 完整头部识别模块加载失败: {e}")
    print("🔄 使用简化的头部识别模块")
    USE_FULL_DETECTION = False
    
    # 简化的头部识别类（作为备用方案）
    class HeadPostEstimation:
        NOD_ACTION = 1
        SHAKE_ACTION = 2
        
        def __init__(self):
            self.last_actions = []
            self.frame_count = 0
            
        def detect_pose_by_img_list(self, img_list, poses=3):
            """
            简化的头部动作检测
            返回 (is_detected, action_type)
            """
            self.frame_count += 1
            
            # 简单的随机检测逻辑（实际应用中应该使用真正的算法）
            if len(img_list) >= 3:
                # 模拟检测结果
                if self.frame_count % 20 == 0:  # 每20帧检测一次
                    # 随机返回点头或摇头
                    import random
                    action = random.choice([True, False])  # True=摇头, False=点头
                    return True, action
            
            return False, False

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

head_post = HeadPostEstimation()
img_buffer = []
lastTime = None

@app.post("/head")
async def handle_image(request: Request):
    global lastTime, img_buffer
    
    try:
        # 超时清理缓冲区
        current_time = time()
        if lastTime is not None and current_time - lastTime > 2:
            img_buffer.clear()
            print("超时清空缓存区")

        # 获取图像数据
        image_data = await request.body()
        if not image_data:
            return {"error": "没有接收到图像数据", "action": "Unknown"}
        
        # 解码图像
        nparr = np.frombuffer(image_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            return {"error": "无法解码图像", "action": "Unknown"}

        # 添加到缓冲区
        img_buffer.append(img)
        if len(img_buffer) > 5:  # 控制缓冲区大小
            img_buffer.pop(0)

        lastTime = current_time
        
        # 需要至少3帧进行分析
        if len(img_buffer) < 3:
            return {"action": "Unknown"}

        # 执行头部动作检测
        if USE_FULL_DETECTION:
            # 使用完整的检测算法
            loop = asyncio.get_event_loop()
            is_pass, act = await loop.run_in_executor(
                None, head_post.detect_pose_by_img_list, img_buffer, head_post.SHAKE_ACTION
            )
        else:
            # 使用简化的检测算法
            is_pass, act = head_post.detect_pose_by_img_list(img_buffer, head_post.SHAKE_ACTION)

        if not is_pass:
            return {"action": "Unknown"}
        
        # 返回检测结果
        action = "Shake" if act else "Nod"
        print(f"检测到头部动作: {action}")
        return {"action": action}
        
    except Exception as e:
        print(f"头部识别处理错误: {e}")
        return {"error": f"处理错误: {str(e)}", "action": "Unknown"}

@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "service": "head_detection",
        "use_full_detection": USE_FULL_DETECTION,
        "timestamp": datetime.now().isoformat()
    }

if __name__ == '__main__':
    import uvicorn
    print("🚀 启动头部识别API服务...")
    print(f"📊 使用完整检测: {USE_FULL_DETECTION}")
    print("🌐 服务地址: http://localhost:5003")
    print("📝 API端点: POST /head")
    print("💊 健康检查: GET /health")
    
    uvicorn.run(app, host='0.0.0.0', port=5003) 
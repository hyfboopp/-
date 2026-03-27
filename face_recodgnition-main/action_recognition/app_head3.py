from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from headPostEstimation import HeadPostEstimation
import asyncio
import numpy as np
import cv2
from time import time
from datetime import datetime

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
    if lastTime != None and time.time()-lastTime > 2:
        img_buffer.clear()
        print("超时清空缓存区")

    # print("get:", datetime.fromtimestamp(time()).strftime('%Y-%m-%d %H:%M:%S'))
    image_data = await request.body()  # 获取原始二进制数据
    nparr = np.frombuffer(image_data, np.int8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return {"error": "无法解码图像"}

    # 添加到缓冲区
    img_buffer.append(img)
    if len(img_buffer) > 5:  # 控制缓冲区大小，避免内存溢出
        img_buffer.pop(0)

    if len(img_buffer) < 3:
        print("too little")
        return {"action": "Unknown"}

    # 异步执行耗时任务
    loop = asyncio.get_event_loop()
    is_pass, act = await loop.run_in_executor(
        None, head_post.detect_pose_by_img_list, img_buffer, head_post.SHAKE_ACTION
    )

    # print("finish:", datetime.fromtimestamp(time()).strftime('%Y-%m-%d %H:%M:%S'))
    if not is_pass:
        print("Unknown")
        return {"action": "Unknown"}
    # print("Shake" if act else "Nod")
    return {"action": "Shake" if act else "Nod"}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "head_recognition"}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=5003)
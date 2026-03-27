#!/usr/bin/env python3
"""
安装手势识别API所需的CORS依赖
"""

import subprocess
import sys

def install_package(package):
    """安装Python包"""
    try:
        print(f"正在安装 {package}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✅ {package} 安装成功")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {package} 安装失败: {e}")
        return False

def main():
    print("🔧 开始安装手势识别API依赖...")
    
    packages = [
        "flask-cors",
        "flask",
        "opencv-python",
        "numpy",
        "fastapi",
        "uvicorn",
        "paddlepaddle",
        "paddlehub"
    ]
    
    success_count = 0
    for package in packages:
        if install_package(package):
            success_count += 1
    
    print(f"\n📊 安装完成: {success_count}/{len(packages)} 个包安装成功")
    
    if success_count == len(packages):
        print("✅ 所有依赖安装成功！")
        print("\n🚀 现在可以启动后端服务:")
        print("1. python gesture_recognizer/app_gesture.py")
        print("2. python python-opencv-eye_trail-master/app_eye.py") 
        print("3. python face_recodgnition-main/action_recognition/app_head3.py")
    else:
        print("⚠️ 部分依赖安装失败，请手动安装")

if __name__ == "__main__":
    main() 
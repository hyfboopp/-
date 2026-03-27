@echo off
echo =======================================
echo 启动AI服务 (手势识别 + 眼球追踪 + 头部识别)
echo =======================================

echo.
echo [1/4] 检查Python环境...
python --version
if %errorlevel% neq 0 (
    echo 错误: Python未安装或未添加到PATH
    pause
    exit /b 1
)

echo.
echo [2/5] 安装依赖...
python install_cors.py
if %errorlevel% neq 0 (
    echo 警告: 依赖安装可能有问题，继续启动服务...
)

echo 检查语音控制依赖...
cd speech
python -c "import speech_recognition, transformers, pyttsx3, pyaudio, requests, comtypes; print('语音控制依赖检查通过')" 2>nul
if %errorlevel% neq 0 (
    echo 安装语音控制依赖...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo 警告: 语音控制依赖安装失败，可能影响语音功能
    )
)

echo 运行语音控制环境测试...
python test_speech.py
if %errorlevel% neq 0 (
    echo 警告: 语音控制环境测试失败，但继续启动服务...
    timeout /t 3 /nobreak >nul
)
cd ..

echo.
echo [3/5] 启动服务...

echo 启动手势识别服务 (端口5001)...
start "手势识别服务" cmd /k "cd /d gesture_recognizer && python app_gesture.py"

echo 等待2秒...
timeout /t 2 /nobreak >nul

echo 启动眼球追踪服务 (端口5002)...
start "眼球追踪服务" cmd /k "cd /d python-opencv-eye_trail-master && python app_eye.py"

echo 等待2秒...
timeout /t 2 /nobreak >nul

echo 启动头部识别服务 (端口5003)...
start "头部识别服务" cmd /k "cd /d face_recodgnition-main/action_recognition && python app_head3.py"

echo 等待2秒...
timeout /t 2 /nobreak >nul

echo 启动语音控制服务...
start "语音控制服务" cmd /k "cd /d speech && python main.py"

echo 等待2秒...
timeout /t 2 /nobreak >nul


echo.
echo [6/6] 等待服务启动完成...
timeout /t 5 /nobreak >nul

echo.
echo =======================================
echo 测试服务连接...
echo =======================================
python test_services.py

echo.
echo =======================================
echo 服务启动完成！
echo =======================================
echo 手势识别: http://localhost:5001
echo 眼球追踪: http://localhost:5002  
echo 头部识别: http://localhost:5003
echo 疲劳警告: http://localhost:5004
echo 语音控制: 后台运行（连接到try1后端8080端口）
echo.
echo 现在可以打开 api-test.html 进行测试
echo 按任意键退出...
pause 
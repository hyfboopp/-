import comtypes
import pyttsx3
import logging
import threading
import time


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def speak(text: str):
    """直接调用即可播报，自动处理线程和COM初始化"""
    def _speak_in_thread():
        try:
            # 线程内初始化COM
            comtypes.CoInitialize()
            
            # 创建独立引擎实例
            engine = pyttsx3.init()
            
            # 配置中文语音（Windows示例）
            voices = engine.getProperty('voices')
            for voice in voices:
                if "zh-CN" in voice.id or "Huihui" in voice.name:
                    engine.setProperty('voice', voice.id)
                    break
            
            engine.say(text)
            engine.runAndWait()  # 阻塞直到播放完成
            
        except Exception as e:
            logging.error(f"播报失败: {e}")
            
        finally:
            if 'engine' in locals():
                engine.stop()
            comtypes.CoUninitialize()  # 释放资源

    # 启动独立线程
    threading.Thread(
        target=_speak_in_thread,
        daemon=True,
        name=f"SpeakThread-{text[:10]}"
    ).start()

def speak_fatigue_warning(level: int, duration: float):
    """
    疲劳驾驶分级语音警告
    :param level: 警告等级 (1=轻度, 2=中度, 3=严重)
    :param duration: 闭眼持续时间（秒）
    """
    messages = {
        1: "请注意行车安全",
        2: "警告！请目视前方",
        3: "请立即目视前方！危险！"
    }
    
    message = messages.get(level, "请注意安全驾驶")
    
    # 记录警告日志
    logging.warning(f"疲劳驾驶警告 - 等级:{level}, 持续:{duration:.1f}秒, 语音:'{message}'")
    
    # 播报警告
    speak(message)
    
    return message

def speak_with_repeat(text: str, repeat_count: int = 1, interval: float = 2.0):
    """
    重复播报功能，用于严重警告
    :param text: 播报文本
    :param repeat_count: 重复次数
    :param interval: 重复间隔（秒）
    """
    def _repeat_speak():
        for i in range(repeat_count):
            speak(text)
            if i < repeat_count - 1:  # 最后一次不需要等待
                time.sleep(interval)
    
    threading.Thread(
        target=_repeat_speak,
        daemon=True,
        name=f"RepeatSpeak-{text[:10]}"
    ).start()

# 使用示例
if __name__ == "__main__":
    # 测试分级警告
    print("测试疲劳驾驶警告系统...")
    
    # 轻度警告
    speak_fatigue_warning(1, 3.5)
    time.sleep(3)
    
    # 中度警告
    speak_fatigue_warning(2, 5.2)
    time.sleep(3)
    
    # 严重警告（重复播报）
    speak_with_repeat("请立即目视前方！危险！", 2, 1.5)
    
    # 保持程序运行
    try:
        while True:
            threading.Event().wait(1)
    except KeyboardInterrupt:
        print("\n程序退出")
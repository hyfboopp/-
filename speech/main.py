#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import speech_recognition as sr
import requests
import json
import logging
import time

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('speech_recognition/speech_module.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class VoiceController:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        
        # 调整识别器设置
        self.recognizer.energy_threshold = 300
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8
        
        # 指令映射
        self.command_mapping = {
            "暂停音乐": "MUSIC_PAUSE",
            "播放音乐": "MUSIC_PLAY", 
            "下一首": "MUSIC_NEXT",
            "上一首": "MUSIC_PREV",
            "调高音量": "VOLUME_UP",
            "调低音量": "VOLUME_DOWN",
            "打开导航": "NAVIGATION_START",
            "关闭导航": "NAVIGATION_STOP",
            "打开空调": "AC_ON",
            "关闭空调": "AC_OFF",
            "温度调高": "TEMP_UP",
            "温度调低": "TEMP_DOWN",
            "确认": "CONFIRM",
            "取消": "CANCEL"
        }
        
        # 本地反馈消息（临时解决方案）
        self.feedback_messages = {
            "MUSIC_PAUSE": "✓ 音乐已暂停",
            "MUSIC_PLAY": "✓ 音乐已播放",
            "MUSIC_NEXT": "✓ 已切换到下一首",
            "MUSIC_PREV": "✓ 已切换到上一首", 
            "VOLUME_UP": "✓ 音量已调高",
            "VOLUME_DOWN": "✓ 音量已调低",
            "NAVIGATION_START": "✓ 导航已开启",
            "NAVIGATION_STOP": "✓ 导航已关闭",
            "AC_ON": "✓ 空调已打开",
            "AC_OFF": "✓ 空调已关闭",
            "TEMP_UP": "✓ 温度已调高",
            "TEMP_DOWN": "✓ 温度已调低",
            "CONFIRM": "✓ 已确认",
            "CANCEL": "✓ 已取消"
        }
        
        logger.info("语音控制器初始化完成")
        
    def listen_for_speech(self):
        """监听语音输入"""
        try:
            with self.microphone as source:
                logger.info("正在调整环境噪音...")
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                
            logger.info("开始监听语音...")
            
            while True:
                try:
                    with self.microphone as source:
                        logger.info("请说话...")
                        # 监听音频，超时时间为5秒，短语超时时间为1秒
                        audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
                        
                    logger.info("正在识别语音...")
                    
                    # 使用Google语音识别
                    text = self.recognizer.recognize_google(audio, language='zh-CN')
                    logger.info(f"识别文本: {text}")
                    
                    # 解析并执行指令
                    self.process_command(text)
                    
                except sr.WaitTimeoutError:
                    logger.debug("监听超时，继续监听...")
                    continue
                except sr.UnknownValueError:
                    logger.warning("无法识别语音")
                    continue
                except sr.RequestError as e:
                    logger.error(f"语音识别服务错误: {e}")
                    time.sleep(2)
                    continue
                except KeyboardInterrupt:
                    logger.info("用户中断，停止监听")
                    break
                except Exception as e:
                    logger.error(f"监听过程中发生错误: {e}")
                    time.sleep(1)
                    continue
                    
        except Exception as e:
            logger.error(f"初始化麦克风失败: {e}")
            
    def process_command(self, text):
        """处理语音指令"""
        # 查找匹配的指令
        command = None
        for key, value in self.command_mapping.items():
            if key in text:
                command = value
                break
                
        if command:
            logger.info(f"解析指令: {command}")
            print(f"识别指令：{command}")
            
            # 临时解决方案：使用本地反馈而不是调用后端
            self.handle_command_locally(text, command)
        else:
            logger.warning(f"未识别的指令: {text}")
            print(f"[警告] 未知指令：{text}")
            
    def handle_command_locally(self, original_text, command):
        """本地处理指令（临时解决方案）"""
        try:
            # 模拟成功的响应
            if command in self.feedback_messages:
                feedback = self.feedback_messages[command]
                logger.info(f"本地处理指令成功: {command}")
                print(f"[本地处理] {feedback}")
                
                # 模拟前端效果
                if command == "MUSIC_PAUSE":
                    print("🎵 音乐播放器状态: 已暂停")
                elif command == "MUSIC_PLAY":
                    print("🎵 音乐播放器状态: 正在播放")
                elif command == "VOLUME_UP":
                    print("🔊 音量: 已调高 (+5)")
                elif command == "VOLUME_DOWN":
                    print("🔉 音量: 已调低 (-5)")
                elif command == "NAVIGATION_START":
                    print("🗺️ 导航系统: 已启动")
                elif command == "NAVIGATION_STOP":
                    print("🗺️ 导航系统: 已关闭")
                elif command == "AC_ON":
                    print("❄️ 空调系统: 已开启")
                elif command == "AC_OFF":
                    print("❄️ 空调系统: 已关闭")
                elif command == "TEMP_UP":
                    print("🌡️ 温度: 已调高 (+2°C)")
                elif command == "TEMP_DOWN":
                    print("🌡️ 温度: 已调低 (-2°C)")
                    
                # 尝试调用后端（非阻塞）
                try:
                    self.try_send_to_backend(original_text, command)
                except Exception as e:
                    logger.warning(f"后端调用失败，但本地处理成功: {e}")
                    
            else:
                logger.warning(f"未知指令: {command}")
                print(f"[警告] 未知指令：{command}")
                
        except Exception as e:
            logger.error(f"本地处理指令失败: {e}")
            print(f"[错误] 指令处理失败: {e}")
            
    def try_send_to_backend(self, original_text, command):
        """尝试发送到后端（非阻塞，失败不影响本地处理）"""
        try:
            # 构造发送给software后端的数据
            payload = {
                "command": original_text,  # 发送中文指令
                "confidence": 0.85
            }
            
            headers = {
                "Content-Type": "application/json"
            }
            
            # 尝试发送到software后端
            software_url = "http://localhost:8081/api/voice/command"
            response = requests.post(
                software_url,
                headers=headers,
                data=json.dumps(payload),
                timeout=3  # 短超时，不阻塞本地处理
            )
            
            if response.status_code == 200:
                logger.info("后端调用成功")
                print("[后端] 指令已同步到系统")
            else:
                logger.warning(f"后端调用失败: {response.status_code}")
                
        except Exception as e:
            logger.debug(f"后端调用异常（预期行为）: {e}")
            # 不打印错误，因为这是预期的临时情况

def main():
    print("=" * 60)
    print("🎤 车载语音控制系统")
    print("=" * 60)
    print("支持的指令:")
    print("🎵 音乐控制: 播放音乐, 暂停音乐, 下一首, 上一首")
    print("🔊 音量控制: 调高音量, 调低音量") 
    print("🗺️ 导航控制: 打开导航, 关闭导航")
    print("❄️ 空调控制: 打开空调, 关闭空调, 温度调高, 温度调低")
    print("✅ 确认取消: 确认, 取消")
    print("=" * 60)
    print("⚠️  注意: 当前使用本地模拟模式（临时解决方案）")
    print("📢 请清晰地说出指令，按 Ctrl+C 退出")
    print("=" * 60)
    
    controller = VoiceController()
    
    try:
        controller.listen_for_speech()
    except KeyboardInterrupt:
        print("\n👋 语音控制系统已停止")
    except Exception as e:
        print(f"\n❌ 系统错误: {e}")
        logger.error(f"系统错误: {e}")

if __name__ == "__main__":
    main()

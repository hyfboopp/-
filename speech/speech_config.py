#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
语音控制模块配置文件
"""

import os
import json

# 默认配置
DEFAULT_CONFIG = {
    # 后端API配置
    "api": {
        "url": "http://localhost:8081/api/voice/command",  # software后端
        "timeout": 10,
        "retry_attempts": 3,
        "retry_delay": 1.0
    },
    
    # 语音识别配置
    "speech_recognition": {
        "language": "zh-CN",
        "timeout": 5,
        "phrase_timeout": 1,
        "energy_threshold": 300,
        "dynamic_energy_threshold": True,
        "pause_threshold": 0.8,
        "phrase_time_limit": 10
    },
    
    # 指令映射配置
    "command_mapping": {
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
    },
    
    # 本地反馈配置（临时启用以绕过后端问题）
    "local_feedback": {
        "enable_local_feedback": True,  # 临时启用本地反馈
        "simulate_backend_response": True,  # 模拟后端响应
        "feedback_messages": {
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
    },
    
    # 日志配置
    "logging": {
        "level": "INFO",
        "format": "%(asctime)s - %(levelname)s - %(message)s",
        "file": "speech_recognition/speech_module.log"
    },
    
    # 向后兼容的配置项
    "java_backend_url": "http://localhost:8081/api/voice/command",
    "default_user_id": 1,
    "confidence_threshold": 0.7,
    "request_timeout": 5,
    "enable_local_feedback": True,
    "enable_java_backend": True
}

class SpeechConfig:
    def __init__(self, config_file="speech_config.json"):
        self.config_file = config_file
        self.config = self.load_config()
    
    def load_config(self):
        """加载配置文件，如果不存在则创建默认配置"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    # 合并默认配置，确保所有必需的键都存在
                    merged_config = DEFAULT_CONFIG.copy()
                    merged_config.update(loaded_config)
                    return merged_config
            except Exception as e:
                print(f"配置文件加载失败，使用默认配置: {e}")
                return DEFAULT_CONFIG.copy()
        else:
            # 创建默认配置文件
            self.save_config(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()
    
    def save_config(self, config=None):
        """保存配置到文件"""
        if config is None:
            config = self.config
        
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=4)
            print(f"配置已保存到: {self.config_file}")
        except Exception as e:
            print(f"配置保存失败: {e}")
    
    def get(self, key, default=None):
        """获取配置值"""
        return self.config.get(key, default)
    
    def set(self, key, value):
        """设置配置值"""
        self.config[key] = value
    
    def update(self, updates):
        """批量更新配置"""
        self.config.update(updates)
    
    @property
    def java_backend_url(self):
        return self.config.get("java_backend_url")
    
    @property
    def default_user_id(self):
        return self.config.get("default_user_id")
    
    @property
    def confidence_threshold(self):
        return self.config.get("confidence_threshold")
    
    @property
    def request_timeout(self):
        return self.config.get("request_timeout")
    
    @property
    def enable_local_feedback(self):
        return self.config.get("enable_local_feedback")
    
    @property
    def enable_java_backend(self):
        return self.config.get("enable_java_backend")

# 全局配置实例
speech_config = SpeechConfig()

if __name__ == "__main__":
    # 测试配置
    print("当前配置:")
    for key, value in speech_config.config.items():
        print(f"  {key}: {value}")
    
    # 保存配置
    speech_config.save_config() 
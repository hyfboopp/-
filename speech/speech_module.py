import os
import json
import threading
import queue
import logging
import speech_recognition as sr
from transformers import pipeline, AutoTokenizer
import pyaudio
import wave
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler('speech_recognition/speech_module.log'), logging.StreamHandler()]
)

#语音识别模块
class SpeechRecognitionModule:
    def __init__(self, config_path='speech_recognition/speech_config.json'):
        self.config = self.load_config(config_path)
        self.language = self.config['language']
        self.sample_rate = self.config['sample_rate']
        self.chunk_size = self.config['chunk_size']
        self.command_mapping = self.config['command_mapping']
        self.nlp_model = self.load_nlp_model()#加载预训练的中文 NLP 模型（用于意图分类）
        self.audio_queue = queue.Queue()#语音指令队列
        self.is_listening = False
        self.recognizer = sr.Recognizer()#初始化麦克风和识别器
        self.microphone = sr.Microphone(sample_rate=self.sample_rate)
        self.logger = logging.getLogger(__name__)

    def load_config(self, path):
        """加载配置文件"""
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)

  
    def load_nlp_model(self):
        """加载自然语言处理模型（中文意图分类）"""
        local_model_path = 'uer-roberta' 
        return pipeline(
            'text-classification',
            model=local_model_path,
            tokenizer=local_model_path
        )

    def calibrate_microphone(self):
        """校准麦克风环境噪声"""
        with self.microphone as source:
            #开启麦克风监听 2 秒，分析环境背景噪声，自动调整识别器的能量阈值（energy_threshold）
            # 安静环境：阈值约 300-500，嘈杂环境（如车内）：阈值可能提升至 2000+
            self.recognizer.adjust_for_ambient_noise(source, duration=2)
            self.logger.info(f"麦克风校准完成，当前能量阈值: {self.recognizer.energy_threshold}")

    def start_listening(self):
        """启动实时语音监听（多线程）"""
        #创建守护线程 listening_thread，在线程中持续监听麦克风输入
        if self.is_listening:
            return
        self.is_listening = True
        self.listening_thread = threading.Thread(target=self.listen_continuously)
        self.listening_thread.daemon = True
        self.listening_thread.start()
        self.logger.info("语音监听已启动")

    def stop_listening(self):
        """停止语音监听"""
        self.is_listening = False
        if self.listening_thread:
            self.listening_thread.join()
        self.logger.info("语音监听已停止")

    def listen_continuously(self):
        """后台持续监听语音输入"""
        with self.microphone as source:
            while self.is_listening:
                try:#使用 recognizer.listen() 捕获语音片段：超时设置：5 秒无输入则重置；最大录音时长：3 秒（避免长对话）
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=3)
                    self.process_audio(audio)
                except sr.WaitTimeoutError:
                    continue
                except Exception as e:
                    self.logger.error(f"语音监听异常: {e}")

    def process_audio(self, audio_data):
        """处理音频数据，转换为文本并解析指令"""
        try:
            # 语音转文本（中文识别）
            #调用 Google Speech Recognition API（离线版可选 CMU Sphinx），支持中文识别（language="zh-CN"）
            text = self.recognizer.recognize_google(audio_data, language="cmn-CN")
            self.logger.info(f"识别文本: {text}")

            # 解析指令（关键词匹配 + NLP模型分类）
            command = self.parse_command(text)
            if command:
                self.logger.info(f"解析指令: {command}")
                self.audio_queue.put(command)  # 将指令放入队列供主系统处理

        except sr.UnknownValueError:
            self.logger.warning("无法识别语音")
        except sr.RequestError as e:
            self.logger.error(f"语音识别服务请求失败: {e}")

    def parse_command(self, text):
        """解析自然语言文本为系统指令"""
        # 1. 关键词匹配（优先处理明确指令）
        for keyword, cmd in self.command_mapping.items():
            if keyword in text:
                return cmd
        
        # 2. 模型分类（处理复杂指令），使用 RoBERTa 模型分析语义，输出意图标签（如 "导航控制"）
        try:
            result = self.nlp_model(text)[0]
            if result['score'] > 0.7:  # 置信度阈值
                return result['label']
        except Exception as e:
            self.logger.error(f"自然语言处理失败: {e}")
        
        return None

    def get_latest_command(self, timeout=1):
        """获取最新指令（带超时控制）"""
        try:
            return self.audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None
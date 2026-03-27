from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
import time
from datetime import datetime
from speech_synthesis import speak_fatigue_warning, speak_with_repeat

app = Flask(__name__)
CORS(app)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('fatigue_warning.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# 用户警告状态跟踪
user_warning_state = {}

class FatigueWarningState:
    def __init__(self):
        self.warning_level = 0
        self.last_warning_time = 0
        self.warning_count = 0
        self.escalation_time = 0
        self.is_active = False

@app.route('/fatigue/warning', methods=['POST'])
def trigger_fatigue_warning():
    """触发疲劳驾驶警告"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "没有接收到数据"}), 400
        
        user_id = data.get('userId', 'default')
        duration = data.get('duration', 0)
        eyes_closed = data.get('eyesClosed', False)
        
        # 获取或创建用户警告状态
        if user_id not in user_warning_state:
            user_warning_state[user_id] = FatigueWarningState()
        
        state = user_warning_state[user_id]
        current_time = time.time()
        
        if not eyes_closed:
            # 睁眼状态，重置警告
            if state.is_active:
                logger.info(f"用户 {user_id} 睁眼，重置警告状态")
                state.is_active = False
                state.warning_level = 0
                state.escalation_time = 0
            
            return jsonify({
                "success": True,
                "action": "reset",
                "message": "警告已重置"
            })
        
        # 闭眼状态，判断警告等级
        warning_level = determine_warning_level(duration)
        
        # 检查是否需要升级警告
        should_trigger = False
        if not state.is_active:
            # 首次触发
            should_trigger = True
            state.is_active = True
            state.escalation_time = current_time
        elif warning_level > state.warning_level:
            # 警告等级升级
            should_trigger = True
        elif warning_level == 3 and (current_time - state.last_warning_time) > 3:
            # 严重警告需要重复播报
            should_trigger = True
        
        if should_trigger:
            state.warning_level = warning_level
            state.last_warning_time = current_time
            state.warning_count += 1
            
            # 触发语音警告
            if warning_level == 3:
                # 严重警告，重复播报
                speak_with_repeat("请立即目视前方！危险！", 2, 1.5)
                message = "严重疲劳驾驶警告！请立即目视前方！"
            else:
                message = speak_fatigue_warning(warning_level, duration)
            
            logger.warning(f"用户 {user_id} 疲劳驾驶警告 - 等级:{warning_level}, 持续:{duration:.1f}秒")
            
            return jsonify({
                "success": True,
                "action": "warning",
                "level": warning_level,
                "duration": duration,
                "message": message,
                "warningCount": state.warning_count,
                "visualAlert": {
                    "type": get_visual_alert_type(warning_level),
                    "color": get_alert_color(warning_level),
                    "flashRate": get_flash_rate(warning_level)
                }
            })
        
        return jsonify({
            "success": True,
            "action": "monitoring",
            "level": warning_level,
            "duration": duration
        })
        
    except Exception as e:
        logger.error(f"疲劳警告处理失败: {e}")
        return jsonify({"error": f"处理失败: {str(e)}"}), 500

def determine_warning_level(duration):
    """根据闭眼持续时间确定警告等级"""
    if duration >= 8:
        return 3  # 严重警告
    elif duration >= 5:
        return 2  # 中度警告
    elif duration >= 3:
        return 1  # 轻度警告
    else:
        return 0  # 无警告

def get_visual_alert_type(level):
    """获取视觉警告类型"""
    types = {
        1: "status_warning",
        2: "dashboard_flash", 
        3: "full_screen_alert"
    }
    return types.get(level, "none")

def get_alert_color(level):
    """获取警告颜色"""
    colors = {
        1: "#FFA500",  # 橙色
        2: "#FF4500",  # 红橙色
        3: "#FF0000"   # 红色
    }
    return colors.get(level, "#FFFFFF")

def get_flash_rate(level):
    """获取闪烁频率（毫秒）"""
    rates = {
        1: 1000,  # 1秒
        2: 500,   # 0.5秒
        3: 200    # 0.2秒
    }
    return rates.get(level, 1000)

@app.route('/fatigue/status', methods=['GET'])
def get_fatigue_status():
    """获取疲劳驾驶状态"""
    user_id = request.args.get('userId', 'default')
    
    if user_id in user_warning_state:
        state = user_warning_state[user_id]
        return jsonify({
            "userId": user_id,
            "isActive": state.is_active,
            "warningLevel": state.warning_level,
            "warningCount": state.warning_count,
            "lastWarningTime": state.last_warning_time
        })
    
    return jsonify({
        "userId": user_id,
        "isActive": False,
        "warningLevel": 0,
        "warningCount": 0,
        "lastWarningTime": 0
    })

@app.route('/fatigue/reset', methods=['POST'])
def reset_fatigue_warning():
    """重置疲劳驾驶警告状态"""
    try:
        data = request.get_json()
        user_id = data.get('userId', 'default') if data else 'default'
        
        if user_id in user_warning_state:
            del user_warning_state[user_id]
            logger.info(f"已重置用户 {user_id} 的疲劳驾驶警告状态")
        
        return jsonify({
            "success": True,
            "message": "警告状态已重置"
        })
        
    except Exception as e:
        logger.error(f"重置警告状态失败: {e}")
        return jsonify({"error": f"重置失败: {str(e)}"}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        "status": "healthy",
        "service": "fatigue_warning_service",
        "timestamp": datetime.now().isoformat(),
        "active_users": len(user_warning_state)
    })

if __name__ == '__main__':
    logger.info("启动疲劳驾驶警告服务...")
    app.run(host='0.0.0.0', port=5004, debug=False) 
# backend.py
from flask import Flask, request
from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")

# 用于接收模型发来的指令的API
@app.route('/api/eye_status', methods=['POST'])
def eye_status():
    data = request.json
    status = data.get('status')
    if status == 'eye_closed_over_2s':
        print("收到闭眼超过2秒指令，向前端广播警告")
        socketio.emit('eye_warning', {'message': '驾驶员闭眼超过2秒，请注意安全！'})
        return {'result': 'warning_sent'}, 200
    else:
        return {'result': 'unknown_status'}, 400

@socketio.on('connect')
def handle_connect():
    print("前端已连接")

@socketio.on('disconnect')
def handle_disconnect():
    print("前端断开连接")

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000,debug=True,allow_unsafe_werkzeug=True)

from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import requests
from datetime import datetime, timezone

# 嚴格指定前端樣板與靜態檔案路由至 20260507 資料夾
app = Flask(
    __name__,
    template_folder='20260507/templates',
    static_folder='20260507/static'
)
app.secret_key = "pwa_chatter_v2_extreme_secret_key"

# 您在 image_7049ef.png 中指定的最新 Firebase 即時資料庫網址
FIREBASE_URL = "https://caryl-17-default-rtdb.firebaseio.com"

@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('board'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        response = requests.get(f"{FIREBASE_URL}/users/{username}.json")
        user_data = response.json()
        
        if user_data and user_data.get('password') == password:
            session['user'] = username
            return redirect(url_for('board'))
        else:
            return render_template('login.html', error="帳號或密碼錯誤")
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        check_res = requests.get(f"{FIREBASE_URL}/users/{username}.json")
        if check_res.json() is not None:
            return render_template('register.html', error="此帳號已被註冊")
            
        requests.put(f"{FIREBASE_URL}/users/{username}.json", json={"password": password})
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/board')
def board():
    if 'user' not in session:
        return redirect(url_for('login'))
    # 為當前登入用戶生成一個帥氣的機器人大頭貼
    avatar_url = f"https://api.dicebear.com/7.x/bottts/svg?seed={session['user']}"
    return render_template('board.html', username=session['user'], user_avatar=avatar_url)

# --- 🚀 PWA Chatter 2.0 核心非同步 API 路由 ---

# 1. 取得所有留言（包含自動補全 5 種心情欄位與防呆時間機制）
@app.route('/api/messages', methods=['GET'])
def get_messages():
    try:
        response = requests.get(f"{FIREBASE_URL}/my_pwa_chat.json")
        messages_dict = response.json() or {}
        
        messages_list = []
        for key, val in messages_dict.items():
            if isinstance(val, dict):
                val['id'] = key
                # 【關鍵防錯】如果 Firebase 裡的舊留言缺少新版心情欄位，自動補 0，絕對不當機
                val['like'] = val.get('like', 0)
                val['love'] = val.get('love', 0)
                val['haha'] = val.get('haha', 0)
                val['wow'] = val.get('wow', 0)
                val['sad'] = val.get('sad', 0)
                
                # 【時間防錯】若舊留言沒時間戳記，給予預設值
                val['timestamp'] = val.get('timestamp', '2026-05-07T08:00:00.000+00:00')
                
                # 自動根據留言者帳號透過 Dicebear 生成專屬科技風頭像網址
                val['avatar'] = f"https://api.dicebear.com/7.x/bottts/svg?seed={val.get('username', 'guest')}"
                messages_list.append(val)
                
        # 依據時間戳記由新到舊排序動態牆
        messages_list.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        return jsonify(messages_list)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# 2. 新增貼文（自動附加精確的 ISO 8601 毫秒級時間戳記）
@app.route('/api/messages', methods=['POST'])
def add_message():
    if 'user' not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.get_json()
    content = data.get('content')
    if not content:
        return jsonify({"error": "Content is required"}), 400
        
    # 生成如 image_705113 完美的格式：2026-05-07T08:00:33.882+00:00
    now_iso = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + '+00:00'
    
    new_msg = {
        "username": session['user'],
        "content": content,
        "timestamp": now_iso,
        "like": 0, "love": 0, "haha": 0, "wow": 0, "sad": 0
    }
    requests.post(f"{FIREBASE_URL}/my_pwa_chat.json", json=new_msg)
    return jsonify({"success": True})

# 3. 心情表情按鈕點擊加總 API（支援 5 種心情：like, love, haha, wow, sad）
@app.route('/api/react/<msg_id>/<react_type>', methods=['POST'])
def react_message(msg_id, react_type):
    if 'user' not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    if react_type not in ['like', 'love', 'haha', 'wow', 'sad']:
        return jsonify({"error": "Invalid reaction type"}), 400
        
    res = requests.get(f"{FIREBASE_URL}/my_pwa_chat/${msg_id}.json")
    
    # 直接去對應的端點 patch 做計數更新
    res = requests.get(f"{FIREBASE_URL}/my_pwa_chat/{msg_id}.json")
    msg_data = res.json()
    
    if msg_data:
        current_count = msg_data.get(react_type, 0)
        requests.patch(f"{FIREBASE_URL}/my_pwa_chat/{msg_id}.json", json={react_type: current_count + 1})
        return jsonify({"success": True, "new_count": current_count + 1})
        
    return jsonify({"error": "Message not found"}), 404

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if 'user' not in session:
        return redirect(url_for('login'))
    username = session['user']
    if request.method == 'POST':
        new_password = request.form.get('new_password')
        if new_password:
            requests.put(f"{FIREBASE_URL}/users/{username}.json", json={"password": new_password})
            return render_template('settings.html', success="密碼修改成功！")
    return render_template('settings.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
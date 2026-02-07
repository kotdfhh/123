from flask import Flask, render_template, request, redirect, url_for, flash
import db, requests, os, time, datetime
from apscheduler.schedulers.background import BackgroundScheduler
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'hard_key'
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Создаем папку для загрузки фото, если нет
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

TOKEN = "8556773360:AAFv-5DzMWbkBZrd6KdTBTlIYyG9orT7R9g"
MAIN_CHAT_ID = -1003745163060
API_URL = f"https://api.telegram.org/bot{TOKEN}/"

@app.template_filter('datetime')
def format_datetime(value):
    return datetime.datetime.fromtimestamp(value).strftime('%H:%M:%S %d.%m.%y')

# --- ЛОГИКА АВТОМАТИЗАЦИИ ---
def auto_sender():
    """Функция, которая проверяет базу и делает рассылку"""
    with app.app_context(): # Нужен контекст, если используем app.config
        for m in db.get_auto_msgs():
            m_id, text, photo_path, interval, last_sent = m
            
            # Проверяем, пришло ли время (интервал в минутах * 60 сек)
            if time.time() - last_sent >= (interval * 60):
                try:
                    # Если есть фото — отправляем sendPhoto
                    if photo_path and os.path.exists(photo_path):
                        with open(photo_path, 'rb') as f:
                            requests.post(API_URL + "sendPhoto", 
                                data={'chat_id': MAIN_CHAT_ID, 'caption': text, 'parse_mode': 'HTML'},
                                files={'photo': f}
                            )
                    # Если фото нет — отправляем sendMessage
                    else:
                        requests.post(API_URL + "sendMessage", 
                            json={'chat_id': MAIN_CHAT_ID, 'text': text, 'parse_mode': 'HTML'}
                        )
                    
                    # Обновляем время последней отправки
                    db.update_last_sent(m_id)
                    print(f"Авто-сообщение ID {m_id} отправлено.")
                except Exception as e:
                    print(f"Ошибка авто-рассылки: {e}")

# Запуск планировщика (проверка каждые 30 секунд)
scheduler = BackgroundScheduler()
scheduler.add_job(auto_sender, 'interval', seconds=30)
scheduler.start()

# --- МАРШРУТЫ ---

@app.route('/')
def index(): 
    return render_template('index.html', logs=db.get_logs())

@app.route('/drivers')
def drivers(): 
    return render_template('drivers.html', drivers=db.get_drivers())

@app.route('/add_driver', methods=['POST'])
def add_driver():
    uid, name = request.form.get('user_id'), request.form.get('name')
    if uid and uid.isdigit(): 
        db.add_driver(int(uid), name)
        flash("Водитель добавлен!", "success")
    else:
        flash("Ошибка ID", "danger")
    return redirect(url_for('drivers'))

@app.route('/delete_driver/<int:uid>')
def delete_driver(uid):
    db.remove_driver(uid)
    flash("Водитель удален", "warning")
    return redirect(url_for('drivers'))

# Отправка мгновенного сообщения
@app.route('/send_now', methods=['GET', 'POST'])
def send_now():
    if request.method == 'POST':
        txt = request.form.get('msg')
        if txt:
            try:
                r = requests.post(API_URL + "sendMessage", json={
                    'chat_id': MAIN_CHAT_ID, 
                    'text': txt, 
                    'parse_mode': 'HTML'
                })
                if r.json().get('ok'):
                    flash("✅ Успешно отправлено!", "success")
                else:
                    flash(f"❌ Ошибка API: {r.json().get('description')}", "danger")
            except Exception as e:
                flash(f"Ошибка сети: {e}", "danger")
        else:
            flash("⚠️ Сообщение не может быть пустым", "warning")
    return render_template('send.html')

# Управление авто-рассылкой
@app.route('/auto_messages', methods=['GET', 'POST'])
def auto_messages():
    if request.method == 'POST':
        text = request.form.get('message')
        interval = request.form.get('interval')
        file = request.files.get('photo')
        
        if text and interval and interval.isdigit():
            photo_path = None
            # Сохранение фото
            if file and file.filename != '':
                filename = secure_filename(f"{int(time.time())}_{file.filename}")
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(save_path)
                photo_path = save_path
            
            db.add_auto_msg(text, photo_path, int(interval))
            flash("🔄 Авто-рассылка добавлена!", "success")
        else:
            flash("Заполните текст и интервал (число)", "danger")
            
    return render_template('auto.html', msgs=db.get_auto_msgs())

@app.route('/delete_auto/<int:mid>')
def delete_auto(mid):
    db.delete_auto_msg(mid)
    flash("Рассылка удалена", "info")
    return redirect(url_for('auto_messages'))

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)
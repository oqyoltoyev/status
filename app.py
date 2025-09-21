from flask import Flask, jsonify, request, render_template, redirect, url_for, session, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # For session management

def get_db():
    conn = sqlite3.connect('status.db')
    conn.row_factory = sqlite3.Row  # To return dict-like rows
    return conn

# Initialize DB without seeding data
def init_db():
    with get_db() as conn:
        c = conn.cursor()
        # Services table
        c.execute('''
            CREATE TABLE IF NOT EXISTS services (
                id TEXT PRIMARY KEY,
                name TEXT,
                sub TEXT,
                status TEXT,
                reason TEXT,
                start TEXT,
                end TEXT,
                version TEXT,
                technologies TEXT
            )
        ''')
        # History table
        c.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service TEXT,
                status TEXT,
                title TEXT,
                note TEXT,
                start TEXT,
                end TEXT
            )
        ''')
        # Reports table
        c.execute('''
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                phone TEXT,
                service TEXT,
                message TEXT,
                timestamp TEXT
            )
        ''')
        conn.commit()

        # Add technologies column if not exists
        try:
            c.execute("ALTER TABLE services ADD COLUMN technologies TEXT")
            conn.commit()
        except sqlite3.OperationalError:
            pass  # Column already exists

        # Seed default services if not present
        defaults = [
            ('site', 'pymovie.uz', 'Rasmiy sayt', 'working', 'Sayt barcha funksiyalar bilan barqaror ishlamoqda.', '2025-09-10 09:00', '', '1.1', 'HTML, CSS (Tailwind), JavaScript, Flask, SQLite'),
            ('bot', '@Pymoviebot', 'Telegram bot', 'updating', 'Bot yangi funksiyalar bilan yangilanmoqda.', '2025-09-20 10:00', '', '2.1', 'Python, Telegram Bot API, aiogram'),
            ('app', 'Mobile App', 'iOS / Android', 'pending', 'Mobil ilova ishlab chiqilmoqda va tez orada chiqariladi.', '2025-09-19 08:30', '', '—', 'Flutter, Dart, REST API')
        ]
        for d in defaults:
            c.execute('INSERT OR IGNORE INTO services VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', d)
        conn.commit()

init_db()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/<service>-status')
def service_status(service):
    if service not in ['web-site', 'telegram-bot', 'mobile-app']:
        return "Not found", 404
    with get_db() as conn:
        c = conn.cursor()
        if service == 'web-site':
            svc_id = 'site'
        elif service == 'telegram-bot':
            svc_id = 'bot'
        else:
            svc_id = 'app'
        c.execute('SELECT * FROM services WHERE id = ?', (svc_id,))
        row = c.fetchone()
        if row is None:
            return "Service not found", 404
        service_data = dict(row)
        service_data['technologies_list'] = service_data['technologies'].split(', ') if service_data['technologies'] else []
    return render_template('service_status.html', service=service_data)

@app.route('/api/services')
def get_services():
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT * FROM services')
        services = {row['id']: dict(row) for row in c.fetchall()}
    return jsonify(services)

@app.route('/api/history')
def get_history():
    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT * FROM history')
        history = [dict(row) for row in c.fetchall()]
    return jsonify(history)

@app.route('/api/report', methods=['POST'])
def add_report():
    data = request.json
    name = data.get('name')
    phone = data.get('phone')
    service = data.get('service')
    message = data.get('message')
    timestamp = datetime.now().isoformat()

    with get_db() as conn:
        c = conn.cursor()
        c.execute('INSERT INTO reports (name, phone, service, message, timestamp) VALUES (?, ?, ?, ?, ?)',
                  (name, phone, service, message, timestamp))
        conn.commit()
    return jsonify({'success': True})

# Dashboard routes
@app.route('/control', methods=['GET', 'POST'])
def control_login():
    if request.method == 'POST':
        password = request.form.get('password')
        if password == 'parolsiz@007':
            session['logged_in'] = True
            return redirect(url_for('dashboard'))
        else:
            flash('Parol xato!')
    return render_template('login.html')

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('control_login'))

    with get_db() as conn:
        c = conn.cursor()
        c.execute('SELECT * FROM services')
        services = [dict(row) for row in c.fetchall()]
        c.execute('SELECT * FROM history ORDER BY id DESC')
        history = [dict(row) for row in c.fetchall()]
        c.execute('SELECT * FROM reports ORDER BY id DESC')
        reports = [dict(row) for row in c.fetchall()]

    return render_template('control.html', services=services, history=history, reports=reports)

@app.route('/add_service', methods=['POST'])
def add_service():
    if not session.get('logged_in'):
        return redirect(url_for('control_login'))
    id = request.form['id']
    name = request.form['name']
    sub = request.form['sub']
    status = request.form['status']
    reason = request.form['reason']
    start = request.form['start']
    end = request.form['end']
    version = request.form['version']
    technologies = request.form['technologies']
    with get_db() as conn:
        c = conn.cursor()
        c.execute('INSERT OR REPLACE INTO services VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                  (id, name, sub, status, reason, start, end, version, technologies))
        conn.commit()
    return redirect(url_for('dashboard'))

@app.route('/delete_service/<id>')
def delete_service(id):
    if not session.get('logged_in'):
        return redirect(url_for('control_login'))
    with get_db() as conn:
        c = conn.cursor()
        c.execute('DELETE FROM services WHERE id = ?', (id,))
        conn.commit()
    return redirect(url_for('dashboard'))

@app.route('/add_history', methods=['POST'])
def add_history():
    if not session.get('logged_in'):
        return redirect(url_for('control_login'))
    service = request.form['service']
    status = request.form['status']
    title = request.form['title']
    note = request.form['note']
    start = request.form['start']
    end = request.form['end']
    with get_db() as conn:
        c = conn.cursor()
        c.execute('INSERT INTO history (service, status, title, note, start, end) VALUES (?, ?, ?, ?, ?, ?)',
                  (service, status, title, note, start, end))
        conn.commit()
    return redirect(url_for('dashboard'))

@app.route('/edit_history/<int:id>', methods=['POST'])
def edit_history(id):
    if not session.get('logged_in'):
        return redirect(url_for('control_login'))
    service = request.form['service']
    status = request.form['status']
    title = request.form['title']
    note = request.form['note']
    start = request.form['start']
    end = request.form['end']
    with get_db() as conn:
        c = conn.cursor()
        c.execute('UPDATE history SET service=?, status=?, title=?, note=?, start=?, end=? WHERE id=?',
                  (service, status, title, note, start, end, id))
        conn.commit()
    return redirect(url_for('dashboard'))

@app.route('/delete_history/<int:id>')
def delete_history(id):
    if not session.get('logged_in'):
        return redirect(url_for('control_login'))
    with get_db() as conn:
        c = conn.cursor()
        c.execute('DELETE FROM history WHERE id = ?', (id,))
        conn.commit()
    return redirect(url_for('dashboard'))

@app.route('/delete_report/<int:id>')
def delete_report(id):
    if not session.get('logged_in'):
        return redirect(url_for('control_login'))
    with get_db() as conn:
        c = conn.cursor()
        c.execute('DELETE FROM reports WHERE id = ?', (id,))
        conn.commit()
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('control_login'))

if __name__ == '__main__':
    app.run(debug=False, host="0.0.0.0", port=5050)

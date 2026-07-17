import os
import sqlite3
from flask import Flask, jsonify, request, render_template_string


DATABASE_NAME = os.environ.get('MEDICINE_DB', 'medicine_reminders.sqlite3')


def init_db(db_path):
    conn = sqlite3.connect(db_path)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            time TEXT NOT NULL,
            dosage TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


def create_app(db_path=DATABASE_NAME):
    app = Flask(__name__)
    init_db(db_path)

    @app.get('/')
    def index():
        return render_template_string('''
        <!doctype html>
        <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Medicine Reminder</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 2rem; background: #f5f7fb; color: #123; }
                .card { max-width: 720px; margin: auto; background: white; padding: 2rem; border-radius: 16px; box-shadow: 0 8px 24px rgba(0,0,0,0.08); }
                form { display: grid; gap: 0.8rem; }
                input, button { padding: 0.8rem; font-size: 1rem; border-radius: 8px; border: 1px solid #cbd5e1; }
                button { background: #2563eb; color: white; cursor: pointer; }
                ul { padding-left: 1rem; }
                .muted { color: #64748b; font-size: 0.95rem; }
            </style>
        </head>
        <body>
            <div class="card">
                <h1>Medicine Reminder</h1>
                <p class="muted">Add reminders for medicine intake, dosage, and time.</p>
                <form id="reminder-form">
                    <input id="name" placeholder="Medicine name" required>
                    <input id="time" type="time" required>
                    <input id="dosage" placeholder="Dosage" required>
                    <button type="submit">Save Reminder</button>
                </form>
                <h2>Upcoming reminders</h2>
                <ul id="reminders-list"></ul>
            </div>
            <script>
                async function loadReminders() {
                    const res = await fetch('/api/reminders');
                    const data = await res.json();
                    const list = document.getElementById('reminders-list');
                    list.innerHTML = '';
                    if (!data.length) {
                        list.innerHTML = '<li>No reminders yet.</li>';
                        return;
                    }
                    data.forEach(item => {
                        const li = document.createElement('li');
                        li.textContent = `${item.name} at ${item.time} — ${item.dosage}`;
                        list.appendChild(li);
                    });
                }

                document.getElementById('reminder-form').addEventListener('submit', async (event) => {
                    event.preventDefault();
                    const payload = {
                        name: document.getElementById('name').value,
                        time: document.getElementById('time').value,
                        dosage: document.getElementById('dosage').value,
                    };
                    const res = await fetch('/api/reminders', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(payload)
                    });
                    if (res.ok) {
                        document.getElementById('reminder-form').reset();
                        loadReminders();
                    }
                });

                loadReminders();
            </script>
        </body>
        </html>
        ''')

    @app.get('/api/reminders')
    def list_reminders():
        conn = sqlite3.connect(db_path)
        rows = conn.execute('SELECT id, name, time, dosage, created_at FROM reminders ORDER BY time').fetchall()
        conn.close()
        return jsonify([{
            'id': row[0],
            'name': row[1],
            'time': row[2],
            'dosage': row[3],
            'created_at': row[4],
        } for row in rows])

    @app.post('/api/reminders')
    def add_reminder():
        payload = request.get_json(silent=True) or {}
        name = (payload.get('name') or '').strip()
        time_value = (payload.get('time') or '').strip()
        dosage = (payload.get('dosage') or '').strip()

        if not name or not time_value or not dosage:
            return jsonify({'error': 'name, time, and dosage are required'}), 400

        conn = sqlite3.connect(db_path)
        cursor = conn.execute(
            'INSERT INTO reminders (name, time, dosage) VALUES (?, ?, ?)',
            (name, time_value, dosage)
        )
        conn.commit()
        reminder_id = cursor.lastrowid
        conn.close()

        return jsonify({'id': reminder_id, 'name': name, 'time': time_value, 'dosage': dosage}), 201

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)

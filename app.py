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
            frequency TEXT NOT NULL DEFAULT 'daily',
            days_of_week TEXT,
            notes TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor = conn.execute('PRAGMA table_info(reminders)')
    columns = [row[1] for row in cursor.fetchall()]
    if 'frequency' not in columns:
        conn.execute("ALTER TABLE reminders ADD COLUMN frequency TEXT NOT NULL DEFAULT 'daily'")
    if 'days_of_week' not in columns:
        conn.execute("ALTER TABLE reminders ADD COLUMN days_of_week TEXT")
    if 'notes' not in columns:
        conn.execute("ALTER TABLE reminders ADD COLUMN notes TEXT")
    if 'active' not in columns:
        conn.execute("ALTER TABLE reminders ADD COLUMN active INTEGER NOT NULL DEFAULT 1")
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
                body { font-family: Arial, sans-serif; margin: 0; background: linear-gradient(135deg, #eff6ff, #f8fafc); color: #0f172a; }
                .card { max-width: 760px; margin: 2rem auto; background: white; padding: 2rem; border-radius: 18px; box-shadow: 0 10px 35px rgba(15, 23, 42, 0.12); }
                form { display: grid; gap: 0.8rem; }
                input, button { padding: 0.8rem; font-size: 1rem; border-radius: 10px; border: 1px solid #cbd5e1; }
                button { background: #2563eb; color: white; cursor: pointer; border: none; }
                .secondary { background: #64748b; }
                ul { padding-left: 0; list-style: none; display: grid; gap: 0.7rem; }
                li { background: #f8fafc; padding: 0.9rem 1rem; border-radius: 10px; display: flex; justify-content: space-between; align-items: center; gap: 1rem; }
                .muted { color: #64748b; font-size: 0.95rem; }
                .actions button { padding: 0.45rem 0.7rem; margin-left: 0.4rem; font-size: 0.9rem; }
                .hidden { display: none; }
            </style>
        </head>
        <body>
            <div class="card">
                <h1>Medicine Reminder</h1>
                <p class="muted">Add reminders for medicine intake, dosage, and time. You can also update or remove them later.</p>
                <form id="reminder-form">
                    <input id="name" placeholder="Medicine name" required>
                    <input id="time" type="time" required>
                    <input id="dosage" placeholder="Dosage" required>
                    <select id="frequency">
                        <option value="daily">Daily</option>
                        <option value="every_other_day">Every other day</option>
                        <option value="weekly">Weekly</option>
                        <option value="custom">Custom</option>
                    </select>
                    <input id="days_of_week" placeholder="Days (e.g. Mon,Wed)">
                    <textarea id="notes" placeholder="Notes (optional)" rows="3"></textarea>
                    <label><input id="active" type="checkbox" checked> Active reminder</label>
                    <input id="reminder-id" class="hidden">
                    <div class="actions">
                        <button type="submit" id="submit-btn">Save Reminder</button>
                        <button type="button" class="secondary hidden" id="cancel-btn">Cancel</button>
                    </div>
                </form>
                <h2>Upcoming reminders</h2>
                <ul id="reminders-list"></ul>
            </div>
            <script>
                let editingId = null;

                async function loadReminders() {
                    const res = await fetch('/api/reminders');
                    const data = await res.json();
                    const list = document.getElementById('reminders-list');
                    list.innerHTML = '';
                    if (!data.length) {
                        list.innerHTML = '<li>No reminders yet.</li>';
                        return;
                    }
                    const escapeHtml = (value) => String(value ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
                    data.forEach(item => {
                        const li = document.createElement('li');
                        const daysLabel = item.days_of_week ? ` • ${escapeHtml(item.days_of_week)}` : '';
                        const noteLabel = item.notes ? `<div class="muted">${escapeHtml(item.notes)}</div>` : '';
                        li.innerHTML = `<div><strong>${escapeHtml(item.name)}</strong><br><span class="muted">${escapeHtml(item.time)} • ${escapeHtml(item.dosage)} • ${escapeHtml(item.frequency || 'daily')}${daysLabel}</span>${noteLabel}</div><div class="actions"><button onclick="editReminder(${item.id}, '${escapeHtml(item.name).replace(/'/g, "\\'")}', '${escapeHtml(item.time).replace(/'/g, "\\'")}', '${escapeHtml(item.dosage).replace(/'/g, "\\'")}', '${escapeHtml(item.frequency || 'daily').replace(/'/g, "\\'")}', '${escapeHtml(item.days_of_week || '').replace(/'/g, "\\'")}', '${escapeHtml(item.notes || '').replace(/'/g, "\\'")}', ${item.active})">Edit</button><button class="secondary" onclick="deleteReminder(${item.id})">Delete</button></div>`;
                        list.appendChild(li);
                    });
                }

                async function deleteReminder(id) {
                    const res = await fetch(`/api/reminders/${id}`, { method: 'DELETE' });
                    if (res.ok) {
                        loadReminders();
                    }
                }

                function editReminder(id, name, time, dosage, frequency, daysOfWeek, notes, active) {
                    editingId = id;
                    document.getElementById('reminder-id').value = id;
                    document.getElementById('name').value = name;
                    document.getElementById('time').value = time;
                    document.getElementById('dosage').value = dosage;
                    document.getElementById('frequency').value = frequency || 'daily';
                    document.getElementById('days_of_week').value = daysOfWeek || '';
                    document.getElementById('notes').value = notes || '';
                    document.getElementById('active').checked = active !== false;
                    document.getElementById('submit-btn').textContent = 'Update Reminder';
                    document.getElementById('cancel-btn').classList.remove('hidden');
                }

                function resetForm() {
                    document.getElementById('reminder-form').reset();
                    editingId = null;
                    document.getElementById('reminder-id').value = '';
                    document.getElementById('submit-btn').textContent = 'Save Reminder';
                    document.getElementById('cancel-btn').classList.add('hidden');
                }

                document.getElementById('cancel-btn').addEventListener('click', resetForm);

                document.getElementById('reminder-form').addEventListener('submit', async (event) => {
                    event.preventDefault();
                    const payload = {
                        name: document.getElementById('name').value,
                        time: document.getElementById('time').value,
                        dosage: document.getElementById('dosage').value,
                        frequency: document.getElementById('frequency').value,
                        days_of_week: document.getElementById('days_of_week').value,
                        notes: document.getElementById('notes').value,
                        active: document.getElementById('active').checked,
                    };
                    const id = document.getElementById('reminder-id').value;
                    const method = id ? 'PUT' : 'POST';
                    const url = id ? `/api/reminders/${id}` : '/api/reminders';
                    const res = await fetch(url, {
                        method,
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(payload)
                    });
                    if (res.ok) {
                        resetForm();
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
        rows = conn.execute('SELECT id, name, time, dosage, frequency, days_of_week, notes, active, created_at FROM reminders ORDER BY time').fetchall()
        conn.close()
        return jsonify([{
            'id': row[0],
            'name': row[1],
            'time': row[2],
            'dosage': row[3],
            'frequency': row[4] or 'daily',
            'days_of_week': row[5] or '',
            'notes': row[6] or '',
            'active': bool(row[7]),
            'created_at': row[8],
        } for row in rows])

    @app.post('/api/reminders')
    def add_reminder():
        payload = request.get_json(silent=True) or {}
        name = (payload.get('name') or '').strip()
        time_value = (payload.get('time') or '').strip()
        dosage = (payload.get('dosage') or '').strip()
        frequency = (payload.get('frequency') or 'daily').strip() or 'daily'
        days_value = payload.get('days_of_week', '')
        notes = (payload.get('notes') or '').strip()
        active = payload.get('active', True)

        if not name or not time_value or not dosage:
            return jsonify({'error': 'name, time, and dosage are required'}), 400

        if isinstance(days_value, list):
            days_value = ','.join([str(item).strip() for item in days_value if str(item).strip()])
        else:
            days_value = str(days_value or '').strip()

        if isinstance(active, str):
            active = active.lower() in {'1', 'true', 'yes', 'on'}
        elif not isinstance(active, bool):
            active = bool(active)

        conn = sqlite3.connect(db_path)
        cursor = conn.execute(
            'INSERT INTO reminders (name, time, dosage, frequency, days_of_week, notes, active) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (name, time_value, dosage, frequency, days_value, notes, int(active))
        )
        conn.commit()
        reminder_id = cursor.lastrowid
        conn.close()

        return jsonify({'id': reminder_id, 'name': name, 'time': time_value, 'dosage': dosage, 'frequency': frequency, 'days_of_week': days_value, 'notes': notes, 'active': bool(active)}), 201

    @app.put('/api/reminders/<int:reminder_id>')
    def update_reminder(reminder_id):
        payload = request.get_json(silent=True) or {}
        name = (payload.get('name') or '').strip()
        time_value = (payload.get('time') or '').strip()
        dosage = (payload.get('dosage') or '').strip()
        frequency = (payload.get('frequency') or 'daily').strip() or 'daily'
        days_value = payload.get('days_of_week', '')
        notes = (payload.get('notes') or '').strip()
        active = payload.get('active', True)

        if not name or not time_value or not dosage:
            return jsonify({'error': 'name, time, and dosage are required'}), 400

        if isinstance(days_value, list):
            days_value = ','.join([str(item).strip() for item in days_value if str(item).strip()])
        else:
            days_value = str(days_value or '').strip()

        if isinstance(active, str):
            active = active.lower() in {'1', 'true', 'yes', 'on'}
        elif not isinstance(active, bool):
            active = bool(active)

        conn = sqlite3.connect(db_path)
        cursor = conn.execute(
            'UPDATE reminders SET name = ?, time = ?, dosage = ?, frequency = ?, days_of_week = ?, notes = ?, active = ? WHERE id = ?',
            (name, time_value, dosage, frequency, days_value, notes, int(active), reminder_id)
        )
        conn.commit()
        conn.close()

        if cursor.rowcount == 0:
            return jsonify({'error': 'reminder not found'}), 404

        return jsonify({'id': reminder_id, 'name': name, 'time': time_value, 'dosage': dosage, 'frequency': frequency, 'days_of_week': days_value, 'notes': notes, 'active': bool(active)})

    @app.delete('/api/reminders/<int:reminder_id>')
    def delete_reminder(reminder_id):
        conn = sqlite3.connect(db_path)
        cursor = conn.execute('DELETE FROM reminders WHERE id = ?', (reminder_id,))
        conn.commit()
        conn.close()

        if cursor.rowcount == 0:
            return jsonify({'error': 'reminder not found'}), 404

        return jsonify({'message': 'reminder deleted'})

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)

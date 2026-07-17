import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app


class MedicineReminderAppTests(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix='.sqlite3')
        os.close(self.db_fd)
        self.app = create_app(self.db_path)
        self.client = self.app.test_client()

    def tearDown(self):
        os.unlink(self.db_path)

    def test_add_and_list_reminders(self):
        response = self.client.post('/api/reminders', json={
            'name': 'Paracetamol',
            'time': '08:00',
            'dosage': '1 tablet'
        })
        self.assertEqual(response.status_code, 201)

        data = response.get_json()
        self.assertEqual(data['name'], 'Paracetamol')
        self.assertEqual(data['time'], '08:00')

        list_response = self.client.get('/api/reminders')
        self.assertEqual(list_response.status_code, 200)
        items = list_response.get_json()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]['name'], 'Paracetamol')

    def test_create_flexible_reminder(self):
        response = self.client.post('/api/reminders', json={
            'name': 'Vitamin D',
            'time': '09:00',
            'dosage': '1 capsule',
            'frequency': 'weekly',
            'days_of_week': 'Mon,Wed',
            'notes': 'Take after breakfast',
            'active': True
        })
        self.assertEqual(response.status_code, 201)

        data = response.get_json()
        self.assertEqual(data['frequency'], 'weekly')
        self.assertEqual(data['days_of_week'], 'Mon,Wed')
        self.assertEqual(data['notes'], 'Take after breakfast')
        self.assertTrue(data['active'])

    def test_delete_reminder(self):
        created = self.client.post('/api/reminders', json={
            'name': 'Vitamin D',
            'time': '09:00',
            'dosage': '1 capsule'
        })
        reminder_id = created.get_json()['id']

        delete_response = self.client.delete(f'/api/reminders/{reminder_id}')
        self.assertEqual(delete_response.status_code, 200)

        list_response = self.client.get('/api/reminders')
        self.assertEqual(list_response.get_json(), [])

    def test_update_reminder(self):
        created = self.client.post('/api/reminders', json={
            'name': 'Insulin',
            'time': '19:30',
            'dosage': '10 units'
        })
        reminder_id = created.get_json()['id']

        update_response = self.client.put(f'/api/reminders/{reminder_id}', json={
            'name': 'Insulin',
            'time': '20:00',
            'dosage': '12 units'
        })
        self.assertEqual(update_response.status_code, 200)

        updated = update_response.get_json()
        self.assertEqual(updated['time'], '20:00')
        self.assertEqual(updated['dosage'], '12 units')


if __name__ == '__main__':
    unittest.main()

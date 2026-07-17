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


if __name__ == '__main__':
    unittest.main()

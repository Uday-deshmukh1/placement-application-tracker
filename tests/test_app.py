import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import app
import project

class ProjectTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = app.connect(Path(self.temp.name) / 'test.sqlite3')

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_unknown_action(self):
        with self.assertRaises(ValueError):
            project.action(self.db, {'action': 'unsupported'})

    def test_lifecycle(self):
        p = {'action': 'save', 'company': 'Example Labs', 'role': 'Developer', 'stage': 'Applied', 'follow_up': '2027-01-10', 'notes': 'SQL'}
        project.action(self.db, p)
        identifier = project.state(self.db)['applications'][0]['id']
        project.action(self.db, dict(p, id=identifier, stage='Interview'))
        self.assertEqual(project.state(self.db)['applications'][0]['stage'], 'Interview')
        project.action(self.db, {'action': 'delete', 'id': identifier})
        self.assertEqual(project.state(self.db)['applications'], [])

    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            project.action(self.db, {'action': 'save', 'company': 'X', 'role': 'Y', 'stage': 'Applied', 'follow_up': '2027-02-30'})
        self.assertEqual(project.state(self.db)['applications'], [])

    def test_invalid_stage(self):
        with self.assertRaises(ValueError):
            project.action(self.db, {'action': 'save', 'company': 'X', 'role': 'Y', 'stage': 'Unknown', 'follow_up': '2027-01-01'})

class HTTPTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = app.create_server(Path(self.temp.name) / 'http.sqlite3')
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def test_home_and_state(self):
        with urlopen(self.url) as response:
            self.assertIn(b'<!doctype html>', response.read())
            self.assertIn("frame-ancestors 'none'", response.headers['Content-Security-Policy'])
        with urlopen(self.url + '/api/state') as response:
            self.assertTrue(json.load(response)['token'])

    def test_external_origin_rejected(self):
        request = Request(self.url + '/api/state', headers={'Origin': 'https://example.com'})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)

    def test_mutation_requires_token(self):
        request = Request(self.url + '/api/action', data=b'{}', headers={'Content-Type': 'application/json'})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)

    def test_malformed_json_returns_400(self):
        with urlopen(self.url + '/api/state') as response:
            token = json.load(response)['token']
        request = Request(self.url + '/api/action', data=b'{bad', headers={'Content-Type': 'application/json', 'X-App-Token': token})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 400)
if __name__ == '__main__':
    unittest.main()

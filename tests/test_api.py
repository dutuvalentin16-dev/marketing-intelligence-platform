import unittest
from fastapi.testclient import TestClient
from marketing.api import app
class ApiTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.c=TestClient(app)
 def test_health(self):self.assertEqual(self.c.get('/health').json()['status'],'ok')
 def test_summary(self):self.assertEqual(self.c.get('/v1/summary').json()['meta']['mode'],'synthetic demo')
 def test_pagination(self):
  r=self.c.get('/v1/campaigns?channel=Paid%20search&month=2026-01&limit=5').json();self.assertEqual(r['total'],62);self.assertEqual(len(r['items']),5);self.assertTrue(all(x['channel']=='Paid search' for x in r['items']))
 def test_invalid_limit(self):self.assertEqual(self.c.get('/v1/campaigns?limit=999').status_code,422)
 def test_invalid_month(self):self.assertEqual(self.c.get('/v1/campaigns?month=2026-04').status_code,422)
 def test_experiment(self):self.assertEqual(len(self.c.get('/v1/experiment').json()['arms']),2)
 def test_read_only(self):self.assertEqual(self.c.post('/v1/campaigns',json={}).status_code,405)

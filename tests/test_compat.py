import copy
import json
import unittest
from pathlib import Path

from tools.compat import compatible


class Compatibility(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(Path('profiles/fullstack/contracts/openapi.json').read_text())
        self.changed = copy.deepcopy(self.doc)

    def test_deleted_endpoint(self):
        self.changed['paths'].clear()
        self.assertIn('GET /api/status', compatible(self.doc,self.changed))

    def test_response(self):
        schema = self.changed['paths']['/api/status']['get']['responses']['200']['content']['application/json']['schema']
        schema['properties']['database']['type'] = 'integer'
        self.assertTrue(compatible(self.doc,self.changed))

    def test_addition(self):
        self.changed['paths']['/new'] = {}
        self.assertEqual(compatible(self.doc,self.changed),[])

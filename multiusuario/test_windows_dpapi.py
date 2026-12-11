"""Comprobaciones Windows de DPAPI; exclusivamente datos de prueba."""
import os
import unittest
from windows_bootstrap import dpapi
@unittest.skipUnless(os.name=="nt","Requiere Windows")
class DPAPITests(unittest.TestCase):
    def test_roundtrip(self):
        value=b"synthetic-orienta-test"
        blob=dpapi(value)
        self.assertNotEqual(blob,value)
        self.assertEqual(dpapi(blob,True),value)
        self.assertNotEqual(dpapi(value),blob)
    def test_reject_modified(self):
        blob=bytearray(dpapi(b"synthetic"))
        blob[-1]^=1
        with self.assertRaises(OSError):
            dpapi(bytes(blob),True)

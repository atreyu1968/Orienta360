import unittest
from unittest.mock import MagicMock
from sesion_segura import IdleDeadline,SessionGuard

class SessionTests(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.clock=lambda:self.now
    def test_deadline_and_reset(self):
        d=IdleDeadline(5,self.clock)
        self.now=4;self.assertTrue(d.touch())
        self.now=8;self.assertFalse(d.expired())
        self.now=9;self.assertTrue(d.expired())
    def test_expired_cannot_revive(self):
        d=IdleDeadline(5,self.clock)
        self.now=5;self.assertFalse(d.touch())
        self.now=6;self.assertTrue(d.expired())
    def test_manual_close(self):
        d=IdleDeadline(5,self.clock)
        d.close()
        self.assertFalse(d.touch())
    def test_invalid_interval(self):
        for seconds in (0,-1,301,float("nan"),float("inf")):
            with self.assertRaises(ValueError):IdleDeadline(seconds,self.clock)
    def test_revoke_before_window_destroy(self):
        window=MagicMock()
        order=[]
        window.destroy.side_effect=lambda:order.append("destroy")
        g=SessionGuard(window,5,lambda:order.append("revoke"),self.clock)
        self.now=5
        g.check()
        self.assertEqual(order,["revoke","destroy"])
        g.close()
        self.assertEqual(order,["revoke","destroy"])
    def test_no_motion_activity_binding(self):
        window=MagicMock()
        g=SessionGuard(window,5,clock=self.clock)
        self.assertEqual(set(g.bindings),{"<KeyPress>","<ButtonPress>","<MouseWheel>"})
        g.close()
    def test_ensure_denies_after_expiration(self):
        g=SessionGuard(MagicMock(),5,clock=self.clock)
        self.now=6
        with self.assertRaises(PermissionError):g.ensure()
        self.assertTrue(g.disposed)
if __name__=="__main__":unittest.main()

import unittest
import sqlite3
from unittest.mock import patch
from autenticacion import (install,bootstrap,authenticate,require,logout,users,
    add_user,set_active,change_password,Session,ITERATIONS)

PASSWORD="Frase ficticia de prueba 2026"
OTHER="Otra frase ficticia 2027"

class AuthTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA foreign_keys=ON")
        install(self.db)
        self.admin_id=bootstrap(self.db,"demo.admin",PASSWORD)
    def admin(self):
        return authenticate(self.db,"DEMO.ADMIN",PASSWORD)
    def test_bootstrap_once(self):
        with self.assertRaises(ValueError):
            bootstrap(self.db,"otro.admin",OTHER)
    def test_credentials_not_plain(self):
        salt,digest,rounds=self.db.execute("SELECT salt,digest,iterations FROM usuarios_demo").fetchone()
        self.assertEqual(len(salt),32)
        self.assertEqual(len(digest),32)
        self.assertEqual(rounds,ITERATIONS)
        self.assertNotEqual(digest,PASSWORD.encode())
    def test_login_logout(self):
        session=self.admin()
        require(self.db,session,True)
        logout(self.db,session)
        with self.assertRaises(PermissionError):
            require(self.db,session)
    def test_wrong_and_unknown(self):
        self.assertIsNone(authenticate(self.db,"demo.admin","incorrecta"))
        self.assertIsNone(authenticate(self.db,"desconocido",PASSWORD))
        self.assertEqual(self.db.execute("SELECT count(*) FROM auth_eventos_demo WHERE evento='ACCESO_RECHAZADO'").fetchone()[0],2)
    def test_lockout(self):
        with patch("autenticacion.time.time",return_value=1000):
            for _ in range(5):
                self.assertIsNone(authenticate(self.db,"demo.admin","incorrecta"))
            self.assertIsNone(self.admin())
        with patch("autenticacion.time.time",return_value=1301):
            self.assertIsNotNone(self.admin())
    def test_manage_requires_admin(self):
        admin=self.admin()
        uid=add_user(self.db,admin,"demo.orientador",OTHER,"orientador")
        orient=authenticate(self.db,"demo.orientador",OTHER)
        self.assertEqual(orient.user_id,uid)
        require(self.db,orient)
        with self.assertRaises(PermissionError):
            users(self.db,orient)
        with self.assertRaises(PermissionError):
            add_user(self.db,orient,"demo.otro",OTHER,"administrador")
        with self.assertRaises(PermissionError):
            require(self.db,admin)
    def test_disable_and_activate(self):
        admin=self.admin()
        uid=add_user(self.db,admin,"demo.orientador",OTHER,"orientador")
        set_active(self.db,admin,uid,False)
        self.assertIsNone(authenticate(self.db,"demo.orientador",OTHER))
        set_active(self.db,admin,uid,True)
        self.assertIsNotNone(authenticate(self.db,"demo.orientador",OTHER))
    def test_cannot_disable_self(self):
        admin=self.admin()
        with self.assertRaises(ValueError):
            set_active(self.db,admin,self.admin_id,False)
    def test_password_change(self):
        admin=self.admin()
        with self.assertRaises(PermissionError):
            change_password(self.db,admin,"incorrecta",OTHER)
        change_password(self.db,admin,PASSWORD,OTHER)
        logout(self.db,admin)
        self.assertIsNone(self.admin())
        self.assertIsNotNone(authenticate(self.db,"demo.admin",OTHER))
    def test_forged_session(self):
        admin=self.admin()
        with self.assertRaises(PermissionError):
            require(self.db,Session(admin.user_id,admin.login,admin.role,"inventado"))
    def test_password_minimum(self):
        admin=self.admin()
        with self.assertRaises(ValueError):
            add_user(self.db,admin,"demo.otro","corta","orientador")
    def test_distinct_salts(self):
        admin=self.admin()
        add_user(self.db,admin,"demo.otro",PASSWORD,"orientador")
        rows=self.db.execute("SELECT salt,digest FROM usuarios_demo ORDER BY id").fetchall()
        self.assertNotEqual(rows[0][0],rows[1][0])
        self.assertNotEqual(rows[0][1],rows[1][1])

if __name__=="__main__":
    unittest.main()

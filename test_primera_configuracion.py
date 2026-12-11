"""First-use checks; no real user data."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch,MagicMock
from lanzador import path_state,run_action,Cancelled
from secure_demo import open_checked
from autenticacion import authenticate,require,logout

SECRET="Frase de almacén ficticia 2026"
INDIVIDUAL="Frase individual ficticia 2026"

class FirstUseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"demo"/"orienta-demo.db"
    def test_missing_and_existing(self):
        self.assertEqual(path_state(str(self.path)),"missing")
        self.path.parent.mkdir()
        self.path.write_bytes(b"ficticio")
        self.assertEqual(path_state(str(self.path)),"existing")
    def test_invalid_path(self):
        for p in (""," ","fichero.txt",str(Path(self.tmp.name))):
            self.assertEqual(path_state(p),"invalid")
        self.path.mkdir(parents=True)
        self.assertEqual(path_state(str(self.path)),"invalid")
    def test_missing_open_no_password_prompt(self):
        with patch("lanzador.ask") as ask:
            with self.assertRaises(ValueError):run_action(MagicMock(),"abrir",self.path)
            ask.assert_not_called()
        self.assertFalse(self.path.exists())
    def test_existing_create_does_not_overwrite(self):
        self.path.parent.mkdir()
        self.path.write_bytes(b"ORIGINAL")
        with patch("lanzador.repeated") as ask:
            with self.assertRaises(ValueError):run_action(MagicMock(),"crear",self.path)
            ask.assert_not_called()
        self.assertEqual(self.path.read_bytes(),b"ORIGINAL")
    def test_create_and_authenticate(self):
        with patch("lanzador.repeated",side_effect=[SECRET,INDIVIDUAL]),patch("lanzador.ask",return_value="demo.admin"),patch("lanzador.messagebox.showinfo"):
            run_action(MagicMock(),"crear",self.path)
        self.assertEqual(path_state(str(self.path)),"existing")
        self.assertFalse(self.path.with_name(self.path.name+".lock").exists())
        db=open_checked(self.path,SECRET)
        try:
            session=authenticate(db,"demo.admin",INDIVIDUAL)
            self.assertIsNotNone(session)
            require(db,session,True)
            logout(db,session)
        finally:db.close()
    def test_cancel_does_not_create(self):
        with patch("lanzador.repeated",side_effect=Cancelled):
            with self.assertRaises(Cancelled):run_action(MagicMock(),"crear",self.path)
        self.assertFalse(self.path.exists())
if __name__=="__main__":unittest.main()

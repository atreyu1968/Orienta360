import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import exportacion_segura as ex

class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env=patch.dict(os.environ,{"LOCALAPPDATA":self.tmp.name})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.root=ex.export_root()
    def test_formats_and_neutral_names(self):
        for fmt in ("pdf","docx","odt"):
            p=self.root/ex.default_name(fmt)
            self.assertRegex(p.name,r"^DEMO-[a-f0-9]{16}\."+fmt+"$")
            self.assertEqual(ex.write_export(p,fmt,b"FICTICIO"),p)
            self.assertEqual(p.read_bytes(),b"FICTICIO")
    def test_external_destination(self):
        p=Path(self.tmp.name)/ex.default_name("pdf")
        with self.assertRaises(ValueError):ex.write_export(p,"pdf",b"FICTICIO")
        self.assertFalse(p.exists())
    def test_no_subdirectories(self):
        d=self.root/"otra";d.mkdir()
        with self.assertRaises(ValueError):ex.destination(d/ex.default_name("pdf"),"pdf")
    def test_no_personal_names_or_ads(self):
        for n in ("FICTICIO-UNO.pdf","DEMO-Z00Z00001Z.pdf","DEMO-0123456789abcdef.pdf:stream","DEMO-0123456789abcdef.docx"):
            with self.assertRaises(ValueError):ex.destination(self.root/n,"pdf")
    def test_existing_file_intact(self):
        p=self.root/ex.default_name("pdf")
        p.write_bytes(b"ORIGINAL")
        with self.assertRaises(FileExistsError):ex.write_export(p,"pdf",b"REEMPLAZO")
        self.assertEqual(p.read_bytes(),b"ORIGINAL")
    def test_empty_and_unknown_format(self):
        p=self.root/ex.default_name("pdf")
        with self.assertRaises(ValueError):ex.write_export(p,"pdf",b"")
        self.assertFalse(p.exists())
        with self.assertRaises(ValueError):ex.default_name("exe")
    def test_relative_and_traversal(self):
        for p in (Path(ex.default_name("pdf")),self.root/".."/"exportaciones-demo"/ex.default_name("pdf")):
            with self.assertRaises(ValueError):ex.destination(p,"pdf")
    def test_reparse_point_rejected(self):
        original=Path.lstat
        from types import SimpleNamespace
        def fake(p):
            if p==self.root:return SimpleNamespace(st_mode=0o040000,st_file_attributes=0x400)
            return original(p)
        with patch.object(Path,"lstat",fake):
            with self.assertRaises(ValueError):ex.destination(self.root/ex.default_name("pdf"),"pdf")
    def test_failed_flush_removes_partial(self):
        p=self.root/ex.default_name("pdf")
        with patch("exportacion_segura.os.fsync",side_effect=OSError("simulado")):
            with self.assertRaises(OSError):ex.write_export(p,"pdf",b"FICTICIO")
        self.assertFalse(p.exists())
    def test_fixed_drive_policy(self):
        with patch("exportacion_segura._fixed_drive",side_effect=ValueError("Unidad no autorizada")):
            with self.assertRaises(ValueError):ex.export_root()
if __name__=="__main__":unittest.main()

import unittest
from navegacion import ordered_pages,go_to,AGENDA_DESTINATIONS
from academic_admin_ui import multiline_field

class FakeTabs:
    def __init__(self):
        self.items={"a":("Inicio y agenda","normal"),"b":("Protocolos reservados","disabled"),"c":("Tutoría y coordinación","normal")}
        self.current="a"
    def tabs(self): return list(self.items)
    def tab(self,i,key): return self.items[i][0 if key=="text" else 1]
    def select(self,i): self.current=i

class NavigationTests(unittest.TestCase):
    def test_order_and_labels(self):
        self.assertEqual(ordered_pages([("b","Cursos y alumnado (demo)"),("a","Inicio y agenda"),("c","Currículo FP")]),
          [("a","Inicio y agenda"),("b","Alumnado y expedientes"),("c","Currículo FP · consulta")])
    def test_no_unmounted_pages(self):
        self.assertEqual(ordered_pages([("a","Auditoría técnica"),("b","Configuración")]),
          [("b","Configuración"),("a","Auditoría técnica")])
    def test_unknown_title_retained(self):
        self.assertEqual(ordered_pages([("x","Nueva página")]),[("x","Nueva página")])
    def test_go_to(self):
        n=FakeTabs()
        self.assertTrue(go_to(n,"Tutoría y coordinación"))
        self.assertEqual(n.current,"c")
    def test_missing_or_disabled_page(self):
        n=FakeTabs()
        self.assertFalse(go_to(n,"Censo NEAE"))
        self.assertFalse(go_to(n,"Protocolos reservados"))
        self.assertEqual(n.current,"a")
    def test_agenda_destinations(self):
        self.assertEqual(AGENDA_DESTINATIONS["Revisión reservada"],"Protocolos reservados")
        self.assertEqual(AGENDA_DESTINATIONS["Revisión coordinación"],"Tutoría y coordinación")
    def test_multiline_fields(self):
        for label in ("Objetivo","Nota ficticia","Acuerdos / próximos pasos","Fundamento del plazo"):
            self.assertTrue(multiline_field(label,None))
        for label in ("Fecha AAAA-MM-DD","Referencia DEMO-","Responsable","Alumno"):
            self.assertFalse(multiline_field(label,None))
        self.assertFalse(multiline_field("Motivo",["Opción"]))

if __name__=="__main__":
    unittest.main()

"""Correspondencia explícita de matrices IX.C e IX.D (curso 2026-2027).
Preparación estructurada de selecciones manuales. No interpreta evaluaciones,
no deduce equivalencias ni escribe un PDF. Coordenadas de cotejo en 893x1263 px.
"""
SOURCE_SHA="8b6e84a17d5691ea9f9c5eb294dcc9f623e5d0ede70dfe79a4f64c26a053d26a"
PRIMARY=tuple(f"{n}.º Primaria" for n in range(1,7))
ESO=tuple(f"{n}.º ESO" for n in range(1,5))
PDC=("1.º ESO","2.º ESO","1.º PDC","2.º PDC")
COMP=("CCL","CP","STEM","CD","CPSAA","CC","CE","CCEC")
# Se conserva la separación entre las columnas de cada tabla original.
TABLES={
 "IX.C-PRI":{"variant":"IX.C","page":4,"labels":(
     "Conocimiento del Medio Natural, Social y Cultural","Educación Artística","Educación en Valores Cívicos y Éticos",
     "Educación Física","Lengua Castellana y Literatura","Lengua Extranjera","Matemáticas",
     "Educación Emocional y para la Creatividad","Segunda Lengua Extranjera"),
     "levels":PRIMARY,"x":(258,329,386,447,503,561,623,685,748,810),
     "y":(630,654,678,702,726,750,774)},
 "IX.C-ESO":{"variant":"IX.C","page":4,"labels":(
     "Biología y Geología","Educación Física","Física y Química","Educación Plástica, Visual y Audiovisual",
     "Geografía e Historia","Lengua Castellana y Literatura","Matemáticas","Música","Lengua Extranjera",
     "Tecnología y Digitalización / Tecnología","Educación en Valores Cívicos y Éticos","Segunda Lengua Extranjera",
     "Historia y Geografía de Canarias","Trabajo monográfico"),
     "levels":ESO,"x":(205,252,289,331,379,421,461,505,539,578,625,674,709,774,807),
     "y":(922,946,970,994,1018)},
 "IX.C-COMP":{"variant":"IX.C","page":5,"labels":COMP,
     "levels":PRIMARY+ESO,"x":(229,303,375,451,521,592,662,739,810),
     "y":(427,451,475,498,522,546,570,594,618,642,666)},
 "IX.D-MAT":{"variant":"IX.D","page":6,"labels":(
     "Ámbito Lingüístico y Social","Ámbito Práctico","Ámbito Científico y Tecnológico","Educación Física",
     "Educación Plástica, Visual y Audiovisual","Lengua Extranjera","Música / Cultura y ciudadanía digital",
     "Expresión artística / Formación y Orientación Personal y Profesional / Música","Trabajo Monográfico","Economía"),
     "levels":PDC,"x":(217,272,312,361,414,520,574,628,690,754,814),
     "y":(785,832,860,920,1029)},
 "IX.D-COMP":{"variant":"IX.D","page":7,"labels":COMP,
     "levels":PDC,"x":(237,309,380,453,522,591,660,737,807),
     "y":(591,629,666,704,741)}
}
# Hay texto impreso dentro de dos celdas IX.D; no colocar una cruz centrada allí.
# Estos casos quedan pendientes de un cotejo específico del espacio disponible.
SPECIAL={("IX.D-MAT",6,"1.º PDC"),("IX.D-MAT",7,"2.º PDC")}
def check_geometry():
    for table in TABLES.values():
        for axis,count in (("x",len(table["labels"])),("y",len(table["levels"]))):
            edges=table[axis]
            if len(edges)!=count+1 or any(b<=a for a,b in zip(edges,edges[1:])):
                raise ValueError("Geometría de matriz incompatible.")
    return True
def prepare(variant,selections):
    """Cada selección: tabla, columna (índice de catálogo), nivel explícito.
    Sin valorar/ausente = sin marca. Rechaza duplicados y mezclas de variantes.
    No certifica que una materia se imparta en ese curso; exige valoración humana.
    """
    if variant not in ("IX.C","IX.D") or not isinstance(selections,(list,tuple)):
        raise ValueError("Variante o selección no admitida.")
    check_geometry()
    seen=set()
    result=[]
    for item in selections:
        if type(item) is not dict or set(item)!={"tabla","columna","nivel"}:
            raise ValueError("Selección incompatible.")
        key,col,level=item["tabla"],item["columna"],item["nivel"]
        table=TABLES.get(key) if isinstance(key,str) else None
        if not table or table["variant"]!=variant or type(col) is not int or not 0<=col<len(table["labels"]):
            raise ValueError("Tabla o columna no compatible.")
        if (key,col) in seen:raise ValueError("Una sola valoración por columna de cada tabla.")
        seen.add((key,col))
        if level=="Sin valorar":continue
        if level not in table["levels"]:raise ValueError("Seleccione un curso de la tabla, no una calificación.")
        row=table["levels"].index(level)
        x1,x2=table["x"][col:col+2]
        y1,y2=table["y"][row:row+2]
        result.append({"tabla":key,"columna":col,"materia":table["labels"][col],"nivel":level,
          "pagina":table["page"],"celda":[x1,y1,x2,y2],
          "revision_posicion":(key,col,level) in SPECIAL})
    return result

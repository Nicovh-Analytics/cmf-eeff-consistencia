"""03k: tipo de fondo desde la Nota 1."""
import importlib

import pandas as pd

m = importlib.import_module("extraccion.03k_tipo_fondo")


def test_tipo_de_la_nota_1():
    paginas = ["ESTADO DE SITUACION FINANCIERA ... fondo mutuo mixto en el titulo de otra cosa",
               "NOTAS A LOS ESTADOS FINANCIEROS\nNOTA 1 INFORMACION GENERAL\nEl Fondo Mutuo Renta Local UF es un "
               "Fondo Mutuo de Inversión en Instrumentos de Deuda de Mediano y\nLargo Plazo Nacional, domiciliado en Chile"]
    assert m.tipo_de_texto(paginas)[0] == 3
    assert m.tipo_de_texto(["Nota 1. El fondo es un fondo mutuo de inversion en instrumentos de deuda de corto plazo "
                            "con duración menor o igual a 90 días"])[0] == 1
    assert m.tipo_de_texto(["fondo mutuo de libre inversión extranjero - derivados"])[0] == 6
    assert m.tipo_de_texto(["serie para inversionistas calificados; estrategia mixta"])[0] is None


def test_completar_con_anio_vecino():
    d = pd.DataFrame([dict(rut="X", anio=2020, tipo=3, fuente="nota", glosa=""),
                      dict(rut="X", anio=2021, tipo=None, fuente="", glosa="")])
    c = m.completar(d)
    assert c.loc[c["anio"] == 2021, ["tipo", "fuente"]].values.tolist() == [[3, "vecino"]]


def test_gana_la_frase_de_clasificacion():
    # la Nota 1 cita la normativa con otro tipo antes de decir el suyo
    t = ["NOTA 1 INFORMACION GENERAL. Conforme a la Circular, que excluye a los fondos mutuos estructurados, "
         "el Fondo es un fondo mutuo de inversion en instrumentos de deuda de corto plazo con duracion menor o "
         "igual a 90 dias."]
    assert m.tipo_de_texto(t)[0] == 1


def test_estructurado_del_indice_de_notas_no_cuenta():
    t = ["NOTAS A LOS ESTADOS FINANCIEROS ... (1) Informacion general ... (21) Garantia fondos mutuos "
         "estructurados .......... 43"]
    assert m.tipo_de_texto(t)[0] is None
    t2 = ["Nota 1 Informacion general. El Fondo es un fondo mutuo estructurado garantizado"]
    assert m.tipo_de_texto(t2)[0] == 7

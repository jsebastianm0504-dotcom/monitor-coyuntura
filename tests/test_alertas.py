"""Pruebas de las alertas de robustez y de los avisos por GitHub."""

import pandas as pd
import pytest

from pipeline import alertas as al
from pipeline import notificar as no
from pipeline import validar as v

HOY = pd.Timestamp("2026-12-21")
RECETAS = {
    "men": {"id": "men", "frecuencia": "mensual"},
    "dia": {"id": "dia", "frecuencia": "diaria"},
    "anu": {"id": "anu", "frecuencia": "anual"},
    "man": {
        "id": "man",
        "frecuencia": "mensual",
        "parametros": {"plantilla": "data/manual/man.csv"},
    },
}


def estado(**filas) -> pd.DataFrame:
    base = {"estado_receta": "verificado", "resultado": "ok", "ultimo_dato": HOY,
            "ultimo_error": "", "avisos": "", "fallos_seguidos": 0}  # fmt: skip
    return pd.DataFrame([{**base, "receta": r, **f} for r, f in filas.items()])


def tipos(lista) -> set[str]:
    return {a.clave for a in lista}


@pytest.mark.parametrize(
    ("texto", "dias"),
    [("~45 días", 45), ("~1 mes", 30), ("~6 a 9 meses", 270), ("1 día", 1), ("Mismo día", 0),
     ("~2 semanas", 14), ("~1 año", 365), ("Verificar", None), (None, None)],
)  # fmt: skip
def test_rezago_en_dias(texto, dias):
    assert al.rezago_en_dias(texto) == dias


def test_limite_de_vigencia():
    assert al.limite_de_vigencia("mensual", 30) == 62 + 30 + 30 + 15
    assert al.limite_de_vigencia("eventual", 30) is None
    assert al.limite_de_vigencia("mensual", None) == 62 + 45 + 30 + 22


def test_fuente_caida_y_fallo_aislado():
    lista = al.calcular(
        estado(men={"resultado": "error_conserva", "fallos_seguidos": 3, "ultimo_error": "502"},
               dia={"resultado": "error_conserva", "fallos_seguidos": 1}),
        RECETAS, {}, HOY,
    )  # fmt: skip
    por_clave = {a.clave: a for a in lista}
    assert por_clave["fuente_caida:men"].severidad == "alta"
    assert "502" in por_clave["fuente_caida:men"].mensaje
    assert por_clave["fallo_reciente:dia"].severidad == "baja"


def test_proceso_completo_falla():
    lista = al.calcular(
        estado(men={"resultado": "error_conserva"}, dia={"resultado": "error_sin_datos"},
               anu={}),
        RECETAS, {}, HOY,
    )  # fmt: skip
    assert "proceso:todas" in tipos(lista) and "sin_datos:dia" in tipos(lista)


def test_serie_desactualizada():
    viejo = estado(men={"ultimo_dato": pd.Timestamp("2026-06-01")})
    assert "desactualizada:men" in tipos(al.calcular(viejo, RECETAS, {"men": 30}, HOY))
    reciente = estado(men={"ultimo_dato": pd.Timestamp("2026-10-01")})
    assert "desactualizada:men" not in tipos(al.calcular(reciente, RECETAS, {"men": 30}, HOY))
    diaria = estado(dia={"ultimo_dato": pd.Timestamp("2026-11-01")})
    assert "desactualizada:dia" in tipos(al.calcular(diaria, RECETAS, {"dia": 1}, HOY))


def test_avisos_del_estado_y_manual_vacia():
    avisos = "salto: 2 saltos de más de 4 d.e. (x/00 2026-05-01); 7 en toda la historia; " \
             "cambio_de_base: 90% de los datos cambió"  # fmt: skip
    lista = al.calcular(
        estado(men={"avisos": avisos}, man={"estado_receta": "manual", "resultado": "manual_vacia",
                                            "ultimo_dato": pd.NaT}),
        RECETAS, {}, HOY,
    )  # fmt: skip
    por_clave = {a.clave: a for a in lista}
    assert por_clave["salto:men"].severidad == "media"
    assert "7 en toda la historia" in por_clave["salto:men"].mensaje
    assert por_clave["cambio_de_base:men"].severidad == "alta"
    assert por_clave["manual_vacia:man"].severidad == "baja"
    assert lista[0].severidad == "alta"  # ordenadas por severidad


def test_fecha_desde_se_conserva_y_nuevas():
    lista = [al.Alerta("salto", "media", "men", "x"), al.Alerta("salto", "media", "dia", "y")]
    anteriores = pd.DataFrame(
        {"clave": ["salto:men"], "desde": [pd.Timestamp("2026-12-01")]}
    ).reindex(columns=al.COLUMNAS)
    tabla = al.con_fechas(lista, anteriores, HOY).set_index("clave")
    assert tabla.loc["salto:men", "desde"] == pd.Timestamp("2026-12-01")
    assert tabla.loc["salto:dia", "desde"] == HOY
    assert list(al.nuevas(tabla.reset_index(), HOY)["clave"]) == ["salto:dia"]


# --- Validaciones nuevas contra la historia guardada ---


def serie(valores, inicio="2020-01-01"):
    fechas = pd.date_range(inicio, periods=len(valores), freq="MS")
    return pd.DataFrame({"fecha": fechas, "id": "x", "territorio": "00", "valor": valores,
                         "unidad": "u", "fuente": "f", "fecha_descarga": HOY})  # fmt: skip


RECETA = {"id": "x", "frecuencia": "mensual"}


def test_perdio_filas_es_error():
    hallazgos = v.revisar_historia(serie([100.0] * 10), RECETA, serie([100.0] * 20))
    assert [h.tipo for h in hallazgos] == ["perdio_filas"]
    assert hallazgos[0].severidad == "error"


def test_cambio_de_base():
    hallazgos = v.revisar_historia(serie([1000.0] * 24), RECETA, serie([100.0] * 24))
    assert [h.tipo for h in hallazgos] == ["cambio_de_base"]


def test_revision_de_datos_viejos():
    antes = serie([100.0] * 36)
    nuevo = antes.copy()
    nuevo.loc[3, "valor"] = 110.0  # abril de 2020, hace más de un año
    nuevo.loc[34, "valor"] = 150.0  # reciente: no cuenta como revisión
    hallazgos = v.revisar_historia(nuevo, RECETA, antes)
    assert [h.tipo for h in hallazgos] == ["revision"]
    assert "2020-04-01, de 100 a 110" in hallazgos[0].detalle


def test_revision_ignora_conteos_pequenos_y_cambios_minimos():
    antes = serie([5.0] * 36)
    nuevo = antes.copy()
    nuevo.loc[3, "valor"] = 7.0
    assert v.revisar_historia(nuevo, RECETA, antes) == []
    antes = serie([100.0] * 36)
    nuevo = antes.copy()
    nuevo.loc[3, "valor"] = 101.0
    assert v.revisar_historia(nuevo, RECETA, antes) == []


# --- Avisos por GitHub (con un cliente falso) ---


class GitHubFalso:
    def __init__(self, abiertos=None):
        self.abiertos = abiertos or {}
        self.llamadas = []

    def buscar_abierto(self, titulo):
        return self.abiertos.get(titulo)

    def crear(self, titulo, cuerpo):
        self.llamadas.append(("crear", titulo))
        self.abiertos[titulo] = {"number": 7}
        return {"number": 7}

    def editar(self, numero, **campos):
        self.llamadas.append(("editar", tuple(campos)))

    def comentar(self, numero, texto):
        self.llamadas.append(("comentar", texto[:20]))


def tabla(*filas):
    return pd.DataFrame(
        [{"clave": f"{t}:{r}", "tipo": t, "severidad": s, "receta": r, "mensaje": "m", "desde": d}
         for t, s, r, d in filas], columns=al.COLUMNAS,
    )  # fmt: skip


def test_crea_el_issue_con_alertas_nuevas():
    github = GitHubFalso()
    assert no.sincronizar_alertas(github, tabla(("salto", "media", "x", HOY)), HOY) == "creado"
    assert github.llamadas == [("crear", no.TITULO_ALERTAS)]


def test_comenta_solo_las_nuevas_en_un_issue_abierto():
    github = GitHubFalso({no.TITULO_ALERTAS: {"number": 3}})
    vieja = ("salto", "media", "x", pd.Timestamp("2026-12-01"))
    assert no.sincronizar_alertas(github, tabla(vieja), HOY) == "actualizado"
    assert [c[0] for c in github.llamadas] == ["editar"]
    github.llamadas.clear()
    no.sincronizar_alertas(github, tabla(vieja, ("desactualizada", "media", "y", HOY)), HOY)
    assert [c[0] for c in github.llamadas] == ["editar", "comentar"]


def test_cierra_el_issue_cuando_no_quedan_alertas():
    github = GitHubFalso({no.TITULO_ALERTAS: {"number": 3}})
    assert (
        no.sincronizar_alertas(github, tabla(("manual_vacia", "baja", "m", HOY)), HOY) == "cerrado"
    )
    assert github.llamadas[-1] == ("editar", ("state",))
    assert no.sincronizar_alertas(GitHubFalso(), tabla(), HOY) == "sin alertas"


def test_resumen_semanal():
    github = GitHubFalso()
    est = pd.DataFrame({"resultado": ["ok", "ok", "aviso"]})
    no.resumen_semanal(github, est, tabla(("fuente_caida", "alta", "x", HOY)), HOY)
    assert github.llamadas[0] == ("crear", no.TITULO_RESUMEN)
    assert github.llamadas[1][0] == "comentar"
    texto = no.texto_resumen(est, tabla(("fuente_caida", "alta", "x", HOY)), HOY)
    assert "ok: 2" in texto and "1 altas" in texto


def test_cliente_github_usa_la_api_de_issues():
    class Respuesta:
        def __init__(self, datos):
            self.datos = datos

        def raise_for_status(self):
            return None

        def json(self):
            return self.datos

    class Sesion:
        def __init__(self):
            self.headers, self.pedidos = {}, []

        def get(self, url, params=None):
            self.pedidos.append(("GET", url))
            return Respuesta([{"title": "Otro", "number": 1},
                              {"title": no.TITULO_ALERTAS, "number": 2, "pull_request": {}},
                              {"title": no.TITULO_ALERTAS, "number": 3}])  # fmt: skip

        def post(self, url, json=None):
            self.pedidos.append(("POST", url))
            return Respuesta({"number": 9})

        def patch(self, url, json=None):
            self.pedidos.append(("PATCH", url))
            return Respuesta({})

    sesion = Sesion()
    github = no.GitHub("dueno/repo", "token", sesion)
    assert sesion.headers["Authorization"] == "Bearer token"
    assert github.buscar_abierto(no.TITULO_ALERTAS)["number"] == 3  # ignora el pull request
    github.comentar(3, "hola")
    github.editar(3, state="closed")
    assert sesion.pedidos[1] == (
        "POST",
        "https://api.github.com/repos/dueno/repo/issues/3/comments",
    )
    assert sesion.pedidos[2] == ("PATCH", "https://api.github.com/repos/dueno/repo/issues/3")

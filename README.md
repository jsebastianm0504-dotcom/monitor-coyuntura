# Monitor de coyuntura de Colombia

Tablero web personal que descarga, valida y muestra indicadores económicos, sociales y de
seguridad de Colombia. Se actualiza solo cada día con GitHub Actions y se publica en
Streamlit Community Cloud. Costo: cero pesos.

## Guía de uso

**Lo que pasa solo, todos los días.** A las 6:00 a. m. (hora de Colombia) GitHub Actions
descarga todas las fuentes, valida, calcula las transformaciones, guarda los datos en el
repositorio, actualiza las alertas y la app los toma sola. No hay que tener el computador
prendido.

**Consultar los datos (en la app).**

| Para… | Página | Cómo |
|---|---|---|
| Ver cómo va todo de un vistazo | Inicio | Cada tarjeta: último dato, cambio en un año y tendencia. El signo ? explica para qué sirve el indicador. |
| Estudiar una serie | Series | Elige bloque, serie, territorio, medida (nivel, variación anual, acumulado 12 meses, tasa por 100.000…) y periodo. «Ver los datos en tabla» abre los números. |
| Comparar gobiernos | Gobiernos | Elige serie y estadístico; el botón azul compara los mismos días que lleva el gobierno actual. También: mandatos completos, primeros N meses o periodos propios. |
| Comparar departamentos | Territorios | Elige serie, medida y periodo; la línea punteada es el total nacional. |
| Saber si algo falló | Estado de fuentes | Alertas arriba (rojas: actuar; naranjas: revisar) y el resultado de cada fuente. |

Toda gráfica se descarga como PNG con el ícono de cámara (arriba a la derecha al pasar el
ratón).

**Qué hacer con cada alerta.**

| Alerta | Qué hacer |
|---|---|
| Fuente caída varios días / Fuente sin datos | Abrir el enlace de la fuente: si cambió la página o el formato, pedir el ajuste del extractor (copiar el error de la alerta). |
| Serie desactualizada | Revisar si la fuente publicó; si publicó y no llegó, es un extractor por ajustar. |
| Posible cambio de base o de unidades | Revisar la fuente antes de usar la serie: puede ser un año base nuevo o un error. |
| Salto reciente / Fuera de rango | Mirar la serie en «Series»: puede ser real (choque) o un error de la fuente. |
| Revisión de datos ya publicados | Informativa: la fuente corrigió datos viejos. |
| Plantilla manual sin llenar | Llenar el CSV de `data/manual/` (ver abajo). |

**Avisos por correo.** El workflow abre un issue «Alertas del monitor» en GitHub cuando hay
alertas altas o medias, comenta cada alerta nueva y lo cierra cuando se resuelven. Cada lunes
comenta un resumen en «Resumen semanal del monitor»: si un lunes no llega, el proceso se
detuvo. Los correos llegan si sigues el repositorio (Watch) y tienes activas las
notificaciones de GitHub por correo.

**Llenar una serie manual.** En GitHub, abre `data/manual/<serie>.csv` → ícono de lápiz →
agrega filas con `fecha` (AAAA-MM-01), `id` (el de la serie), `territorio` (`00` nacional),
`valor`, `unidad`, `fuente` → **Commit changes**. Se incorpora en la siguiente actualización (o
lánzala a mano).

**Lanzar una actualización a mano.** Actions → «Actualizar datos» → Run workflow.

**Cambiar algo.** Los mandatos presidenciales están en `config/gobiernos.yaml`; las recetas
de cada serie en `config/series.yaml` (rangos de alerta en `alertas`); los colores por bloque
en `app/logica.py`.

## Estado

| Fase | Contenido | Estado |
|---|---|---|
| 0 | Entorno: estructura, dependencias, pruebas | Hecha |
| 1 | Diccionario de series y verificación de fuentes | Hecha (con pendientes) |
| 2 | Extractores por fuente | Hecha para las 40 recetas verificadas (prueba en vivo en Actions) |
| 3 | Transformaciones, validaciones y `estado_fuentes` | Hecha |
| 4 | Workflow diario de GitHub Actions | Hecha |
| 5 | App Streamlit | Hecha (falta publicarla en Streamlit Community Cloud) |
| 6 | Indicadores complementarios y "Qué cambió esta semana" | Pendiente |

## Instalación (Windows, PowerShell)

Requiere Python 3.12.

```powershell
cd "$HOME\Desktop\Proyecto coyuntura"
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Con Anaconda, la alternativa equivalente es:

```powershell
conda create -n coyuntura python=3.12
conda activate coyuntura
pip install -r requirements.txt
```

## Comandos de uso diario

```powershell
pytest              # corre todas las pruebas
python -m pipeline.actualizar               # descarga, valida, transforma y guarda todo
python -m pipeline.actualizar --solo mer_trm  # solo algunas recetas
ruff check .        # revisa errores de estilo y bugs comunes
ruff format .       # da formato al código
```

## Mapa del repositorio

```
catalogo/indicadores.csv         Catálogo de indicadores (fuente de verdad de metadatos)
catalogo/ids_nucleo.csv          ID de cada serie Núcleo y su estado (verificado/pendiente/manual)
config/series.yaml               Una receta por serie
config/gobiernos.yaml            Mandatos presidenciales (inicio y fin) para comparar periodos
extractores/<fuente>.py          Un módulo por fuente
pipeline/transformar.py          Transformaciones declaradas en las recetas
pipeline/validar.py              Validaciones antes de guardar
pipeline/actualizar.py           Orquestador
data/raw/                        Descargas crudas con fecha (no se versionan)
data/manual/                     Plantillas CSV que se llenan a mano
data/processed/series.parquet    Todas las series en formato largo
data/processed/estado_fuentes.parquet
app/Inicio.py, app/pages/        App de Streamlit
tests/, tests/fixtures/          Pruebas y archivos de ejemplo
docs/verificacion_fuentes.md     Evidencia de cada fuente consultada en vivo
herramientas/                    Utilidades sueltas (limpiar Excel con nombres rotos, recortar fixtures)
catalogo/divipola_departamentos.csv  Códigos DIVIPOLA de departamentos (de las proyecciones del DANE)
.github/workflows/actualizar.yml Ejecución diaria a las 11:00 UTC (6:00 a. m. en Colombia)
```

## Contratos de datos

1. **Extractores.** Todo extractor expone `extraer(receta: dict) -> pd.DataFrame` en formato
   largo con las columnas `fecha` (primer día del periodo), `id`, `territorio` (código
   DIVIPOLA: `"00"` nacional, 2 dígitos departamento, 5 municipio), `valor` (float),
   `unidad`, `fuente`, `fecha_descarga`.
2. **Recetas.** Cada serie tiene una receta en `config/series.yaml` (el esquema está
   comentado al inicio del archivo).
3. **Transformaciones.** `var_anual`, `var_mensual`, `media_movil_3`, `acumulado_12`,
   `tasa_100k`, `real`, `percentil_historico`, `z`.
4. **Estado de fuentes.** Por serie: último dato, última descarga exitosa, último error y
   número de filas.

### Archivos que produce `pipeline/actualizar.py`

- `data/processed/series.parquet`: las 7 columnas del contrato 1, más `receta` (receta que
  produjo la fila; una receta puede dar varias series hijas), `alerta` (`fuera_de_rango`,
  `salto` o vacío) y una columna por transformación (vacía si la receta no la pide).
- `data/processed/estado_fuentes.parquet` y `docs/estado_fuentes.md`: una fila por receta con
  `resultado` (`ok`, `aviso`, `error_conserva`, `error_sin_datos`, `manual_vacia`), último dato,
  última descarga exitosa, último intento, filas, último error y avisos.

### Validaciones

- **Errores** (la descarga se rechaza y se conserva el último dato bueno): faltan columnas,
  no hay filas, hay valores vacíos o fechas repetidas, hay fechas futuras (salvo series
  anuales como las proyecciones de población), la serie termina antes que la guardada o trae
  menos del 80 % de las filas guardadas.
- **Avisos** (la descarga se acepta y las filas quedan marcadas en `alerta`): valores fuera
  del rango `alertas` de la receta, cambios de más de 4 desviaciones estándar (con al menos
  24 datos), revisiones de más de 2 % en datos de hace más de un año y posibles cambios de
  base (más de la mitad de los datos ya publicados cambió más de 2 %).

### Alertas (`pipeline/alertas.py`)

Después de cada actualización se calculan las alertas y se guardan en
`data/processed/alertas.parquet` y `docs/alertas.md`, cada una con la fecha en que apareció.

| Alerta | Severidad | Cuándo |
|---|---|---|
| Falla la mayoría de las fuentes | alta | más de la mitad de las fuentes automáticas falló |
| Fuente sin datos | alta | la fuente nunca se ha podido descargar |
| Fuente caída varios días | alta | 3 actualizaciones seguidas fallando |
| Posible cambio de base o de unidades | alta | más de la mitad de la historia cambió más de 2 % |
| Serie desactualizada | media | el último dato es más viejo de lo que permiten su frecuencia y el rezago del catálogo |
| Salto reciente | media | salto de más de 4 d.e. en el último año (nacional o departamentos) |
| Valor fuera de rango | media | fuera de los límites `alertas` de la receta |
| Revisión de datos ya publicados | media | datos de hace más de un año cambiaron más de 2 % |
| Fallo aislado | baja | falló una o dos veces seguidas |
| Plantilla manual sin llenar | baja | el CSV de `data/manual/` está vacío |

`pipeline/notificar.py` publica las altas y medias en el issue «Alertas del monitor» y, los
lunes, el resumen semanal.

## Reglas clave

- Ningún dato, URL o código de serie se escribe sin haberlo verificado en vivo.
- Las fuentes sin acceso estable se marcan como `manual` y tienen plantilla en `data/manual/`.
- Las claves de API van en variables de entorno o en los Secrets de GitHub, nunca en el código.
- Una fuente por serie. Cada descarga reemplaza la serie completa (hay revisiones).

## Actualización diaria (GitHub Actions)

- **Workflow "Actualizar datos"** (`.github/workflows/actualizar.yml`): corre todos los días a
  las 11:00 UTC (6:00 a. m. en Colombia). GitHub puede retrasar unos minutos las ejecuciones
  programadas. También se lanza a mano en **Actions → Actualizar datos → Run workflow**.
- Hace commit de `data/processed/` y `docs/estado_fuentes.md` solo si cambió algún dato o el
  resultado de alguna fuente. Las fechas de ejecución no cuentan como cambio.
- Si falla más de la mitad de las fuentes automáticas, guarda lo que haya y la ejecución queda
  en rojo; GitHub avisa por correo al dueño del repositorio. Una fuente caída sola no pone la
  ejecución en rojo: aparece como `error_conserva` en `docs/estado_fuentes.md`.
- El resumen de cada ejecución (pestaña Actions) lista las fuentes con error o aviso.
- **Workflow "Prueba en vivo de extractores"**: solo prueba los extractores y escribe
  `docs/prueba_en_vivo.md`; no guarda datos.
- Opcional: guardar una clave gratuita de FRED como Secret `FRED_API_KEY` (Settings → Secrets
  and variables → Actions) para evitar los bloqueos 403.
- GitHub desactiva los workflows programados de un repositorio público tras 60 días sin
  actividad. Si eso pasa, se reactiva con el botón **Enable workflow** en Actions.

## App (Streamlit)

Cinco páginas, todas leen `data/processed/` con DuckDB:

- **Inicio**: una tarjeta por serie con total nacional: último dato, cambio en un año y
  evolución reciente. En índices y PIB el número grande es la variación anual. Verde o rojo
  según si el cambio es favorable; gris cuando no tiene un sentido claro (TRM, tasas).
- **Series**: historia de cualquier serie, territorio y transformación, con el hallazgo como
  título, fuente y fecha de descarga visibles, quiebres marcados y tabla de datos.
- **Gobiernos**: compara una serie entre mandatos presidenciales (promedio, cambio en el
  periodo o último dato) en cuatro modos: mandatos completos (con opción de unir las
  reelecciones), los mismos días que lleva el gobierno actual hasta la última descarga (con un
  botón directo), los mismos primeros N meses de cada mandato (para comparar con el gobierno en
  curso) y periodos personalizados. Incluye la trayectoria de cada mandato alineada por meses
  desde la posesión. Los periodos en curso o con datos parciales van rayados y no cuentan para
  el título. Los mandatos están en `config/gobiernos.yaml`.
- **Territorios**: departamentos de mayor a menor en un periodo, con el total nacional como
  referencia (en delitos, la tasa por 100.000 habitantes de los últimos 12 meses).
- **Estado de fuentes**: resultado de la última actualización por receta.

Estilo de las gráficas (`app/graficos.py`), a la manera de la prensa económica: título en
negrita con el hallazgo, subtítulo con la unidad, línea y etiqueta de acento rojas, solo líneas
guía horizontales con los números a la derecha y sobre cada línea, escala con números
redondos, fechas en español y la fuente abajo a la izquierda.

Colores: uno fijo por bloque (`COLOR_BLOQUE` en `app/logica.py`), tomados de una paleta
categórica validada para daltonismo; el tema es claro fijo (`.streamlit/config.toml`).

Correrla en el computador: `streamlit run app/Inicio.py`.

### Publicarla gratis en Streamlit Community Cloud (una sola vez)

1. Entrar a share.streamlit.io con la cuenta de GitHub dueña del repositorio.
2. **Create app** → «Yup, I have an app».
3. Repository: `jsebastianm0504-dotcom/monitor-coyuntura`; Branch: `main`;
   Main file path: `app/Inicio.py`.
4. **Advanced settings** → Python version: 3.12 → Save.

Cada commit del workflow diario cambia los datos del repositorio y la app los toma sola; la
caché de la app dura una hora.

## Notas técnicas

- `catalogo/indicadores.csv` viene codificado en UTF-8 con BOM. Léelo con
  `pd.read_csv(..., encoding="utf-8-sig")` para que la primera columna se llame `Bloque`
  y no `\ufeffBloque`.

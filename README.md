# Experimentación reproducible

Esta carpeta contiene la prueba de concepto del capítulo de experimentación. El flujo procesa el extracto SIPCOP-M de San Sebastián (2025), verifica su integridad, realiza análisis descriptivo y espacial, aplica contraste Monte Carlo y genera tablas, figuras y manifiestos reproducibles.

## 1. Contenido del proyecto

```text
experimentacion/
├── config.yaml                 # Semilla y todos los parámetros del experimento
├── requirements.txt            # Versiones exactas de las dependencias
├── Dockerfile                  # Entorno Python fijo con contenedor
├── Makefile                    # Automatización de instalación y ejecución
├── run_all.py                  # Orquestador completo del flujo
├── data/
│   ├── raw/                    # CSV fuente descargado o incluido
│   ├── external/               # Datos geográficos externos, si existen
│   └── processed/              # Reservado para datos procesados
├── src/                        # Módulos del pipeline
├── tests/                      # Pruebas unitarias y comparación de ejecuciones
└── results/<run_id>/           # Artefactos generados por una ejecución
```

## 2. Requisitos

### Ejecución local

- Linux, macOS o Windows.
- Python **3.14.10**.
- Terminal Bash, Zsh, Fish o PowerShell.
- Acceso opcional a Internet para descargar el CSV desde Google Drive.
- Aproximadamente 1 GB de espacio libre.

La forma exacta de instalar Python puede cambiar según la distribución. Si el sistema no incluye el módulo `venv`, instale el paquete correspondiente a su distribución antes de crear `.venv`. Ejemplos:

- Ubuntu/Debian: `sudo apt install python3-venv python3-pip`
- Fedora: `sudo dnf install python3 python3-pip`
- Arch Linux: `sudo pacman -S python python-pip`

Los nombres pueden variar por distribución y versión. No se debe usar `sudo pip` ni instalar paquetes científicos fuera del entorno virtual.

El proyecto fija como versión de referencia Python `3.14.10`. Esta versión está indicada en `.python-version` y en `Dockerfile`.

### Ejecución con Docker

Docker es **opcional**, no es obligatorio para reproducir la experimentación.

- Docker Engine o Docker Desktop.
- No es necesario instalar las bibliotecas científicas en el sistema.
- Puede utilizarse el entorno local descrito en la sección 5.

Para ejecutar la experimentación sin Docker, siga la instalación local con Python y luego ejecute `make run`. Docker proporciona el mismo flujo dentro de una imagen fija, pero no es un requisito de software del proyecto.

## 3. Entrada de datos

El identificador de Google Drive configurado es:

```text
1kti_e4NgJo2iK9Yur6poLHbwKB5IguCy
```

La ruta local esperada es:

```text
data/raw/sipcop_san_sebastian_2025.csv
```

El comportamiento de `ensure_dataset()` es:

1. Si el CSV ya existe, calcula su SHA-256.
2. Si el hash coincide con `b04ceb90de3cc120f96aed2f95e2c9316b891063481d2d63bce5e9e6a190691a`, reutiliza el archivo.
3. Si no existe, descarga el archivo desde Google Drive.
4. Comprueba el archivo descargado con el mismo SHA-256 antes de aceptarlo.
5. Si existe una copia local con un hash incorrecto, detiene el flujo para evitar resultados basados en datos alterados.

## 4. Parámetros científicos

Todos los parámetros están en `config.yaml`:

- Semilla: `42`.
- Distrito: `080105`.
- Período: `2025-01-01` a `2025-08-29`.
- Radios DBSCAN: 150, 200, 250 y 300 metros.
- MinPts: 10, 20 y 30.
- Tamaños mínimos HDBSCAN: 10, 20 y 30.
- Simulaciones Monte Carlo: 999.
- Nivel Monte Carlo: `alpha = 0.05`.
- Jitter de sensibilidad: 55 metros.
- Cuantización geográfica: 0.001 grados.
- Radio terrestre: 6371008.8 metros.

El archivo `config.yaml` debe conservarse sin modificaciones cuando se quiera reproducir exactamente el resultado registrado.

## 5. Instalación local

Desde la carpeta `Tesis/datos/experimentacion`:

```bash
cd Tesis/datos/experimentacion

# Usa python3.14 si está disponible; en otras instalaciones puede llamarse python3.
python3.14 -m venv .venv 2>/dev/null || python3 -m venv .venv

.venv/bin/python -c "import sys; print(sys.version)"
.venv/bin/python -m pip install --upgrade pip==26.2.2
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
```

Con Make:

```bash
make setup
```

`make setup` crea `.venv`, fija `pip` en la versión 26.2.2 y instala las dependencias de `requirements.txt`.

Para activarlo sin depender de `source`, puede ejecutarse el Python del entorno directamente en cualquier Linux:

```bash
.venv/bin/python --version
.venv/bin/python -m pip check
.venv/bin/python run_all.py
```

Si desea activar el entorno manualmente:

**Bash o Zsh:**

```bash
source .venv/bin/activate
python --version
python -m pip check
```

**Fish:**

```fish
source .venv/bin/activate.fish
python --version
python -m pip check
```

En PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python --version
python -m pip check
```

Para salir de un entorno activado:

```text
deactivate
```

No use `source .venv/bin/activate` en Fish ni `activate.fish` en Bash/Zsh. Si aparece el mensaje `case builtin used outside of a switch block`, se está intentando cargar el archivo Bash con Fish.

Si Python 3.14 no está disponible en el sistema, utilice Docker en lugar de instalar paquetes directamente.

## 6. Ejecución completa local

Ejecutar el flujo completo:

```bash
.venv/bin/python run_all.py
```

O mediante Make:

```bash
make run
```

El ejecutable acepta opciones:

```bash
.venv/bin/python run_all.py --run-id nombre_estable
.venv/bin/python run_all.py --seed 42 --run-id nombre_estable
.venv/bin/python run_all.py --output /ruta/alternativa --run-id nombre_estable
```

Opciones:

- `--run-id`: nombre fijo del directorio de resultados.
- `--seed`: reemplaza temporalmente la semilla de `config.yaml`.
- `--output`: directorio base distinto de `results/`.

No se permite reutilizar un `run-id` existente en el mismo directorio. Esto evita sobrescribir resultados previos.

## 7. Flujo científico ejecutado

`run_all.py` ejecuta las siguientes etapas en orden:

1. **Configuración determinista**
   - Fija `PYTHONHASHSEED`, BLAS y variables de hilos en uno.
   - Inicializa la semilla NumPy configurada.
   - Impide la reejecución sobre un directorio de salida existente.

2. **Preparación del dataset**
   - Descarga o verifica el CSV.
   - Valida el SHA-256.
   - Lee el separador `;` y la codificación UTF-8 con BOM.
   - Convierte coordenadas y fechas españolas.

3. **Validación y trazabilidad**
   - Conserva una entrada por fila recibida.
   - Marca duplicados, fechas inválidas, coordenadas inválidas, fechas fuera del distrito y registros mal cuantizados.
   - Genera el conjunto procesado y su tabla de trazabilidad.

4. **Análisis exploratorio**
   - Serie mensual y diaria.
   - Variables categóricas.
   - Distribución espacial.
   - Coordenadas repetidas y vacíos.
   - Correlaciones y tablas categóricas.

5. **DBSCAN**
   - Evalúa las configuraciones ε/MinPts.
   - Selecciona una configuración según número de grupos, ruido y estabilidad.
   - Guarda las etiquetas individuales.

6. **HDBSCAN comparativo**
   - Evalúa los tamaños mínimos configurados.
   - Calcula la coincidencia con las etiquetas DBSCAN mediante ARI.

7. **Contraste Monte Carlo**
   - Simula patrones CSR y densidad kernel.
   - Estima valores p para los grupos observados.
   - Designa hotspots solo si superan el nivel de significancia configurado.

8. **Análisis temporal**
   - Compara turnos y días dentro de cada grupo.
   - Aplica chi-cuadrado y corrección de Holm.

9. **Análisis de sensibilidad**
   - Ejecuta la variante base.
   - Variante por origen ciudadano.
   - Variante sin exposición a peligro.
   - Variante sin casi duplicados.
   - Variante con jitter espacial de 55 metros.

10. **Salidas y manifiesto**
    - Exporta CSV, LaTeX, PNG, PDF, archivos NumPy y resumen Markdown.
    - Registra parámetros, entorno, commit, hash y versiones.

## 8. Resultados generados

Una ejecución normal genera:

```text
results/<run_id>/
├── manifest.json
├── resumen.md
├── tablas/
│   ├── estado_filas.csv
│   ├── trazabilidad_filas.csv
│   ├── dbscan_configuraciones.csv
│   ├── hdbscan_comparacion.csv
│   ├── monte_carlo_grupos.csv
│   ├── temporal_hotspots.csv
│   ├── sensibilidad_variantes.csv
│   └── ...
├── figuras/
│   ├── 01_registros_por_mes.png
│   ├── 02_serie_diaria.png
│   ├── 05_dbscan_grupos.png
│   ├── 06_monte_carlo.png
│   ├── 07_mapa_concentraciones.png
│   └── 10_arquitectura.png
└── logs/
    └── dbscan_labels.npy
```

Cada CSV tiene una versión `.tex` equivalente para incorporar los resultados en LaTeX.

Los archivos de tiempo varían entre ejecuciones y máquinas. Por este motivo no forman parte de la comparación científica exacta.

## 9. Pruebas

Ejecutar todas las pruebas:

```bash
.venv/bin/python -m pytest -q
```

O:

```bash
make test
```

Las pruebas cubren:

- Integridad del hash.
- Semilla NumPy.
- Lectura y fecha de registros.
- Cobertura completa de trazabilidad.
- Manejo de CSV inexistente.
- Monte Carlo CSR/KDE.
- Resúmenes EDA.
- Homogeneidad temporal por grupo.

## 10. Comparación de dos ejecuciones

Para ejecutar dos veces el pipeline completo y comparar sus resultados científicos:

```bash
make compare
```

Este objetivo ejecuta equivalentes a:

```bash
rm -rf /tmp/sipcop-results
.venv/bin/python run_all.py --run-id reproducible-1 --output /tmp/sipcop-results
.venv/bin/python run_all.py --run-id reproducible-2 --output /tmp/sipcop-results
.venv/bin/python tests/compare_runs.py \
  /tmp/sipcop-results/reproducible-1 \
  /tmp/sipcop-results/reproducible-2
```

La comparación verifica:

- Hash de todas las tablas CSV científicas.
- Etiquetas DBSCAN almacenadas en NumPy.
- Semilla, parámetros, dataset y bibliotecas registrados en el manifiesto.

Excluye fechas, identificadores y tiempos de ejecución. Debe mostrar:

```text
Reproducibilidad confirmada: tablas, etiquetas y manifiestos coinciden
```

## 11. Ejecución con Docker (opcional)

Docker no es obligatorio. Las mismas instrucciones pueden ejecutarse con Python mediante `.venv`, tal como se describe en las secciones 5 y 6.

Construir la imagen:

```bash
docker build -t sipcop-experimentacion .
```

Ejecutar una vez:

```bash
docker run --rm \
  -v "$PWD/data:/app/data" \
  -v "$PWD/results:/app/results" \
  sipcop-experimentacion
```

También puede utilizar Make:

```bash
make docker-build
make docker-run
```

La imagen fija Python 3.14.10, `PYTHONHASHSEED=42` y un hilo por biblioteca numérica. El contenedor guarda resultados en `results/reproducible/`.

## 12. Notebook EDA

Abrir el notebook:

```text
src/EDA_SIPCOP_San_Sebastian_2025.ipynb
```

Puede ejecutarse desde VS Code o Jupyter. El notebook detecta automáticamente la raíz de `experimentacion/`, reutiliza el CSV verificable y usa los parámetros de `config.yaml`.

Desde Jupyter Notebook:

```bash
.venv/bin/python -m pip install jupyter
.venv/bin/python -m jupyter lab
```

Luego abrir `src/EDA_SIPCOP_San_Sebastian_2025.ipynb`.

## 13. Instalación limpia y limpieza

Reinstalar desde cero:

```bash
make clean
rm -rf .venv
make setup
make test
make run
```

Nota: `make clean` no elimina `.venv`, `data/raw/` ni `config.yaml`.

Para eliminar también el entorno:

```bash
rm -rf .venv
```

Para eliminar únicamente resultados generados:

```bash
rm -rf results
```

## 14. Reproducibilidad completa

Una reproducción debe conservar:

1. El mismo commit o versión del proyecto.
2. Python 3.14.10.
3. Las versiones exactas de `requirements.txt`.
4. El CSV con el SHA-256 esperado.
5. El contenido intacto de `config.yaml`.
6. Los valores de semilla y controles de hilos del ejecutable.

Las recomendaciones son reproducir con Docker y verificar el `manifest.json` de ambas ejecuciones.

Los resultados representan el extracto disponible y no establecen causalidad ni riesgo individual. Los clústeres son exploratorios y los hotspots requieren el contraste Monte Carlo configurado.

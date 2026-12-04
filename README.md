# Tacon Six — Data Vision · Sports Analytics

Tacon Six es una aplicación en desarrollo para importar y consultar datos de
fútbol. El backend usa FastAPI, SQLAlchemy y PostgreSQL; el frontend ejecutable
es un prototipo HTML, CSS y JavaScript sin dependencias de JavaScript.

El objetivo es ofrecer un flujo desde la carga de archivos CSV/XLSX hasta la
consulta de partidos, junto con una interfaz para futuros módulos de análisis.
Las funciones disponibles y las pantallas demostrativas se distinguen en este
documento para no confundir ejemplos con estadísticas reales.

## Estado de las funcionalidades

### Implementado

- **API FastAPI** con comprobación de salud de la API y su conexión a PostgreSQL.
- **Catálogo deportivo**: CRUD de competiciones, temporadas y equipos, con
  validaciones de relaciones, duplicados y borrados con referencias.
- **Carga de datasets CSV/XLSX** (máximo 25 MB) y registro de sus metadatos.
- **Procesamiento de resultados históricos**: valida filas, identifica o crea
  equipos, inserta partidos, cuenta filas importadas/rechazadas/duplicadas y
  actualiza el estado del dataset. El formato requiere
  `match_date`, `home_team`, `away_team`, `home_score` y `away_score`.
- **Consulta de partidos** con filtros por temporada, equipo y fechas.
- **Pruebas automatizadas** con pytest y un PostgreSQL de pruebas separado.
- **Frontend HTML/CSS/JavaScript** con navegación, dashboard conectado a
  partidos/equipos/competiciones, y carga/procesamiento de resultados históricos.
  Cuando el backend no responde, los indicadores reales quedan vacíos.

### Demostrativo o todavía no implementado

- El formulario de acceso del frontend es solo una barrera visual; no autentica
  ni envía credenciales. El backend no ofrece actualmente endpoints de
  autenticación o recuperación de contraseña.
- Las pantallas de análisis, asistente IA e informes conservan contenido
  ilustrativo. No hay endpoints de API para análisis avanzados, IA o informes.
- Las cifras que siguen en las tarjetas de procesamiento y los ejemplos de
  análisis, IA e informes son demostrativos, no resultados del backend. La
  pantalla de procesamiento sí muestra aparte el resumen real devuelto tras
  procesar un dataset.
- Se aceptan los tipos `player_statistics`, `betting_odds` y
  `simulated_participation` al subir datasets, pero todavía no se procesan.
- `Frontend/app.jsx` es un prototipo React independiente y no se carga desde el
  HTML. No hay `package.json`, bundler ni configuración para ejecutarlo.

## Tecnologías y versiones

| Componente | Tecnología |
|---|---|
| Lenguaje backend | Python 3.12 |
| API | FastAPI, Uvicorn |
| Persistencia | PostgreSQL 16, SQLAlchemy, psycopg 3 |
| Validación y configuración | Pydantic 2, pydantic-settings |
| Lectura de datos | Pandas, openpyxl |
| Pruebas | pytest, httpx2 |
| Frontend ejecutable | HTML5, CSS, JavaScript vanilla; servidor `http.server` de Python |
| Frontend opcional inacabado | React en `Frontend/app.jsx`, sin configuración de ejecución |

Las dependencias Python de `Backend/requirements.txt` y
`Backend/requirements-dev.txt` no fijan versiones exactas. En el entorno local
inspeccionado se encontraron Python 3.12.10, FastAPI 0.165.0, Starlette 1.10.0,
Uvicorn 0.55.0, SQLAlchemy 2.1.9, psycopg 3.3.9, Pydantic 2.14.4,
pydantic-settings 2.16.3, Pandas 3.1.2, openpyxl 3.1.5, pytest 9.2.0 y
httpx2 2.17.1. Son versiones observadas en ese entorno, no límites fijados por
el proyecto.

## Requisitos previos

- Git.
- Python 3.12.
- Docker Desktop con Docker Compose y soporte para Linux containers.
- PowerShell en los ejemplos de Windows de esta guía.
- Un navegador web moderno.

No se necesita Node.js ni instalar paquetes frontend para ejecutar la
implementación HTML/CSS/JavaScript.

## Clonar e instalar

Abre PowerShell en la carpeta donde quieras clonar el proyecto. Introduce la
URL real de Git cuando se solicite:

```powershell
$repositoryUrl = Read-Host 'URL de Git del repositorio Tacon Six'
git clone $repositoryUrl tacon-six
if ($LASTEXITCODE -ne 0) { throw 'No se pudo clonar el repositorio.' }
Set-Location .\tacon-six\Backend

python --version
# Continúa solo si la versión mostrada es Python 3.12.x.
```

Después de confirmar que `python --version` muestra Python 3.12.x:

```powershell
python -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Si PowerShell impide activar el entorno por la política de ejecución, permite
la activación solo en la ventana actual y vuelve a activarlo:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& .\.venv\Scripts\Activate.ps1
```

## Variables de entorno y configuración segura

La configuración del backend se lee desde `Backend/.env`; ejecuta los comandos
del backend desde esa carpeta. Crea una copia local del ejemplo:

```powershell
Copy-Item .env.example .env
notepad .env
```

Ejemplo de contenido usando valores de reemplazo, no credenciales:

```dotenv
APP_NAME=Tacon Six API
APP_ENV=development
POSTGRES_PASSWORD=REEMPLAZAR_POR_UN_SECRETO_LOCAL
DATABASE_URL=postgresql+psycopg://tacon_user:REEMPLAZAR_POR_UN_SECRETO_LOCAL@127.0.0.1:5432/tacon_six
```

Usa una contraseña local fuerte y única; no la publiques ni la subas a Git.
Para simplificar la URL de conexión, usa una contraseña URL-safe o codifica sus
caracteres reservados. `Backend/.env` y `Backend/.env.test` están ignorados por
Git.

**Nota sobre el Compose de desarrollo:** el archivo actual
`Backend/docker-compose.yml` incluye directamente un valor de contraseña en su
configuración. Para no repetirlo ni depender de ese valor, puedes crear un
override local temporal que lea el secreto desde `.env`. Desde `Backend`:

```powershell
$composeOverride = Join-Path $env:TEMP 'tacon-six-compose-local.yml'
@'
services:
  db:
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Define POSTGRES_PASSWORD en .env}
'@ | Set-Content -Path $composeOverride -Encoding ascii
```

El override es un archivo temporal fuera del repositorio. Usa el mismo secreto
en `POSTGRES_PASSWORD` y en `DATABASE_URL`.

## Iniciar PostgreSQL y crear las tablas

Con Docker Desktop en ejecución y el override local creado:

```powershell
docker compose --env-file .env -f docker-compose.yml -f $composeOverride up -d db

$ready = $false
$deadline = (Get-Date).AddMinutes(1)
while ((Get-Date) -lt $deadline) {
    docker compose --env-file .env -f docker-compose.yml -f $composeOverride exec -T db pg_isready -U tacon_user -d tacon_six
    if ($LASTEXITCODE -eq 0) {
        $ready = $true
        break
    }
    Start-Sleep -Seconds 2
}
if (-not $ready) { throw 'PostgreSQL no estuvo disponible en un minuto.' }

python -m app.database.init_db
```

El servicio crea el contenedor `tacon_six_db`, publica PostgreSQL en el puerto
`5432`, y configura la base `tacon_six` con el usuario `tacon_user`. Los datos
se guardan en el volumen persistente `postgres_data`.

Este comando usa SQLAlchemy `create_all` para crear las tablas que falten y
verifica las tablas registradas por los modelos. No es un sistema de migraciones
y no modifica tablas existentes para reflejar cambios futuros en los modelos.
No borres el volumen `postgres_data` para resolver errores sin antes respaldar
y revisar los datos.

Si la base ya se inicializó anteriormente, cambiar `POSTGRES_PASSWORD` en el
entorno de Docker no cambia automáticamente la contraseña del rol existente.
En ese caso, conserva las credenciales locales ya configuradas o actualiza el
rol de PostgreSQL de forma controlada.

## Ejecutar el backend

Desde `Backend`, con el entorno virtual activado y `.env` configurado:

```powershell
& .\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Por defecto, el backend se sirve localmente en `http://127.0.0.1:8000`.
El frontend en el puerto 5500 está permitido por la configuración CORS actual.
La recarga automática de Uvicorn (`--reload`) es opcional; no forma parte del
comando verificado en la revisión de estas instrucciones.

## Ejecutar el frontend

El frontend ejecutable usa `Frontend/index.html`, `Frontend/css/styles.css` y
`Frontend/js/app.js`. No abras el HTML directamente como `file://`: sírvelo por
HTTP para que las peticiones `fetch` al backend funcionen correctamente.

En una segunda ventana de PowerShell, indica la ruta local donde clonaste el
repositorio (la carpeta `tacon-six` creada en el primer paso):

```powershell
$projectRoot = Read-Host 'Ruta absoluta a la carpeta clonada tacon-six'
Set-Location (Join-Path $projectRoot 'Frontend')
python -m http.server 5500 --bind 127.0.0.1
```

Abre <http://127.0.0.1:5500/index.html>. La API usada por el frontend es
`http://127.0.0.1:8000/api`. Si no hay conexión, los indicadores conectados
muestran valores vacíos y el estado de API no disponible; no se rellenan con
cifras ficticias.

Para detener el servidor del frontend o Uvicorn, usa `Ctrl+C` en su ventana.

## API y documentación

Con el backend en ejecución:

- Raíz: <http://127.0.0.1:8000/>
- Salud: <http://127.0.0.1:8000/api/health>
- Swagger UI: <http://127.0.0.1:8000/docs>
- OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>

La ruta de salud comprueba también la conexión a la base de datos. La API no
incluye actualmente autenticación; no la expongas directamente a Internet.

### Endpoints disponibles

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/` | Información básica de la aplicación |
| `GET` | `/api/health` | Estado de la API y conexión a PostgreSQL |
| `POST` | `/api/datasets/upload` | Sube un CSV/XLSX como formulario multipart. Requiere `file`, `name` y `dataset_type`; acepta opcionalmente `competition_id`, `season_id` y `description`. Límite: 25 MB. |
| `POST` | `/api/datasets/{dataset_id}/process` | Procesa un dataset `historical_results`; devuelve contadores de filas. No admite todavía los otros tipos de dataset. |
| `GET` | `/api/matches/` | Consulta partidos. Filtros opcionales: `season_id`, `team_id`, `start_date`, `end_date`, `limit` (1–100, predeterminado 50) y `offset`. |
| `GET`, `POST` | `/api/competitions` | Lista competiciones o crea una competición |
| `GET`, `PATCH`, `DELETE` | `/api/competitions/{competition_id}` | Consulta, actualiza parcialmente o elimina una competición |
| `GET`, `POST` | `/api/seasons` | Lista temporadas (opcionalmente filtra por `competition_id`) o crea una temporada |
| `GET`, `PATCH`, `DELETE` | `/api/seasons/{season_id}` | Consulta, actualiza parcialmente o elimina una temporada |
| `GET`, `POST` | `/api/teams` | Lista equipos (opcionalmente filtra por `competition_id`) o crea un equipo |
| `GET`, `PATCH`, `DELETE` | `/api/teams/{team_id}` | Consulta, actualiza parcialmente o elimina un equipo |

Los endpoints de catálogo usan paginación con `limit` (1–100, predeterminado
50) y `offset`. Una temporada necesita una competición existente; un equipo
puede asociarse a una competición. Los borrados con entidades relacionadas
devuelven conflicto (`409`) y no eliminan en cascada.

## Pruebas automatizadas

Las pruebas usan una instancia PostgreSQL independiente, con base
`tacon_six_test`, usuario `tacon_test_user`, puerto local `5433` y
almacenamiento temporal. La fixture comprueba la identidad de la conexión,
compara la base de pruebas con la URL de desarrollo, redirige FastAPI al motor
de pruebas y limpia las tablas de pruebas entre casos. No ejecutes pruebas
contra una base de producción.

Desde `Backend`, instala las dependencias de desarrollo:

```powershell
Copy-Item .env.test.example .env.test
notepad .env.test
```

Reemplaza `TACON_TEST_DB_PASSWORD` por una contraseña local exclusiva para
pruebas. Conserva también un `.env` válido para que la fixture pueda comprobar
que la URL de desarrollo es distinta; las peticiones de prueba se conectan al
host `127.0.0.1`, puerto `5433`, y base `tacon_six_test`.

```powershell
& .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
docker compose --env-file .env.test -f docker-compose.test.yml up -d --wait
python -m pytest -q
docker compose --env-file .env.test -f docker-compose.test.yml down
```

Ejecuta `down` también si pytest falla. El contenedor de pruebas usa almacenamiento
temporal y se puede recrear en la siguiente ejecución. No uses `down -v` para la
base de desarrollo.

Las pruebas cubren la respuesta de FastAPI, CRUD/validaciones/borrados del
catálogo y el flujo de subida, procesamiento y consulta de resultados históricos.

## Estructura del proyecto

```text
tacon-six/
├── README.md
├── Backend/
│   ├── app/
│   │   ├── api/routes/       # Rutas: catálogo, datasets y partidos
│   │   ├── core/             # Configuración
│   │   ├── database/         # Conexión e inicialización de tablas
│   │   ├── models/           # Modelos SQLAlchemy
│   │   ├── schemas/          # Schemas Pydantic
│   │   ├── services/         # Importación, procesamiento y catálogo
│   │   └── main.py           # Aplicación FastAPI y CORS
│   ├── tests/                # Pruebas pytest
│   ├── docker-compose.yml    # PostgreSQL de desarrollo
│   ├── docker-compose.test.yml
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── .env.example
└── Frontend/
    ├── index.html            # Entrada del frontend ejecutable
    ├── css/styles.css        # Estilos del prototipo
    ├── js/app.js             # Navegación e integración inicial con la API
    ├── app.jsx               # Prototipo React no integrado
    └── README.md
```

Los modelos incluyen usuarios, competiciones, temporadas, equipos, jugadores,
datasets, partidos, estadísticas y reportes. La existencia de modelos para una
entidad no significa que exista una API o interfaz operativa para gestionarla.

## Flujo básico de uso

1. Configura `.env` y levanta PostgreSQL con Docker.
2. Inicializa las tablas con `python -m app.database.init_db`.
3. Inicia FastAPI y comprueba `/api/health` o abre `/docs`.
4. Inicia el servidor HTTP del frontend y abre `http://127.0.0.1:5500/index.html`.
5. Entra a la demostración —el acceso no autentica— y revisa los indicadores
   cargados desde los endpoints de partidos, equipos y competiciones.
6. Desde **Importar datos**, selecciona un CSV/XLSX de resultados históricos y,
   si corresponde, una competición y temporada existentes. El CSV debe incluir
   las cinco columnas indicadas en la sección de funcionalidades.
7. El frontend sube el archivo, solicita su procesamiento y presenta el resumen
   real de filas importadas, rechazadas y duplicadas. Los partidos procesados se
   pueden consultar en `/api/matches/` y el dashboard se puede actualizar.

El primer flujo automatizado de ejemplo está en
`Backend/tests/test_historical_results_flow.py`; usa datos sintéticos dentro de
la base aislada de pruebas.

## Próximas etapas posibles

Las siguientes capacidades son trabajo futuro, no funcionalidades actuales:

- Autenticación, cuentas de usuario y recuperación de contraseña.
- Procesamiento de estadísticas de jugadores, cuotas y participación simulada.
- Análisis avanzado y comparación de equipos calculados a partir de datos
  importados.
- Asistente IA fundamentado en datasets.
- Creación, consulta e historial de informes con exportación de resultados.
- Completar o retirar el prototipo React después de elegir formalmente una
  implementación frontend principal.

## Límites de esta guía

- No se encontró una URL de clonación verificable en la configuración
  inspeccionada; proporciona en el prompt la URL facilitada por el propietario
  del repositorio.
- Las dependencias Python no están fijadas a versiones exactas; las versiones
  listadas arriba son las instaladas en el entorno inspeccionado.
- La verificación de este README no inició Docker ni modificó bases de datos.

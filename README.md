# HYDISA

Plataforma web de bienestar y acompañamiento. El usuario sube un reporte PDF del dispositivo Healy, el sistema lo valida y le genera una **ruta personalizada de bienestar**. También puede agendar sesiones de acompañamiento y pedir ayuda inmediata con el botón **SOS**. Un administrador gestiona las cuentas, la agenda y las alertas.

> HYDISA **no emite diagnósticos, tratamientos ni recomendaciones médicas**. La información tiene un propósito educativo y de bienestar (regla RN-15).

Proyecto del Tecnólogo en Análisis y Desarrollo de Software – SENA, ficha 3316209 (punto 3.3, Actividades de apropiación).

## Qué incluye

| Parte | Descripción |
| --- | --- |
| Backend en Python | Módulos con programación orientada a objetos (`hydisa/`) y servidor web con API REST en JSON (`servidor.py`). |
| Base de datos | PostgreSQL en la nube (Supabase). Si no hay `DATABASE_URL`, usa SQLite local. |
| Frontend | HTML, CSS y JavaScript puros (`frontend/`), servido por el mismo servidor. |
| Consola | `main.py`, un menú de texto que usa los mismos módulos. |
| Pruebas | 93 pruebas automáticas (`tests/`). |
| Tecnologías emergentes | Ejercicios de ML, Blockchain, IoT y AWS S3 (`ejercicios_emergentes/`). |

## Funciones por rol

**Usuario**
- Iniciar sesión (no hay registro público; las cuentas las crea el administrador).
- Cargar un PDF, ver las palabras clave encontradas (con o sin tildes) y su ruta de bienestar.
- Marcar actividades como cumplidas, ver el progreso y exportar la ruta en PDF.
- Agendar y cancelar sesiones de acompañamiento. Primero ve los días y, al elegir uno, sus horarios libres.
- Pedir ayuda con el botón flotante **SOS**.

**Administrador** (`hydisa123@gmail.com`; solo gestiona)
- Crear usuarios y asignarles permisos (`cargar_pdf`, `ver_reportes`, `marcar_actividades`, `exportar_pdf`).
- Ver los usuarios creados y sus reportes.
- Publicar disponibilidad por rango o de todo el día, dividida en espacios de 30 minutos.
- Cancelar y reprogramar citas.
- Ver las alertas SOS y marcarlas como atendidas.

Los permisos y el rol se validan **siempre en el servidor**, en cada solicitud. Ocultar un botón en la pantalla no es la seguridad.

## Estructura

```
hydisa/                  Módulos del negocio
  base_datos.py            Acceso a PostgreSQL / SQLite
  servicio_usuarios.py     Cuentas, login, permisos, administrador
  servicio_pdf.py          Validar y leer PDF
  motor_reglas.py          Palabras clave -> categorías -> ruta
  servicio_reportes.py     Reportes, progreso, exportar PDF
  servicio_sesiones.py     Disponibilidad y reservas
  servicio_alertas.py      Solicitudes SOS
  config.py                Constantes y variables de entorno
servidor.py              Servidor web y API REST
frontend/                Pantallas (index.html, estilos.css, js/)
ejercicios_emergentes/   Actividad 4: ML, Blockchain, IoT, AWS
tests/                   Pruebas automáticas
main.py                  Menú por consola
```

## Cómo ejecutarlo

Requisitos: Python 3.10 o superior (recomendado 3.12 o 3.13) y Git.

```
git clone https://github.com/darleystefany2018-collab/hydisa-modulos.git
cd hydisa-modulos
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Crea el archivo `.env` (ver la sección siguiente) y arranca:

```
py servidor.py
```

Se abre el navegador en `http://127.0.0.1:8000`. Deja la terminal abierta mientras uses la app. En Windows también sirve `iniciar_hydisa.bat`.

## Configuración (`.env`)

El archivo `.env` va junto a `servidor.py` y **no se sube a GitHub** (está en `.gitignore`) porque contiene secretos. Cada computador crea el suyo.

```
DATABASE_URL=postgresql://usuario:contraseña@servidor:5432/postgres
ADMIN_CLAVE=clave-del-administrador
```

| Variable | Para qué sirve |
| --- | --- |
| `DATABASE_URL` | Conexión a PostgreSQL (Supabase, opción *Session pooler*). Si falta, usa SQLite local. |
| `ADMIN_CLAVE` | Contraseña del administrador, mínimo 8 caracteres. Al arrancar, el servidor la aplica a la cuenta de administrador. |
| `HORA_APERTURA`, `HORA_CIERRE` | Opcionales. Horario de operación de la agenda (por defecto `08:00` y `18:00`). |
| `DURACION_SESION_MIN` | Opcional. Duración de cada espacio, entre 5 y 30 minutos (por defecto 30). |
| `PUERTO` | Opcional. Puerto del servidor (por defecto 8000). |

Si la contraseña de la base tiene símbolos como `@ : / # ?`, la conexión puede fallar. Usa una contraseña de letras y números.

## Pruebas

```
py -m unittest discover -s tests
```

Deben pasar las 93 pruebas. Usan una base temporal en memoria y no tocan los datos reales.

## Consola

```
py main.py
```

Es una herramienta local que usa directamente los módulos, sin pasar por las reglas de rol del servidor web.

## Tecnologías emergentes

Ejercicios aislados del producto que no modifican HYDISA. Detalles y comandos en `ejercicios_emergentes/README.md`. El ejercicio de AWS S3 se probó con un cliente simulado; para ejecutarlo en AWS real, ver `ejercicios_emergentes/nube_aws/GUIA_AWS.md`.

## Limitaciones conocidas

- El servidor corre en local; todavía no está desplegado en un servicio en la nube.
- Las sesiones de inicio de sesión viven en memoria: al reiniciar el servidor hay que entrar de nuevo.
- No hay límite de intentos fallidos de inicio de sesión.
- Los servicios web usan JSON; no se implementó XML.
- No hay notificaciones al usuario cuando se cancela o reprograma su cita.

## Seguridad

- Nunca subas el `.env`. Antes de cada `git add`, revisa con `git status` que no aparezca.
- Si una contraseña o una cadena de conexión se expone, cámbiala en Supabase y actualiza el `.env`.

## Integrantes

Darley Sthefany Guevara Herrera, Dennis Yeraldin Pamplona Mahecha, Iván Camilo Ochoa, Diego Andrés Ramos Jimenez.

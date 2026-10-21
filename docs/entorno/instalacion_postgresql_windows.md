# Instalación y configuración de PostgreSQL en Windows

Guía replicable del ambiente de base de datos del proyecto. Es exactamente lo que se ejecutó el **2026-10-21** en el equipo de desarrollo, escrito para poder repetirlo en otro equipo.

## 1. Versión instalada

| Elemento | Valor |
|---|---|
| Motor | PostgreSQL **18.6** (64 bits) |
| Instalador | `postgresql-18.6-5-windows-x64.exe` (396 MB) |
| Origen | EnterpriseDB, `get.enterprisedb.com` (instalador recomendado por postgresql.org para Windows) |
| Verificación | Firma Authenticode válida, emitida a *EnterpriseDB Corporation* |
| Componentes | Servidor, **pgAdmin 4**, herramientas de línea de comandos (`psql`, `pg_dump`, `pg_restore`). Sin Stack Builder |
| Servicio de Windows | `postgresql-18`, inicio **automático** |
| Puerto | `5432` |
| Carpeta | `C:\Program Files\PostgreSQL\18\` |

## 2. Instalación

1. Descargar el instalador desde <https://www.enterprisedb.com/downloads/postgres-postgresql-downloads> (Windows x86-64).
2. Verificar la firma en PowerShell; debe decir `Valid` y *EnterpriseDB Corporation*:
   ```powershell
   Get-AuthenticodeSignature .\postgresql-18.6-5-windows-x64.exe | Format-List Status, SignerCertificate
   ```
3. Instalar. Con interfaz gráfica: siguiente, siguiente, elegir una contraseña fuerte para `postgres` y desmarcar Stack Builder. En modo silencioso (requiere aceptar el aviso de administrador de Windows):
   ```powershell
   Start-Process .\postgresql-18.6-5-windows-x64.exe -Verb RunAs -Wait -ArgumentList `
     '--mode unattended --unattendedmodeui minimal --superpassword "<CONTRASEÑA>" --servicename postgresql-18 --serverport 5432 --enable-components server,pgAdmin,commandlinetools --disable-components stackbuilder'
   ```
4. Comprobar que el servicio corre:
   ```powershell
   Get-Service postgresql-18
   ```

## 3. Base de datos y usuario de la aplicación

La aplicación **no** usa el superusuario `postgres` ([ADR-004](../decisiones/ADR-004-usuario-bd-minimo-privilegio.md)). Como `postgres`, en `psql` o en la herramienta de consultas de pgAdmin:

```sql
CREATE ROLE trackoc_app LOGIN PASSWORD '<CONTRASEÑA_APP>';

-- Base de la aplicación (desarrollo y demo)
CREATE DATABASE tracking_sena      OWNER trackoc_app ENCODING 'UTF8' TEMPLATE template0;
-- Base exclusiva para las pruebas automatizadas
CREATE DATABASE tracking_sena_test OWNER trackoc_app ENCODING 'UTF8' TEMPLATE template0;
```

## 4. Configurar la aplicación

En el archivo `.env` de la raíz del proyecto (nunca se sube a Git):

```env
DATABASE_URL=postgresql://trackoc_app:<CONTRASEÑA_APP>@localhost:5432/tracking_sena
```

Al iniciar, la aplicación crea las tablas y carga los datos semilla (estados logísticos, tiendas, proveedores, tiempos de tránsito y el usuario administrador).

## 5. Verificación realizada (2026-10-21)

- Servicio `postgresql-18` en estado *Running* con inicio automático.
- `tracking_sena` y `tracking_sena_test` creadas en UTF-8, con `trackoc_app` como dueño.
- Al arrancar la aplicación se crearon las 8 tablas: `agrupacion`, `config_transito`, `estado_logistico`, `historial_tracking`, `orden_compra`, `proveedor`, `tienda`, `usuario`.
- Se crearon las 7 llaves foráneas del modelo (por ejemplo `orden_compra.estado_actual → estado_logistico.codigo`).
- Prueba de punta a punta: login, creación de OC, duplicado en minúsculas rechazado con 409, escaneo y timeline público.

Consulta para revisar las llaves foráneas (útil para mostrar en la sustentación):

```sql
SELECT conrelid::regclass AS tabla, conname AS llave_foranea, confrelid::regclass AS referencia
FROM pg_constraint WHERE contype = 'f' ORDER BY 1;
```

## 6. Dónde están las credenciales

| Secreto | Ubicación |
|---|---|
| Contraseña de `postgres` (superusuario) | `%USERPROFILE%\.trackoc\credenciales_postgres.txt` (fuera del repositorio) |
| Contraseña de `trackoc_app` | El mismo archivo, y la `DATABASE_URL` del `.env` |

Ambas se generaron aleatoriamente con `secrets.token_urlsafe(18)` de Python. **No se escriben en ningún documento ni se suben a Git.**

## 7. Observación: zona horaria

El instalador toma la zona horaria de Windows. En este equipo Windows está configurado en *Romance Standard Time*, así que PostgreSQL quedó con `timezone = 'Europe/Paris'`. Las fechas se guardan con zona horaria (`timestamptz`), por lo que no se pierde información y el navegador las muestra en la hora local. Aun así, la aplicación debe fijar la zona del negocio (`America/Bogota`) para calcular "hoy", sobre todo en Google Cloud, donde el servidor corre en UTC. Está pendiente en el plan de trabajo.

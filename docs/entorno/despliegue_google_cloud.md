# Despliegue en Google Cloud (costo cero)

Registro y guía replicable del ambiente de producción. La justificación de cada elección está en [ADR-006](../decisiones/ADR-006-despliegue-costo-cero.md).

> **Regla irrestricta del proyecto:** todo debe tener **costo 0**. Antes de activar un servicio o cambiar una configuración que pueda generar costo, se revisa primero que esté dentro de la capa gratuita.

## 1. Recursos creados (2026-10-21)

| Recurso | Valor |
|---|---|
| Proyecto | `trackoc-sena` ("TrackOC SENA"), etiquetas `proyecto=sena-adso`, `ambiente=produccion` |
| Cuenta de facturación | "Pago de Firebase" (`016084-…`), en COP. Se eligió la que **no** usa el proyecto del dashboard |
| Presupuesto | "TrackOC SENA - alerta costo cero": COP 4.000/mes, alertas al 1 %, 25 %, 50 %, 100 % y 100 % proyectado |
| APIs activadas | Cloud Run, Artifact Registry, Cloud Build, Secret Manager, Billing Budgets |
| Artifact Registry | Repositorio Docker `trackoc` en `us-central1`, limpieza: conserva las 3 versiones más recientes |
| Bucket de construcción | `gs://trackoc-sena-build` en `us-central1`, acceso público bloqueado, objetos borrados a 1 día |
| Secretos | `trackoc-secret-key`, `trackoc-admin-password` (réplica solo en `us-central1`) |
| Cuenta de servicio | `trackoc-run@trackoc-sena.iam.gserviceaccount.com`: solo puede **leer** esos secretos |
| Imagen validada | `us-central1-docker.pkg.dev/trackoc-sena/trackoc/app:v0-validacion` (unos 72 MB, construida en 46 s) |

## 2. Cómo se creó (comandos)

```bash
# Proyecto (sin costo)
gcloud projects create trackoc-sena --name="TrackOC SENA" --labels=proyecto=sena-adso,ambiente=produccion
gcloud billing projects link trackoc-sena --billing-account=<CUENTA>

# Presupuesto con alertas
gcloud services enable billingbudgets.googleapis.com --project=trackoc-sena
gcloud billing budgets create --billing-account=<CUENTA> --display-name="TrackOC SENA - alerta costo cero" \
  --budget-amount=4000COP --filter-projects=projects/trackoc-sena \
  --threshold-rule=percent=0.01 --threshold-rule=percent=0.25 --threshold-rule=percent=0.5 \
  --threshold-rule=percent=1.0 --threshold-rule=percent=1.0,basis=forecasted-spend

# Solo APIs con capa gratuita
gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com secretmanager.googleapis.com

# Repositorio de imágenes + limpieza automática
gcloud artifacts repositories create trackoc --repository-format=docker --location=us-central1
gcloud artifacts repositories set-cleanup-policies trackoc --location=us-central1 --policy=politica_limpieza.json --no-dry-run

# Bucket regional para Cloud Build (el de por defecto es multirregional y no es gratuito)
gcloud storage buckets create gs://trackoc-sena-build --location=us-central1 --uniform-bucket-level-access --public-access-prevention
gcloud storage buckets update gs://trackoc-sena-build --lifecycle-file=ciclo_vida.json   # borrar a 1 día
```

`politica_limpieza.json`:
```json
[
  {"name": "conservar-3-recientes", "action": {"type": "Keep"}, "mostRecentVersions": {"keepCount": 3}},
  {"name": "borrar-resto", "action": {"type": "Delete"}, "condition": {"tagState": "any", "olderThan": "1d"}}
]
```

## 3. Construir la imagen

Desde la raíz del repositorio. `.gcloudignore` impide subir `.env`, `venv/` y bases locales (se verificó con `gcloud meta list-files-for-upload`).

```bash
gcloud builds submit --project=trackoc-sena \
  --tag=us-central1-docker.pkg.dev/trackoc-sena/trackoc/app:<VERSION> \
  --gcs-source-staging-dir=gs://trackoc-sena-build/source \
  --gcs-log-dir=gs://trackoc-sena-build/logs .
```

El `Dockerfile` es multietapa, la imagen final corre con un usuario sin privilegios (`trackoc`) y no incluye pruebas, documentación ni herramientas de desarrollo (`requirements.txt` solo tiene lo de producción; lo de pruebas está en `requirements-dev.txt`).

## 4. Base de datos de producción (Neon) — pendiente

1. Crear una cuenta gratuita en <https://neon.com> (sin tarjeta).
2. Proyecto `trackoc-sena`, la versión de PostgreSQL más reciente disponible, región de AWS en el este de Estados Unidos.
3. Copiar la cadena de conexión **pooled**, que debe terminar en `?sslmode=require`.
4. Guardarla como secreto `trackoc-database-url` (tercera de las 6 versiones gratuitas).

## 5. Desplegar en Cloud Run — pendiente

```bash
gcloud run deploy trackoc --project=trackoc-sena --region=us-central1 \
  --image=us-central1-docker.pkg.dev/trackoc-sena/trackoc/app:<VERSION> \
  --service-account=trackoc-run@trackoc-sena.iam.gserviceaccount.com \
  --min-instances=0 --max-instances=1 --cpu=1 --memory=512Mi --concurrency=40 \
  --cpu-throttling --allow-unauthenticated \
  --set-env-vars=COOKIE_SECURE=true,APP_TIMEZONE=America/Bogota,DEBUG=false \
  --set-secrets=SECRET_KEY=trackoc-secret-key:latest,ADMIN_PASSWORD=trackoc-admin-password:latest,DATABASE_URL=trackoc-database-url:latest
```

- `--max-instances=1`: techo duro de cómputo; garantiza no salir de la capa gratuita.
- `--cpu-throttling`: CPU solo durante las solicitudes (facturación por solicitud, la que cubre la capa gratuita).
- `--allow-unauthenticated`: la app es pública; el control de acceso lo hace el login propio.

## 6. Credenciales

| Secreto | Dónde está |
|---|---|
| `SECRET_KEY` y contraseña del admin de **producción** | Secret Manager, con copia en `%USERPROFILE%\.trackoc\credenciales_produccion.txt` (fuera del repositorio) |
| Conexión a Neon | Secret Manager (cuando se cree) |

Son **distintas** de las de desarrollo: un secreto filtrado de un ambiente no compromete el otro.

## 7. Verificar que el costo sigue en 0

- Consola de Google Cloud → Facturación → Informes, filtrando por el proyecto `trackoc-sena`.
- Las alertas del presupuesto llegan al correo de los administradores de la cuenta de facturación.

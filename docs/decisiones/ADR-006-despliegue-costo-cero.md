# ADR-006 · Despliegue de costo cero: Cloud Run + Neon PostgreSQL

- **Estado:** Aceptada
- **Fecha:** 2026-10-21

## Contexto
El instructor exige que la aplicación esté publicada en un **servidor gratuito**, y el proyecto tiene una regla irrestricta: **todo lo que se implemente en la nube debe tener costo 0**, y cualquier cosa que pueda generar un costo se revisa antes. Se verificó la capa gratuita en la documentación oficial de Google Cloud (2026-10-21):

| Servicio | ¿Capa gratuita permanente? |
|---|---|
| Cloud Run | Sí: 2 millones de solicitudes, 180.000 vCPU-s y 360.000 GiB-s al mes |
| Artifact Registry | Sí: 0,5 GB de almacenamiento |
| Cloud Build | Sí: 2.500 minutos al mes en la máquina estándar |
| Secret Manager | Sí: 6 versiones de secreto activas al mes |
| Cloud Storage | Sí: 5 GB, solo en `us-east1`, `us-west1` y `us-central1` (no multirregión) |
| **Cloud SQL** | **No.** Solo una prueba de 30 días |

Google exige vincular una cuenta de facturación incluso para usar solo la capa gratuita.

## Decisión
| Pieza | Dónde |
|---|---|
| Aplicación (FastAPI + frontend en la misma imagen) | **Cloud Run**, `us-central1` |
| Base de datos de producción | **Neon**, PostgreSQL administrado con plan gratuito permanente y sin tarjeta (1 GB) |
| Imágenes | Artifact Registry `us-central1`, repositorio `trackoc` |
| Secretos | Secret Manager, réplica solo en `us-central1` |
| Desarrollo | PostgreSQL 18 local |

## Alternativas consideradas
| Alternativa | Por qué se descartó |
|---|---|
| Cloud SQL | No tiene capa gratuita |
| Firebase Hosting + backend y base en el PC de desarrollo | El "servidor" sería el portátil: no está disponible cuando está apagado y obliga a exponer el PC a internet con un túnel. No cumple con un servidor gratuito |
| Firebase Functions / App Hosting | Requieren el plan de pago Blaze |
| VM e2-micro gratuita con PostgreSQL dentro | Hay que administrar el sistema operativo, los parches y los respaldos; más riesgo operativo y de costo (IP externa, tráfico) |
| Supabase gratuito | Pausa el proyecto tras 7 días sin uso; el instructor podría encontrarlo apagado |

## Protecciones de costo
1. **Cloud Run:** `--max-instances=1` (techo duro de cómputo) y `--min-instances=0` (sin consumo cuando no hay visitas). Facturación por solicitud, que es la que cubre la capa gratuita.
2. **Región `us-central1`** para todo, dentro de la capa gratuita.
3. **Artifact Registry:** política de limpieza que conserva las 3 imágenes más recientes y borra el resto (imagen de unos 72 MB).
4. **Cloud Build** sube el código a un bucket **regional** propio (`gs://trackoc-sena-build`, `us-central1`) con borrado automático a 1 día. El bucket por defecto de Cloud Build es multirregional y no entra en la capa gratuita.
5. **Presupuesto con alertas:** COP 4.000 al mes, con avisos al 1 % (COP 40), 25 %, 50 %, 100 % y al 100 % proyectado. Las alertas avisan; **no** detienen el gasto, por eso existen las protecciones 1 a 4.
6. **No se activa ningún servicio sin capa gratuita:** ni Cloud SQL, ni balanceadores, ni IPs estáticas.

## Consecuencias
- **A favor:** Costo esperado: **0**. El tráfico de un proyecto académico está varios órdenes de magnitud por debajo de los límites.
- **A favor:** PostgreSQL en todos los ambientes, como exige [ADR-001](ADR-001-postgresql-unico-motor.md).
- **A favor:** HTTPS automático en la URL de Cloud Run.
- **En contra:** **Arranque en frío:** con 0 instancias mínimas, la primera visita después de un rato tarda unos segundos. Neon también suspende la base tras 5 minutos sin uso (alrededor de 1 s para despertar). Antes de la demo se abre la app una vez para "calentarla".
- **En contra:** La base de producción vive fuera de Google Cloud (Neon). La latencia entre regiones de Estados Unidos es baja, pero existe.
- **En contra:** Si algún día se supera la capa gratuita, Google cobra la diferencia a la cuenta "Pago de Firebase". Las alertas de presupuesto lo avisan desde COP 40.

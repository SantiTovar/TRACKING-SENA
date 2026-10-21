# Documentación del proyecto — TrackOC Empresarial

Índice de la documentación técnica y de proceso. Cada carpeta tiene un único propósito.

| Carpeta / archivo | Contenido |
|---|---|
| [`bitacora_desarrollo.md`](bitacora_desarrollo.md) | Registro cronológico de lo que se hizo, cuándo y por qué |
| [`decisiones/`](decisiones/README.md) | Registros de decisiones de arquitectura (ADR): qué se decidió, alternativas y consecuencias |
| [`entorno/`](entorno/) | Guías para preparar el ambiente de desarrollo (base de datos, Python, herramientas) |

Documentos en la raíz del repositorio:

| Archivo | Contenido |
|---|---|
| [`../README.md`](../README.md) | Presentación del proyecto, instalación rápida y API |
| [`../INSTRUCCIONES_EJECUCION.md`](../INSTRUCCIONES_EJECUCION.md) | Pasos detallados para ejecutar la aplicación |
| [`../PLAN_TRABAJO_SUSTENTACION.md`](../PLAN_TRABAJO_SUSTENTACION.md) | Plan de trabajo hasta la sustentación (6 dic 2026) |
| [`../REVISION_ARQUITECTURA_EXPOSICION_SENA.md`](../REVISION_ARQUITECTURA_EXPOSICION_SENA.md) | Auditorías técnicas y su historial de calificación |
| [`../modelo_relacional_sena.md`](../modelo_relacional_sena.md) | Modelo relacional, cardinalidad y normalización |
| [`../creacion_modelo_relacional_sena.md`](../creacion_modelo_relacional_sena.md) | Diseño del modelo (DBML/DDL) |

> **Regla del repositorio:** ningún documento contiene contraseñas, claves ni tokens. Los secretos viven solo en `.env` (excluido de Git) o en el gestor de secretos del ambiente.

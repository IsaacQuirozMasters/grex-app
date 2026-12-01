# Grex

App móvil de organización y cuidado para iglesias: calendario de cultos y
puestos, roles de limpieza y talentos, avisos de inasistencia, anuncios y una
agenda pública para oyentes. *Grex* es «rebaño» en latín: de ahí vienen
«congregación» y la «grey» de 1 Pedro 5:2.

Principio de diseño: **cuidar, no vigilar**. Lo privado (motivos de
inasistencia, si alguien ya hizo su tarea, quién cubre un ayuno) solo lo ve
quien lo necesita.

## Qué hay en este repositorio

| Carpeta | Qué es |
|---|---|
| [`servidor/`](servidor/) | API y panel web del pastor. Django + Django REST Framework + PostgreSQL. |
| [`android/`](android/) | App para los miembros. Kotlin + Jetpack Compose. |
| [`docs/`](docs/) | Decisiones del proyecto y reglas de permisos. Léelas antes de cambiar algo importante. |

Cada carpeta tiene su propio README con los pasos para ponerla a andar.

## Por dónde empezar

1. Lee [`docs/DECISIONES.md`](docs/DECISIONES.md) y [`docs/PERMISOS.md`](docs/PERMISOS.md).
2. Arranca el servidor con datos de prueba ([`servidor/README.md`](servidor/README.md)).
3. Abre la app en Android Studio ([`android/README.md`](android/README.md)).

## Estado

- **Fase 1** (en curso): servidor terminado con pruebas; app de Android con
  todas las pantallas de miembro. Ya compila y pasan las pruebas de `core`;
  falta probarla en un emulador o teléfono.
- **Fase 2** (en mockup): visitas, Activa2, seguimiento, servir, peticiones
  de oración con moderador y retroalimentación anónima.

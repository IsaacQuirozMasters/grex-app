"""Envío de notificaciones a los celulares.

Todo el código llama a `enviar(...)` y no sabe cómo se entregan. El modo se
elige con NOTIFICACIONES_BACKEND en la configuración:

- "consola": solo las escribe en el registro. Sirve para desarrollar.
- "fcm": las envía con Firebase Cloud Messaging. Necesita el paquete
  `firebase-admin` y la ruta al JSON de la cuenta de servicio en
  FCM_CREDENCIALES. Este modo todavía no se ha probado con un proyecto real
  de Firebase: hay que probarlo cuando exista la app de Android.
"""

import logging

from django.conf import settings

registro = logging.getLogger("notificaciones")

_app_firebase = None


def _tokens_de(usuarios):
    from .models import Dispositivo

    return list(Dispositivo.objects.filter(usuario__in=usuarios).values_list("token", flat=True))


def _enviar_por_fcm(tokens, titulo, mensaje, datos):
    global _app_firebase
    import firebase_admin  # se importa aquí para que solo haga falta en el servidor
    from firebase_admin import credentials, messaging

    if _app_firebase is None:
        _app_firebase = firebase_admin.initialize_app(credentials.Certificate(settings.FCM_CREDENCIALES))
    # FCM acepta hasta 500 tokens por envío.
    for i in range(0, len(tokens), 500):
        messaging.send_each_for_multicast(
            messaging.MulticastMessage(
                tokens=tokens[i : i + 500],
                notification=messaging.Notification(title=titulo, body=mensaje),
                data={k: str(v) for k, v in (datos or {}).items()},
            ),
            app=_app_firebase,
        )


def enviar(usuarios, titulo, mensaje, datos=None):
    """Manda una notificación a una lista (o consulta) de personas.

    Nunca debe tumbar la petición que la llama: si falla, se registra y ya.
    """
    usuarios = list(usuarios)
    if not usuarios:
        return 0
    try:
        if settings.NOTIFICACIONES_BACKEND == "fcm":
            tokens = _tokens_de(usuarios)
            if tokens:
                _enviar_por_fcm(tokens, titulo, mensaje, datos)
        else:
            nombres = ", ".join(str(u) for u in usuarios[:5])
            extra = f" y {len(usuarios) - 5} más" if len(usuarios) > 5 else ""
            registro.info("Notificación para %s%s: %s · %s", nombres, extra, titulo, mensaje)
    except Exception:  # noqa: BLE001 - una notificación fallida no debe romper nada
        registro.exception("No se pudo enviar la notificación «%s»", titulo)
        return 0
    return len(usuarios)

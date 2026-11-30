"""Piezas comunes que usan todas las demás apps."""

from django.db import models


class ModeloDeIglesia(models.Model):
    """Base para todo lo que pertenece a una sola iglesia.

    La app está pensada para varias iglesias desde el inicio (decisión D-004).
    Cada registro que hereda de aquí lleva su iglesia, y todas las vistas
    filtran por la iglesia del usuario. Así una iglesia nunca ve datos de otra.
    """

    iglesia = models.ForeignKey(
        "iglesias.Iglesia",
        on_delete=models.CASCADE,
        related_name="+",
        verbose_name="iglesia",
    )
    creado = models.DateTimeField("creado", auto_now_add=True)
    actualizado = models.DateTimeField("actualizado", auto_now=True)

    class Meta:
        abstract = True

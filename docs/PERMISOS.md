# Quién puede ver y hacer cada cosa

Principio de toda la app: **cuidar, no vigilar**. Lo que hace cada persona lo
ven ella y quien la cuida directamente, no toda la iglesia.

Todas estas reglas se aplican en el servidor (`nucleo/permisos.py` y las vistas
de cada app) y tienen pruebas automáticas. Si cambias una, cambia también su
prueba y esta tabla.

**Pastores** = pastor y copastor. **Líder** = líder del ministerio de que se
trate (por ejemplo, la líder de limpieza para los turnos de limpieza, o el
líder del ministerio que organiza un evento).

| Qué | Oyente (sin cuenta) | Miembro | Líder | Pastores |
|---|---|---|---|---|
| Horario y título de los eventos | Solo los marcados como visibles | Sí | Sí | Sí |
| Puestos del culto y quién los tiene | No | Sí | Sí | Sí |
| Confirmar o pedir cambio de un puesto | No | Solo el suyo | Solo el suyo | Solo el suyo |
| Reasignar un puesto | No | No | Del ministerio que organiza | Sí |
| Avisos de inasistencia (motivo y comentario) | No | Solo los suyos | Los de eventos de su ministerio | Todos |
| A quién le toca cada turno de limpieza o talento, y qué cocinará | No | Sí | Sí | Sí |
| Si un turno ya se hizo | No | Solo el suyo | Los de su ministerio | Todos |
| Repartir, cambiar o copiar turnos | No | No | Los de su ministerio | Sí |
| Ayunos: cuántos turnos están cubiertos | No | Sí | Sí | Sí |
| Ayunos: quién tomó cada turno | No | Solo los suyos | Del ministerio que organiza | Sí |
| Cumpleaños | No | Solo de quien decidió mostrarlo | Igual | Igual |
| Anuncios | Solo los de toda la iglesia marcados para oyentes | De toda la iglesia y de sus ministerios | Igual, más los que publicó | Todos |
| Publicar anuncios | No | No | Solo para sus ministerios | Para cualquiera |
| Aprobar cuentas nuevas | No | No | No | Sí |
| Datos de otra iglesia | No | No | No | No |

Notas:

- Una cuenta nueva no ve nada hasta que un pastor la aprueba. Solo puede
  consultar `/api/yo/` para saber que sigue en revisión.
- Una cuenta que no pertenece a ninguna iglesia, como el administrador
  técnico (superusuario), tampoco ve nada en la API, y el servidor se lo dice
  con un mensaje propio. Para probar la app se usa una cuenta de iglesia.
- Las notificaciones de un aviso de inasistencia nunca incluyen el motivo.
- En el panel web, cada pastor ve solo su iglesia. Solo el superusuario (el
  administrador técnico) ve todas.
- La bitácora (historial) de cambios no guarda contraseñas.

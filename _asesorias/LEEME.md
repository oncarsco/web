# Dictámenes de las asesorías de compra (estándar de OnCars)

Todo análisis de carros para un cliente de asesoría termina en este dictamen. No se arma un formato distinto.

- La asesoría vive en OnCars OS, vista **Asesorías** (colección `asesorias`): cliente, plan, etapa, perfil y carros con precio
  pedido, valor de mercado y checklist (Bien / Revisar / Riesgo, con el costo de lo que hay que arreglar).
- Cuando el equipo toca **Pedir dictamen a Claude**, `dictamen.estado` queda en `pendiente`.
- Claude lee el documento `asesorias/<id>` y lo guarda tal cual en la carpeta privada (`DICT_DATOS`, por defecto
  `_asesorias/datos/`, ignorada por git). Luego corre `python3 _asesorias/desde_os.py <archivo>`:
  - 1 carro: `dictamen.py` (2 páginas).
  - 2 o más: `comparativo.py` (2 páginas de comparación y, detrás, el dictamen de cada carro).
- Claude entrega el PDF a Diego, y en OnCars OS deja `dictamen = {estado:'listo', listo:<fecha>, resumen:<veredicto en una línea>}`.
- Los PDF de clientes nunca se suben a este repositorio público.

Reglas (iguales en `dictamen.py` y en la vista Asesorías de OnCars OS):
precio justo = valor de mercado (mediana de comparables ajustados) menos el costo de lo que hay que arreglar.
Es el mismo para quien compra y para quien vende. Comprar hasta 3 % sobre el precio justo; Negociar hasta 12 %;
más que eso, No comprar a ese precio; cualquier punto en Riesgo, No comprar.
Si el carro es del inventario de OnCars, el dictamen lo dice: OnCars cobra su comisión al dueño, y por eso abona
$400.000 de la Asesoría de compra.

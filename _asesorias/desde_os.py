"""Genera el dictamen (o el comparativo) de una asesoría guardada en OnCars OS.

Uso:  python3 _asesorias/desde_os.py ruta/a/asesoria.json
El archivo es el documento asesorias/<id> de OnCars OS tal cual (montos en pesos), guardado en la carpeta privada
DICT_DATOS. Escribe allí los casos en el formato de dictamen.py (millones) y genera el PDF: un dictamen si hay un
carro; el comparativo con los dictámenes detrás si hay varios. Las reglas son las mismas de la vista Asesorías.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dictamen as dc, comparativo as cp

NIVELES = {'revision': 'Revisión de un carro', 'compra': 'Asesoría de compra', 'conseguimos': 'Te lo conseguimos'}
CHECK = {'historial': [('reclamaciones', 'Reclamaciones a aseguradoras'), ('km', 'Kilometraje reportado'), ('duenos', 'Número de dueños'), ('hurto', 'Reporte de hurto')],
         'papeles': [('prenda', 'Prenda o limitaciones'), ('coinciden', 'Placa, motor y VIN coinciden'), ('soat', 'SOAT y técnico-mecánica'), ('impuesto', 'Impuesto vehicular'), ('comparendos', 'Comparendos del propietario')],
         'revision': [('carroceria', 'Carrocería y pintura'), ('llantas', 'Llantas'), ('interior', 'Interior y tablero'), ('motor', 'Motor'), ('manejo', 'Prueba de manejo')]}
DEF = {'ok': 'Sin novedades.', 'alerta': 'Hay que revisarlo.', 'riesgo': 'Encontramos un problema.'}
M = lambda v: round(float(v) / 1e6, 2) if v else None

def caso(A, o, i, fecha):
    its = o.get('items') or {}
    sec = {s: [{'item': l, 'estado': its[k]['estado'], 'detalle': its[k].get('detalle') or DEF[its[k]['estado']],
                **({'costo': M(its[k]['costo']), 'ajuste': its[k].get('ajuste') or ''} if its[k]['estado'] == 'alerta' and its[k].get('costo') else {})}
               for k, l in L if its.get(k, {}).get('estado')] for s, L in CHECK.items()}
    m = o.get('mercado') or {}
    X = {'id': f"{A['id']}-{i+1}", 'fecha': fecha, 'cliente': A.get('cliente') or 'Cliente', 'nivel': NIVELES.get(A.get('nivel'), 'Asesoría de compra'),
         'deOnCars': bool(o.get('deOnCars')),
         'carro': {k: o.get(k) for k in ('marca', 'modelo', 'version', 'anio', 'transmision', 'combustible', 'ciudad')} | {'km': int(o.get('km') or 0)},
         'precioPedido': M(o['precio']), 'mercado': {'n': m.get('n') or 0, 'a25': M(m.get('a25')) or M(m['med']), 'med': M(m['med']), 'a75': M(m.get('a75')) or M(m['med']), 'c': []},
         **sec, 'argumentos': o.get('argumentos') or [], 'pasos': o.get('pasos') or []}
    V = dc.veredicto(X)
    if not X['argumentos']:
        X['argumentos'] = [f"El valor de mercado de este carro es {dc.mill(V['mercado'])}: carros comparables se publican entre {dc.mill(X['mercado']['a25'])} y {dc.mill(X['mercado']['a75'])}."]
        X['argumentos'] += [f"{n}: {dc.mill(c)}. Descontar ese costo es justo para los dos." for n, c in V['ajustes']]
        if V['v'] == 'Negociar': X['argumentos'].append(f"Con eso, un precio justo es {dc.mill(V['justo'])}. Se lo explicamos al vendedor con este mismo dictamen.")
        if V['v'].startswith('No comprar'): X['argumentos'] = [V['razon']]
    if not X['pasos']:
        X['pasos'] = (['Seguimos con la siguiente opción.'] if V['v'].startswith('No comprar') else
                      ['Te acompañamos a hacer la oferta. Si el vendedor acepta, coordinamos el peritaje antes de pagar.' if V['v'] == 'Negociar' else 'Si es tu opción, coordinamos el peritaje y el traspaso.',
                       'Antes de entregar el dinero confirmamos que el traspaso quede radicado a tu nombre.',
                       'Si quieres, te cotizamos el crédito y el seguro con nuestros aliados para que compares.'])
    return X

def generar(path, fecha=None):
    A = json.load(open(path)); fecha = fecha or __import__('datetime').date.today().isoformat()
    base = dc.D + 'casos/' + A['id'] + '/'; os.makedirs(base, exist_ok=True)
    C = [o for o in A.get('carros') or [] if o.get('precio') and (o.get('mercado') or {}).get('med')]
    if not C: return {'ok': False, 'error': 'Ningún carro tiene precio pedido y valor de mercado'}
    rutas = []
    for i, o in enumerate(C):
        X = caso(A, o, i, fecha); r = base + f'carro-{i+1}.json'; json.dump(X, open(r, 'w'), ensure_ascii=False, indent=1); rutas.append(r)
    if len(C) == 1:
        res = dc.generar(rutas[0]); return {**res, 'tipo': 'dictamen'}
    P = A.get('perfil') or {}
    comp = {'id': A['id'], 'fecha': fecha, 'cliente': A.get('cliente') or 'Cliente', 'nivel': NIVELES.get(A.get('nivel'), 'Asesoría de compra'),
            'perfil': {'presupuesto': M(P.get('presupuesto')) or 1e9, 'pago': P.get('pago') or '', 'uso': P.get('uso') or '', 'prioridades': [x.strip() for x in (P.get('prioridades') or '').split(',') if x.strip()]},
            'opciones': [{'caso': os.path.basename(r), 'encaje': int(o.get('encaje') or 3), 'nota': o.get('nota') or ''} for r, o in zip(rutas, C)], 'pasos': A.get('pasos') or []}
    if A.get('recomendado') not in (None, ''): comp['recomendado'] = int(A['recomendado'])
    if A.get('porque'): comp['porque'] = A['porque']
    cr = base + 'comparativo.json'; json.dump(comp, open(cr, 'w'), ensure_ascii=False, indent=1)
    res = cp.generar(cr); return {**res, 'tipo': 'comparativo'}

if __name__ == '__main__':
    for f in sys.argv[1:]: print(json.dumps(generar(f), ensure_ascii=False))

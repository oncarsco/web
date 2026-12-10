"""Dictamen OnCars: el entregable de las asesorías de compra.

Uso:  python3 _asesorias/dictamen.py ruta/al/caso.json [más casos...]
Los datos de cada cliente viven fuera del repositorio (carpeta DICT_DATOS, por defecto _asesorias/datos/, ignorada
por git). El PDF sale en DICT_DATOS/salida/ y se envía al cliente por WhatsApp: nunca se publica en la web.
Montos en millones de pesos (98.5 = $98.500.000). Ver ejemplo.json para la estructura.
"""
import json, os, sys, base64, html, subprocess, datetime, unicodedata, re, statistics

B = os.path.dirname(os.path.abspath(__file__)) + '/'; R = os.path.dirname(B.rstrip('/')) + '/'
A = R + '_ig/assets/'
D = os.environ.get('DICT_DATOS', B + 'datos/').rstrip('/') + '/'
MESES = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode()
e = html.escape

# Reglas del veredicto (propuesta para validar entre los socios).
# El precio justo es el mismo para quien compra y para quien vende: lo que paga el mercado por este carro en su estado
# real. Parte de la mediana de los comparables y descuenta solo lo que cuesta arreglar lo que encontramos (campo "costo"
# de cada punto en Revisar). No hay una oferta aparte más baja.
UMBRAL_COMPRAR = 0.03   # hasta 3 % sobre el precio justo: comprar
UMBRAL_NEGOCIAR = 0.12  # hasta 12 % sobre el precio justo: negociar; más que eso: no comprar a ese precio

def mill(v): return '$' + f"{round(v * 1e6):,}".replace(',', '.')
def km(v): return f"{v:,}".replace(',', '.') + ' km'
def flarga(f): y, m, d = map(int, f.split('-')); return f'{d} de {MESES[m-1]} de {y}'
def pct(v): return (f'{v*100:.1f}'.rstrip('0').rstrip('.')).replace('.', ',') + ' %'

ESTADO = {'ok': ('Bien', 'ok'), 'alerta': ('Revisar', 'al'), 'riesgo': ('Riesgo', 'rg')}

def veredicto(X):
    m = X['mercado']; p = X['precioPedido']
    mercado = m['med']
    items = X.get('historial', []) + X.get('papeles', []) + X.get('revision', [])
    riesgos = [i for i in items if i['estado'] == 'riesgo']
    alertas = [i for i in items if i['estado'] == 'alerta']
    ajustes = [(i.get('ajuste') or i['item'], i['costo']) for i in alertas if i.get('costo')]
    justo = X.get('precioJusto') or round(mercado - sum(c for _, c in ajustes), 2)
    dif = (p - justo) / justo
    porque = 'el valor de mercado' + (' menos ' + ' y '.join(f"{n[0].lower() + n[1:]} ({mill(c)})" for n, c in ajustes) if ajustes else '')
    if riesgos:
        v = 'No comprar'
        linea = 'No recomendamos seguir con este carro.'
        d0 = riesgos[0]['detalle']; razon = f"{riesgos[0]['item']}: {d0[0].lower() + d0[1:]}"
    elif dif <= UMBRAL_COMPRAR:
        v = 'Comprar'
        linea = f'El precio pedido, {mill(p)}, es justo.'
        razon = ('Está en línea con el mercado' if dif >= -0.002 else f'Está {mill(justo - p)} por debajo del precio justo') + \
                (' y no encontramos nada que haya que arreglar.' if not alertas else '. Lo que encontramos ya está reflejado en ese valor.')
    elif dif <= UMBRAL_NEGOCIAR:
        v = 'Negociar'
        linea = f'Un precio justo para los dos es {mill(justo)}.'
        razon = f'Es {porque}. Hoy piden {mill(p - justo)} más ({pct(dif)}).'
    else:
        v = 'No comprar a ese precio'
        linea = f'Solo vale la pena si el precio baja a {mill(justo)}.'
        razon = f'Es {porque}. Hoy piden {mill(p - justo)} más ({pct(dif)}), demasiado para cerrar la diferencia negociando.'
    v = X.get('veredicto') or v
    if X.get('razon'): razon = X['razon']
    return {'v': v, 'linea': linea, 'razon': razon, 'mercado': mercado, 'justo': justo, 'dif': dif,
            'ajustes': ajustes, 'riesgos': len(riesgos), 'alertas': len(alertas)}

def tabla(items):
    filas = ''.join(f"<tr><td>{e(i['item'])}</td><td><span class='st {ESTADO[i['estado']][1]}'>{ESTADO[i['estado']][0]}</span></td><td>{e(i['detalle'])}</td></tr>" for i in items)
    return f"<table class='chk'><tr><th style='width:52mm'>Qué revisamos</th><th style='width:20mm'>Estado</th><th>Lo que encontramos</th></tr>{filas}</table>"

def resumen(items):
    n = {k: sum(1 for i in items if i['estado'] == k) for k in ESTADO}
    return ' · '.join(f"{n[k]} {ESTADO[k][0].lower()}" for k in ESTADO if n[k]) or 'Sin datos'

def pagina(X):
    c = X['carro']; m = X['mercado']; p = X['precioPedido']
    V = veredicto(X); v, razon, justo, dif, mercado = V['v'], V['razon'], V['justo'], V['dif'], V['mercado']
    clase = 'buy' if v == 'Comprar' else ('neg' if v == 'Negociar' else 'no')
    titulo = f"{c['marca']} {c['modelo']} {c['anio']}"
    info = ' · '.join(x for x in [c.get('version'), km(c['km']), c.get('transmision'), c.get('combustible'), c.get('ciudad')] if x)
    # escala de precio
    pts = [p, justo, mercado, m['a25'], m['a75']]
    lo, hi = min(pts) * 0.97, max(pts) * 1.03
    Xp = lambda val: (val - lo) / (hi - lo) * 100
    marks = (f"<div class='band' style='left:{Xp(m['a25']):.1f}%;width:{Xp(m['a75'])-Xp(m['a25']):.1f}%'></div>"
             f"<div class='mk cur' style='left:{Xp(p):.1f}%'><span>Precio pedido<br><b>{mill(p)}</b></span></div>"
             f"<div class='mk fair' style='left:{Xp(justo):.1f}%'><span>Precio justo para este carro<br><b>{mill(justo)}</b></span></div>")
    if abs(mercado - justo) > 0.05:
        marks += f"<div class='mk off' style='left:{Xp(mercado):.1f}%'><span>Valor de mercado<br><b>{mill(mercado)}</b></span></div>"
    lineaof = V['linea']
    aj = ''.join(f"<div><span>{e(n)}</span><b>−{mill(c)}</b></div>" for n, c in V['ajustes'])
    oncars = X.get('deOnCars')
    hist, pap, rev = X.get('historial', []), X.get('papeles', []), X.get('revision', [])
    comps = ''.join(f"<tr><td>{e(x['version'])}</td><td>{x['anio']}</td><td>{km(x['km'])}</td><td>{e(x['ciudad'])}</td><td class=n>{mill(x['precio'])}</td></tr>" for x in m.get('c', [])[:8])
    args = ''.join(f'<li>{e(a)}</li>' for a in X.get('argumentos', []))
    pasos = ''.join(f'<li>{e(a)}</li>' for a in X.get('pasos', []))
    logo = b64(A + 'logo.png')
    fonts = (f"@font-face{{font-family:Mich;src:url(data:font/ttf;base64,{b64(A+'Michroma-Regular.ttf')})}}"
             f"@font-face{{font-family:Bric;src:url(data:font/ttf;base64,{b64(A+'Bricolage.ttf')})}}")
    sig = 'Algunos buscan simplemente un carro, pero otros, buscan tomar decisiones inteligentes. Si ese es tu caso, hablemos.'
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>{fonts}
@page{{size:A4;margin:0}}*{{box-sizing:border-box}}body{{margin:0;font:10.5pt/1.45 Bric,sans-serif;color:#0D0D0D;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.pg{{width:210mm;height:297mm;position:relative;overflow:hidden}}
header{{background:#0D0D0D;color:#fff;padding:12mm 14mm 9mm;display:flex;justify-content:space-between;align-items:flex-end}}header img{{height:15mm}}
header .r{{text-align:right;font-size:8.5pt;color:#BFBFBF}}header .r b{{display:block;font:9.5pt Mich;color:#F5C643;letter-spacing:.5px;margin-bottom:1mm}}
header.sm{{padding:7mm 14mm 6mm}}header.sm img{{height:10mm}}
.car{{padding:7mm 14mm 0}}h1{{font:17pt/1.2 Mich;margin:0 0 1.5mm}}.meta{{color:#595959;font-size:9.5pt}}.for{{font-size:9pt;color:#595959;margin-top:1mm}}
.row{{display:flex;gap:5mm;padding:5mm 14mm 0}}
.verdict{{flex:1.2;background:#0D0D0D;color:#fff;border-radius:3mm;padding:5mm 6mm;border-left:2.2mm solid #F5C643}}
.verdict.buy{{border-left-color:#BFBFBF}}.verdict.no{{border-left-color:#C0392B}}
.lbl{{font-size:8pt;color:#BFBFBF;text-transform:uppercase;letter-spacing:.8px}}
.big{{font:19pt/1.2 Mich;color:#F5C643;margin:1.5mm 0}}.verdict.buy .big{{color:#fff}}.verdict.no .big{{color:#FF8A7A}}
.of{{font-size:10pt;font-weight:700;color:#fff;margin-bottom:1.5mm}}.sub{{font-size:9pt;color:#D9D9D9}}
.facts{{flex:1;border:.3mm solid #D9D9D9;border-radius:3mm;padding:4mm 5mm;font-size:9pt}}
.facts div{{display:flex;justify-content:space-between;gap:3mm;padding:1.1mm 0;border-bottom:.2mm solid #EEE}}.facts div:last-child{{border:0}}.facts b{{white-space:nowrap}}.facts .tot{{border-top:.4mm solid #0D0D0D;font-weight:700}}
h2{{font:9.5pt Mich;letter-spacing:.4px;margin:0 0 2.5mm}}.sec{{padding:6mm 14mm 0}}
.scale{{position:relative;height:36mm;margin:2mm 3mm 0}}.axis{{position:absolute;top:12mm;left:0;right:0;height:1.2mm;background:#E6E6E6;border-radius:1mm}}
.band{{position:absolute;top:10.6mm;height:4mm;background:#F5C643;opacity:.55;border-radius:1mm}}
.mk{{position:absolute;top:8.5mm;width:0;height:7.5mm;border-left:.6mm solid #0D0D0D}}
.mk span{{position:absolute;transform:translateX(-50%);white-space:nowrap;font-size:7.5pt;text-align:center;color:#595959;line-height:1.2}}.mk b{{color:#0D0D0D;font-size:8pt}}
.cur span{{top:-8.2mm}}.fair span{{top:8.6mm}}.fair{{border-left:.9mm solid #B8860B}}.fair b{{color:#8A6500}}.off{{border-left:.6mm dashed #8A8A8A}}.off span{{top:-8.2mm}}
.leg{{font-size:7.5pt;color:#595959;margin:1mm 3mm 0}}.leg i{{display:inline-block;width:6mm;height:2.5mm;background:#F5C643;opacity:.55;vertical-align:middle;margin-right:1.5mm;border-radius:.5mm}}
.sum{{display:flex;gap:3mm}}.sum div{{flex:1;border:.3mm solid #D9D9D9;border-radius:2.5mm;padding:3mm 3.5mm}}.sum b{{display:block;font:8.5pt Mich;margin-bottom:1mm}}.sum span{{font-size:9pt;color:#333}}
.why{{font-size:9.2pt;color:#333;margin:0;padding-left:5mm}}.why li{{margin-bottom:1.2mm}}
table{{width:100%;border-collapse:collapse;font-size:8.6pt}}th{{text-align:left;font-weight:600;color:#595959;font-size:7.6pt;text-transform:uppercase;letter-spacing:.5px;border-bottom:.4mm solid #0D0D0D;padding:1.2mm 1.5mm}}
td{{padding:1.3mm 1.5mm;border-bottom:.2mm solid #E6E6E6;vertical-align:top}}td.n,th.n{{text-align:right;white-space:nowrap;font-weight:600}}
.st{{display:inline-block;border-radius:1mm;padding:.3mm 1.8mm;font-size:7.6pt;font-weight:700}}.st.ok{{background:#EDEDED;color:#0D0D0D}}.st.al{{background:#F5C643;color:#0D0D0D}}.st.rg{{background:#C0392B;color:#fff}}
.method{{position:absolute;bottom:21mm;left:14mm;right:14mm;font-size:7.1pt;color:#7A7A7A;line-height:1.35}}
footer{{position:absolute;bottom:0;left:0;right:0;background:#0D0D0D;color:#BFBFBF;padding:5mm 14mm;font-size:8pt;display:flex;justify-content:space-between;align-items:center;gap:8mm}}
footer.mini{{padding:3mm 14mm;font-size:7.5pt}}footer .sig{{color:#fff;font-size:9pt;max-width:120mm}}footer .ct{{text-align:right;white-space:nowrap}}footer .ct b{{color:#F5C643}}
</style></head><body>
<div class="pg"><header><img src="data:image/png;base64,{logo}"><div class="r"><b>DICTAMEN ONCARS</b>Medellín, {flarga(X['fecha'])} · N.º {e(X['id'])}</div></header>
<div class="car"><h1>{e(titulo)}</h1><div class="meta">{e(info)}</div><div class="for">Preparado para {e(X['cliente'])} · {e(X['nivel'])}</div></div>
<div class="row"><div class="verdict {clase}"><div class="lbl">Nuestro veredicto</div><div class="big">{e(v.upper())}</div><div class="of">{e(lineaof)}</div><div class="sub">{e(razon)}</div></div>
<div class="facts"><div><span>Valor de mercado</span><b>{mill(mercado)}</b></div>{aj}
<div class="tot"><span>Precio justo para este carro</span><b>{mill(justo)}</b></div><div><span>Precio pedido</span><b>{mill(p)}</b></div>
<div><span>Diferencia</span><b>{(mill(p - justo) + ' más') if p - justo > 0.004 else ((mill(justo - p) + ' menos') if justo - p > 0.004 else 'Ninguna')}</b></div><div><span>Comparables analizados</span><b>{m['n']}</b></div></div></div>
<div class="sec"><h2>EL PRECIO FRENTE AL MERCADO</h2><div class="scale"><div class="axis"></div>{marks}</div>
<div class="leg"><i></i>Rango donde se publica la mitad central de los carros comparables, ajustados al año y kilometraje de este carro. El valor de mercado es el punto medio.</div></div>
<div class="sec"><h2>LO QUE ENCONTRAMOS</h2><div class="sum"><div><b>HISTORIAL</b><span>{resumen(hist)}</span></div><div><b>PAPELES</b><span>{resumen(pap)}</span></div><div><b>REVISIÓN EN PERSONA</b><span>{resumen(rev)}</span></div></div></div>
<div class="sec"><h2>CÓMO NEGOCIARLO</h2><ul class="why">{args}</ul></div>
<div class="sec"><h2>SIGUIENTES PASOS</h2><ul class="why">{pasos}</ul></div>
<footer class="mini"><div>OnCars · Dictamen {e(X['id'])} · {e(titulo)}</div><div class="ct">Página 1 de 2</div></footer></div>
<div class="pg"><header class="sm"><img src="data:image/png;base64,{logo}"><div class="r"><b>{e(titulo.upper())}</b>Detalle del dictamen</div></header>
<div class="sec" style="padding-top:7mm"><h2>HISTORIAL DEL CARRO</h2>{tabla(hist)}</div>
<div class="sec"><h2>PAPELES</h2>{tabla(pap)}</div>
<div class="sec"><h2>REVISIÓN EN PERSONA</h2>{tabla(rev)}</div>
<div class="sec"><h2>CARROS COMPARABLES EN VENTA HOY</h2><table><tr><th>Versión</th><th>Año</th><th>Recorrido</th><th>Ciudad</th><th class=n>Precio</th></tr>{comps}</table></div>
<div class="method">Cómo lo hicimos: precio de mercado con publicaciones activas en Mercado Libre Colombia del mismo modelo y versión, con un año de diferencia como máximo, ajustadas al año y kilometraje de este carro; son precios de publicación, no de cierre. Historial con informe por placa y consultas públicas en RUNT y SIMIT del {flarga(X['fecha'])}. La revisión en persona es visual y de manejo, y no reemplaza un peritaje mecánico. El precio justo es el mismo para quien compra y para quien vende: el valor de mercado menos el costo estimado de lo que hay que arreglar, con cotizaciones de referencia. Este dictamen es una opinión profesional con la información disponible en esa fecha; la decisión de compra es tuya. {'Este carro es del inventario de OnCars: si se vende, OnCars recibe su comisión del dueño, y por eso su precio justo se calcula con el mismo método que el de cualquier otro carro.' if oncars else 'OnCars no recibe comisión de quien vende este carro.'}</div>
<footer><div class="sig">{sig}</div><div class="ct">OnCars · Concesionario virtual<br><b>316 627 9204</b> · oncarsco.com</div></footer></div>
</body></html>"""

def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'\s+', ' ', re.sub(r'[^A-Za-z0-9.\- ]+', ' ', s)).strip()

def generar(path):
    X = json.load(open(path))
    c = X['carro']
    out = D + 'salida/'; os.makedirs(out, exist_ok=True)
    name = f"Dictamen OnCars - {slug(c['marca'] + ' ' + c['modelo'])} {c['anio']} - {slug(X['cliente'])}.pdf"
    tmp = f"/tmp/dict_{slug(X['id']).replace(' ', '_')}.html"
    open(tmp, 'w').write(pagina(X))
    subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={out + name}', 'file://' + tmp], capture_output=True, timeout=120)
    os.remove(tmp)
    v = veredicto(X)
    return {'id': X['id'], 'archivo': out + name, 'ok': os.path.exists(out + name), 'veredicto': v['v'], 'precioJusto': v['justo']}

if __name__ == '__main__':
    for f in sys.argv[1:] or [B + 'ejemplo.json']:
        print(json.dumps(generar(f), ensure_ascii=False))

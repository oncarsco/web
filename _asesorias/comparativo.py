"""Dictamen comparativo OnCars: las 3 opciones de la Asesoría de compra en un solo PDF.

Uso:  python3 _asesorias/comparativo.py ruta/al/comparativo.json
El archivo lista los casos de cada carro (los mismos de dictamen.py, rutas relativas a él), el perfil del cliente y el
encaje de cada opción con lo que busca (de 1 a 5, con una nota). Sale un PDF con 2 páginas de comparación y, detrás,
el dictamen completo de cada carro. Ver ejemplo-comparativo.json.
"""
import json, os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dictamen as dc
from dictamen import mill, km, flarga, e, b64, A, D

def resumen(items):
    n = {k: sum(1 for i in items if i['estado'] == k) for k in dc.ESTADO}
    if n['riesgo']: return f"<span class='st rg'>Riesgo</span> {e(next(i['item'] for i in items if i['estado']=='riesgo'))}"
    if n['alerta']: return f"<span class='st al'>Revisar</span> {e(', '.join(i['item'] for i in items if i['estado']=='alerta'))}"
    return "<span class='st ok'>Bien</span> Sin novedades"

def elegir(op, presupuesto):
    """Recomendada por defecto: no descartada, que quepa en el presupuesto a precio justo, mejor encaje, menor sobreprecio."""
    cand = [i for i, o in enumerate(op) if not o['V']['v'].startswith('No comprar')]
    if not cand: return None
    return sorted(cand, key=lambda i: (op[i]['V']['justo'] > presupuesto, -op[i]['encaje'], op[i]['V']['dif']))[0]

def html(C, op, rec):
    P = C['perfil']; pres = P['presupuesto']
    nombre = lambda o: f"{o['X']['carro']['marca']} {o['X']['carro']['modelo']} {o['X']['carro']['anio']}"
    cols = ''.join(f"<th class='{'rec' if i == rec else ''}'>{'<span class=tag>RECOMENDADA</span>' if i == rec else '<span class=tag2>OPCIÓN ' + str(i+1) + '</span>'}<br>{e(nombre(o))}</th>" for i, o in enumerate(op))
    def fila(t, f): return f"<tr><td class=k>{t}</td>" + ''.join(f"<td class='{'rec' if i == rec else ''}'>{f(o)}</td>" for i, o in enumerate(op)) + "</tr>"
    def dif(o):
        d = o['X']['precioPedido'] - o['V']['justo']
        return f"{mill(d)} más" if d > 0.004 else (f"{mill(-d)} menos" if d < -0.004 else 'Ninguna')
    def cabe(o):
        j = o['V']['justo']
        return 'Sí, a su precio justo' if j <= pres else f"No: se pasa {mill(j - pres)}"
    filas = (fila('Versión y recorrido', lambda o: e(f"{o['X']['carro'].get('version','')} · {km(o['X']['carro']['km'])}"))
             + fila('Precio pedido', lambda o: mill(o['X']['precioPedido']))
             + fila('<b>Precio justo para ese carro</b>', lambda o: f"<b>{mill(o['V']['justo'])}</b>")
             + fila('Diferencia con lo que piden', dif)
             + fila('¿Cabe en tu presupuesto?', cabe)
             + fila('Historial', lambda o: resumen(o['X'].get('historial', [])))
             + fila('Papeles', lambda o: resumen(o['X'].get('papeles', [])))
             + fila('Revisión en persona', lambda o: resumen(o['X'].get('revision', [])))
             + fila('Encaje con lo que buscas', lambda o: f"<b>{o['encaje']} de 5</b><br><span class=nt>{e(o['nota'])}</span>")
             + fila('<b>Veredicto</b>', lambda o: f"<b>{e(o['V']['v'])}</b>"))
    if rec is None:
        rbox = "<div class='lbl'>Nuestra recomendación</div><div class='big'>NINGUNA DE LAS TRES</div><div class='sub'>Ninguna opción pasa la revisión. Seguimos buscando dentro de la vigencia de tu asesoría.</div>"
    else:
        o = op[rec]
        porque = C.get('porque') or (f"Es la que mejor encaja con lo que buscas ({o['encaje']} de 5) y, a su precio justo, "
                                       + ('cabe en tu presupuesto.' if o['V']['justo'] <= pres else 'se acerca más a tu presupuesto.'))
        rbox = (f"<div class='lbl'>Nuestra recomendación</div><div class='big'>{e(nombre(o).upper())}</div>"
                f"<div class='of'>{e(o['V']['linea'])}</div><div class='sub'>{e(porque)}</div>")
    bloques = ''.join(f"<div class='op{' r' if i == rec else ''}'><h3>{e(nombre(o))}</h3><p class='vv'>{e(o['V']['v'])}{' · recomendada' if i == rec else ''}</p>"
                      f"<p>{e(o['V']['linea'])} {e(o['V']['razon'])}</p><p class='nt'>{e(o['nota'])}</p></div>" for i, o in enumerate(op))
    pasos = ''.join(f'<li>{e(p)}</li>' for p in C.get('pasos', []))
    logo = b64(A + 'logo.png')
    fonts = (f"@font-face{{font-family:Mich;src:url(data:font/ttf;base64,{b64(A+'Michroma-Regular.ttf')})}}"
             f"@font-face{{font-family:Bric;src:url(data:font/ttf;base64,{b64(A+'Bricolage.ttf')})}}")
    sig = 'Algunos buscan simplemente un carro, pero otros, buscan tomar decisiones inteligentes. Si ese es tu caso, hablemos.'
    n = len(op)
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>{fonts}
@page{{size:A4;margin:0}}*{{box-sizing:border-box}}body{{margin:0;font:10.5pt/1.45 Bric,sans-serif;color:#0D0D0D;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.pg{{width:210mm;height:297mm;position:relative;overflow:hidden}}
header{{background:#0D0D0D;color:#fff;padding:12mm 14mm 9mm;display:flex;justify-content:space-between;align-items:flex-end}}header img{{height:15mm}}
header .r{{text-align:right;font-size:8.5pt;color:#BFBFBF}}header .r b{{display:block;font:9.5pt Mich;color:#F5C643;letter-spacing:.5px;margin-bottom:1mm}}
header.sm{{padding:7mm 14mm 6mm}}header.sm img{{height:10mm}}
.car{{padding:7mm 14mm 0}}h1{{font:17pt/1.2 Mich;margin:0 0 1.5mm}}.meta{{color:#595959;font-size:9.5pt}}
.sec{{padding:5mm 14mm 0}}h2{{font:9.5pt Mich;letter-spacing:.4px;margin:0 0 2.5mm}}
.perfil{{display:flex;gap:3mm}}.perfil div{{flex:1;border:.3mm solid #D9D9D9;border-radius:2.5mm;padding:2.5mm 3.5mm}}.perfil b{{display:block;font-size:7.6pt;color:#595959;text-transform:uppercase;letter-spacing:.5px}}.perfil span{{font-size:9pt}}
.verdict{{background:#0D0D0D;color:#fff;border-radius:3mm;padding:4.5mm 6mm;border-left:2.2mm solid #F5C643}}
.lbl{{font-size:8pt;color:#BFBFBF;text-transform:uppercase;letter-spacing:.8px}}.big{{font:16pt/1.25 Mich;color:#F5C643;margin:1.2mm 0}}
.of{{font-size:10pt;font-weight:700;margin-bottom:1mm}}.sub{{font-size:9pt;color:#D9D9D9}}
table{{width:100%;border-collapse:collapse;font-size:8.5pt;table-layout:fixed}}
th{{text-align:left;font-size:9pt;padding:2mm 2mm;border-bottom:.4mm solid #0D0D0D;vertical-align:bottom}}th:first-child{{width:36mm}}
th.rec{{border-top:1.2mm solid #F5C643;background:#FFFBEA}}td.rec{{background:#FFFBEA}}
.tag{{font:7pt Mich;color:#8A6500;letter-spacing:.4px}}.tag2{{font:7pt Mich;color:#8A8A8A;letter-spacing:.4px}}
td{{padding:1.7mm 2mm;border-bottom:.2mm solid #E6E6E6;vertical-align:top}}td.k{{color:#595959;font-size:8.2pt}}
.st{{display:inline-block;border-radius:1mm;padding:.2mm 1.6mm;font-size:7.4pt;font-weight:700;margin-right:1mm}}.st.ok{{background:#EDEDED}}.st.al{{background:#F5C643}}.st.rg{{background:#C0392B;color:#fff}}
.nt{{color:#595959;font-size:8pt}}
.ops{{display:flex;flex-direction:column;gap:3mm}}.op{{border:.3mm solid #D9D9D9;border-radius:2.5mm;padding:3.5mm 4.5mm}}.op.r{{border:.5mm solid #F5C643;background:#FFFBEA}}
.op h3{{font:9.5pt Mich;margin:0 0 1mm}}.op p{{margin:0 0 1mm;font-size:9pt}}.op .vv{{font-weight:700}}
.why{{font-size:9.2pt;color:#333;margin:0;padding-left:5mm}}.why li{{margin-bottom:1.2mm}}
.method{{position:absolute;bottom:21mm;left:14mm;right:14mm;font-size:7.1pt;color:#7A7A7A;line-height:1.35}}
footer{{position:absolute;bottom:0;left:0;right:0;background:#0D0D0D;color:#BFBFBF;padding:5mm 14mm;font-size:8pt;display:flex;justify-content:space-between;align-items:center;gap:8mm}}
footer.mini{{padding:3mm 14mm;font-size:7.5pt}}footer .sig{{color:#fff;font-size:9pt;max-width:120mm}}footer .ct{{text-align:right;white-space:nowrap}}footer .ct b{{color:#F5C643}}
</style></head><body>
<div class="pg"><header><img src="data:image/png;base64,{logo}"><div class="r"><b>DICTAMEN COMPARATIVO</b>Medellín, {flarga(C['fecha'])} · N.º {e(C['id'])}</div></header>
<div class="car"><h1>Tus {n} opciones, comparadas</h1><div class="meta">Preparado para {e(C['cliente'])} · {e(C['nivel'])}</div></div>
<div class="sec"><div class="perfil"><div><b>Presupuesto</b><span>{mill(pres)}</span></div><div><b>Forma de pago</b><span>{e(P.get('pago',''))}</span></div>
<div><b>Uso</b><span>{e(P.get('uso',''))}</span></div><div><b>Lo que más te importa</b><span>{e(', '.join(P.get('prioridades', [])))}</span></div></div></div>
<div class="sec"><div class="verdict">{rbox}</div></div>
<div class="sec"><h2>LAS OPCIONES FRENTE A FRENTE</h2><table><tr><th></th>{cols}</tr>{filas}</table></div>
<footer class="mini"><div>OnCars · Dictamen comparativo {e(C['id'])}</div><div class="ct">Página 1 de 2</div></footer></div>
<div class="pg"><header class="sm"><img src="data:image/png;base64,{logo}"><div class="r"><b>DICTAMEN COMPARATIVO</b>Por qué cada opción</div></header>
<div class="sec" style="padding-top:7mm"><h2>POR QUÉ CADA OPCIÓN</h2><div class="ops">{bloques}</div></div>
<div class="sec"><h2>SIGUIENTES PASOS</h2><ul class="why">{pasos}</ul></div>
<div class="sec"><h2>QUÉ VIENE DESPUÉS DE ESTA PÁGINA</h2><p class="why" style="padding:0">El dictamen completo de cada carro, en el mismo orden de la tabla: veredicto, precio frente al mercado, historial, papeles, revisión en persona y carros comparables.</p></div>
<div class="method">Cómo comparamos: el precio justo de cada carro es el mismo para quien compra y para quien vende: su valor de mercado, con publicaciones activas en Mercado Libre Colombia ajustadas al año y kilometraje, menos el costo estimado de lo que hay que arreglar. El encaje con lo que buscas es nuestra lectura de cada carro frente al uso y las prioridades que nos contaste. La decisión de compra es tuya.</div>
<footer><div class="sig">{sig}</div><div class="ct">OnCars · Concesionario virtual<br><b>316 627 9204</b> · oncarsco.com</div></footer></div>
</body></html>"""

def generar(path):
    C = json.load(open(path)); base = os.path.dirname(os.path.abspath(path)) + '/'
    op = []
    for o in C['opciones']:
        X = json.load(open(base + o['caso']))
        op.append({**o, 'X': X, 'V': dc.veredicto(X), 'ruta': base + o['caso']})
    rec = C['recomendado'] if 'recomendado' in C else elegir(op, C['perfil']['presupuesto'])
    out = D + 'salida/'; os.makedirs(out, exist_ok=True)
    tmp = f"/tmp/comp_{dc.slug(C['id']).replace(' ', '_')}"
    open(tmp + '.html', 'w').write(html(C, op, rec))
    subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={tmp}.pdf', f'file://{tmp}.html'], capture_output=True, timeout=120)
    partes = [tmp + '.pdf'] + [dc.generar(o['ruta'])['archivo'] for o in op]
    name = out + f"Dictamen comparativo OnCars - {dc.slug(C['cliente'])}.pdf"
    subprocess.run(['qpdf', '--empty', '--pages', *partes, '--', name], capture_output=True, timeout=60)
    os.remove(tmp + '.html'); os.remove(tmp + '.pdf')
    return {'id': C['id'], 'archivo': name, 'ok': os.path.exists(name), 'recomendada': None if rec is None else op[rec]['X']['id'],
            'veredictos': [o['V']['v'] for o in op]}

if __name__ == '__main__':
    B = os.path.dirname(os.path.abspath(__file__)) + '/'
    for f in sys.argv[1:] or [B + 'ejemplo-comparativo.json']:
        print(json.dumps(generar(f), ensure_ascii=False))

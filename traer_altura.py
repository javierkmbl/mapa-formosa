# Guarda en datos/altura.json las ultimas lecturas horarias del puerto de Formosa.
# Fuente: sensor de la AGP / ANPYN, publicado por https://tecfor.com.ar/puertoformosa/
import csv, io, json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

URL = "https://tecfor.com.ar/puertoformosa/?api=csv&station=formosa&range=7d"
ART = timezone(timedelta(hours=-3))
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "altura.json")


def leer(texto):
    ahora, filas = datetime.now(ART), []
    for f in csv.DictReader(io.StringIO(texto.lstrip("\ufeff")), delimiter=";"):
        try:
            t = datetime.strptime(f["FechaHora"].strip(), "%Y-%m-%d %H:%M:%S").replace(tzinfo=ART)
            h = float(f["Altura_m"].replace(",", "."))
        except (KeyError, ValueError, AttributeError):
            continue
        if 0 < h < 15 and t <= ahora + timedelta(minutes=15):
            filas.append((t, h))
    filas.sort()
    # descarta un salto imposible del sensor (mas de 30 cm respecto de la lectura anterior)
    if len(filas) > 1 and abs(filas[-1][1] - filas[-2][1]) > 0.30:
        filas.pop()
    return filas


if __name__ == "__main__":
    if len(sys.argv) > 1:
        texto = open(sys.argv[1], encoding="utf-8").read()
    else:
        pedido = urllib.request.Request(URL, headers={"User-Agent": "mapa-formosa (copia horaria, no oficial)"})
        texto = urllib.request.urlopen(pedido, timeout=30).read().decode("utf-8")
    filas = leer(texto)
    if not filas:
        sys.exit("Sin lecturas validas: se deja el archivo anterior")
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as s:
        json.dump({"fuente": "AGP / ANPYN, via tecfor.com.ar", "lecturas": [{"medido_en": t.isoformat(), "valor": h} for t, h in filas[-24:]]}, s, indent=1)
    print("Ultima lectura:", filas[-1][0].isoformat(), filas[-1][1])

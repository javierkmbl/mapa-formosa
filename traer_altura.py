# Guarda en datos/altura.json las ultimas lecturas horarias del puerto de Formosa y la lluvia prevista.
# Fuente: sensor de la AGP / ANPYN, publicado por https://tecfor.com.ar/puertoformosa/
# Lluvia: Open-Meteo, https://open-meteo.com/ (CC BY 4.0)
import csv, io, json, os, time, urllib.request
from datetime import datetime, timedelta, timezone

URL = "https://tecfor.com.ar/puertoformosa/?api=csv&station=formosa&range=7d"
LLUVIA = ("https://api.open-meteo.com/v1/forecast?latitude=-26.18&longitude=-58.18&daily=precipitation_sum"
          "&timezone=America%2FArgentina%2FBuenos_Aires&forecast_days=10")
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


def bajar(url):
    for intento in range(3):
        try:
            pedido = urllib.request.Request(url, headers={"User-Agent": "mapa-formosa (copia horaria, no oficial)"})
            return urllib.request.urlopen(pedido, timeout=30).read().decode("utf-8")
        except OSError:
            if intento == 2:
                raise
            time.sleep(15)


def leer_lluvia(texto):
    d = json.loads(texto)["daily"]
    dias = [{"fecha": f, "mm": mm} for f, mm in zip(d["time"], d["precipitation_sum"])]
    if not any(isinstance(x["mm"], (int, float)) for x in dias):
        raise ValueError("sin datos")
    return {"fuente": "Open-Meteo", "leido_en": datetime.now(ART).isoformat(timespec="seconds"), "dias": dias}


def principal():
    # Cada dato va por separado: si uno falla, queda el anterior y el otro se actualiza igual.
    try:
        with open(SALIDA, encoding="utf-8") as s:
            datos = json.load(s)
    except (OSError, ValueError):
        datos = {}
    bien = 0
    try:
        filas = leer(bajar(URL))
        if not filas:
            raise ValueError("sin lecturas validas")
        datos["fuente"] = "AGP / ANPYN, via tecfor.com.ar"
        datos["lecturas"] = [{"medido_en": t.isoformat(), "valor": h} for t, h in filas[-24:]]
        print("Ultima lectura:", filas[-1][0].isoformat(), filas[-1][1])
        bien += 1
    except Exception as e:
        print("::warning::No se pudo leer la altura del rio, queda la anterior:", e)
    try:
        datos["lluvia"] = leer_lluvia(bajar(LLUVIA))
        print("Lluvia prevista:", [x["mm"] for x in datos["lluvia"]["dias"]])
        bien += 1
    except Exception as e:
        print("::warning::No se pudo leer la lluvia prevista, queda la anterior:", e)
    if not bien:
        raise SystemExit("No se pudo leer ningun dato: se deja el archivo anterior")
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as s:
        json.dump(datos, s, indent=1)


if __name__ == "__main__":
    principal()

"""Récords nuevos de SDVX, publicados con un webhook de Discord.

Scores: Kamaitachi. Link al chart y carátula: sdvx.in (respaldo de carátula: FairyJoke).
Usa urllib, que bloquea: el bot lo ejecuta en un hilo aparte. Se configura en .env.
"""
import json
import logging
import os
import time
import unicodedata
import urllib.request

log = logging.getLogger("ritmo")
API = "https://kamai.tachi.ac/api/v1/users/{}/games/sdvx/"
# Discord rechaza el User-Agent por defecto de urllib
HEADERS = {"User-Agent": "sdvx-discord/1.0", "Content-Type": "application/json"}

# dificultad: (letra en sdvx.in, nombre en FairyJoke, color de la barra)
# sdvx.in usa "m" para toda cuarta dificultad: MXM, INF, GRV, HVN, VVD, XCD y NBL
DIFICULTADES = {
    "NOV": ("n", "NOVICE", 0x7B5CD6), "ADV": ("a", "ADVANCED", 0xE0B000),
    "EXH": ("e", "EXHAUST", 0xE04848), "MXM": ("m", "MAXIMUM", 0xD0D0D0),
    "INF": ("m", "INFINITE", 0xD060C0), "GRV": ("m", "GRAVITY", 0xF07820),
    "HVN": ("m", "HEAVENLY", 0x30B0E0), "VVD": ("m", "VIVID", 0xF060A0),
    "XCD": ("m", "EXCEED", 0x4070E0), "ULT": ("u", "ULTIMATE", 0xF0D040),
    "NBL": ("m", "NOVICE", 0x8080F0),  # FairyJoke no conoce NBL
}

# clears que se destacan en el mensaje; el resto sale tal cual (CLEAR, EXCESSIVE CLEAR...)
DESTACADOS = {
    "ULTIMATE CHAIN": "🔗 **ULTIMATE CHAIN**",
    "PERFECT ULTIMATE CHAIN": "👑 **PERFECT ULTIMATE CHAIN**",
}


def usuarios():
    """SDVX_USUARIOS="ana:123,beto" -> {"ana": "123", "beto": ""}. Sin ID de Discord se muestra solo el nombre."""
    pares = (u.partition(":") for u in os.environ.get("SDVX_USUARIOS", "").split(","))
    return {nombre.strip(): uid.strip() for nombre, _, uid in pares if nombre.strip()}


def minimo(nivel):
    """Score mínimo para avisar, según el nivel del chart."""
    n = float(nivel)
    if n >= 20: return 9_400_000  # 940
    if n >= 19: return 9_500_000  # 950
    if n >= 18: return 9_600_000  # 960
    if n >= 17: return 9_700_000  # 970
    return 9_800_000  # 16 o menos: 980


def pedir(url, datos=None):
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    req = urllib.request.Request(url, data=cuerpo, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as r:
        texto = r.read()
    return json.loads(texto) if texto else None


# ---------- sdvx.in ----------

def clave(titulo):
    """Título sin espacios ni signos, para comparar entre sitios."""
    t = unicodedata.normalize("NFKC", titulo).lower()
    return "".join(ch for ch in t if ch.isalnum()) or t


def indexar(canciones):
    indice = {}
    for c in canciones:
        if c["title"]:
            indice.setdefault(clave(c["title"]), []).append(c)
    return indice


indice, cargado = {}, None
# canciones que sdvx.in escribe con otro título
OTRO_TITULO = {
    "初音ミクの暴走": "03155",
    "Growing Up／アニメ「この素晴らしい世界に祝福を！３」より": "06515",
}


def id_sdvxin(cancion):
    """ID de la canción en sdvx.in, o None. Lee la lista una vez al día."""
    global indice, cargado
    if cargado is None or time.monotonic() - cargado > 86400:
        cargado = time.monotonic()
        try:
            indice = indexar([c for n in range(1, 8)  # songs01 a songs07; súbelo si sale una versión nueva
                              for c in pedir(f"https://sdvx.in/sdvx/_/json/songs{n:02d}.json")])
        except Exception as e:  # sin links, pero los avisos siguen saliendo
            cargado -= 86400 - 600  # reintenta en 10 minutos
            log.warning("No pude leer sdvx.in: %r", e)
    if cancion["title"] in OTRO_TITULO:
        return OTRO_TITULO[cancion["title"]]
    hay = indice.get(clave(cancion["title"]), [])
    if len(hay) > 1:  # títulos repetidos (Prayer, Jupiter...): decide el artista
        hay = [c for c in hay if clave(c["artist"]) == clave(cancion["artist"])]
    return hay[0]["id"] if len(hay) == 1 else None


# ---------- mensaje ----------

def es_imagen(url):
    """sdvx.in responde 200 con HTML cuando falta la imagen, así que se mira el tipo."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=15) as r:
            return r.headers.get_content_type().startswith("image/")
    except OSError:
        return False


def armar_embed(score, cancion, chart):
    d = score["scoreData"]
    letra, nombre, color = DIFICULTADES.get(chart["difficulty"], ("m", "MAXIMUM", 0xD0D0D0))
    embed = {
        "title": cancion["title"],
        "description": f"**{d['score']:,}** {d['grade']}\n".replace(",", ".") + DESTACADOS.get(d["lamp"], d["lamp"]),
        "color": color,
        "footer": {"text": f"SDVX · {chart['difficulty']} {chart['level']}"},
    }
    sid, juego = id_sdvxin(cancion), chart["data"].get("inGameID")
    fotos = []
    if sid:
        embed["url"] = f"https://sdvx.in/sdvx/_/viewer/?id={sid}{letra}"
        fotos += [f"https://sdvx.in/{sid[:2]}/jacket/{sid}{letra}.png",
                  f"https://sdvx.in/sdvx/{sid[:2]}/jacket/{sid}{letra}.png"]
    if juego:
        fotos.append(f"https://fairyjoke.net/api/games/sdvx/musics/{juego}/{nombre}.png")
    foto = next(filter(es_imagen, fotos), None)
    if foto:
        embed["thumbnail"] = {"url": foto}
    return embed


def avisar(usuario, embeds):
    uid = usuarios()[usuario]
    quien = f"<@{uid}>" if uid else f"**{usuario}**"
    cuantos = "un récord" if len(embeds) == 1 else f"{len(embeds)} récords"
    pedir(os.environ["SDVX_WEBHOOK"], {
        "content": f"{quien} hizo {cuantos} en SDVX", "embeds": embeds,
        "allowed_mentions": {"parse": []}})  # muestra el @ sin notificar


# ---------- revisión ----------

def es_pb(usuario, score):
    """True si no hay un score mejor en ese chart (la primera vez también cuenta)."""
    pb = pedir(API.format(usuario) + "pbs/" + score["chartID"])["body"]["pb"]
    return score["scoreData"]["score"] >= pb["scoreData"]["score"]


def revisar(usuario, vistos):
    body = pedir(API.format(usuario) + "scores/recent")["body"]
    if usuario not in vistos:  # primera vez: ignora lo que ya estaba
        vistos[usuario] = [s["scoreID"] for s in body["scores"]]
        log.info("Siguiendo a %s en SDVX", usuario)
        return
    canciones = {s["id"]: s for s in body["songs"]}
    charts = {c["chartID"]: c for c in body["charts"]}
    # del más viejo al más nuevo
    nuevos = [s for s in reversed(body["scores"]) if s["scoreID"] not in vistos[usuario]]
    for i in range(0, len(nuevos), 10):  # Discord acepta 10 embeds por mensaje
        grupo = nuevos[i:i + 10]
        embeds = [armar_embed(s, canciones[s["songID"]], charts[s["chartID"]]) for s in grupo
                  if s["scoreData"]["score"] >= minimo(charts[s["chartID"]]["level"]) and es_pb(usuario, s)]
        if embeds:
            avisar(usuario, embeds)
        vistos[usuario] += [s["scoreID"] for s in grupo]  # después de enviar: si falla, reintenta


def revisar_todos(vistos):
    """Publica los récords nuevos y agrega a `vistos` ({usuario: [scoreID]}) lo ya revisado."""
    # ponytail: vistos crece sin límite, unos 40 bytes por partida; recortarlo si algún día pesa
    for usuario in usuarios():
        try:
            revisar(usuario, vistos)
        except Exception as e:  # el error de uno no frena al resto; se reintenta en la próxima vuelta
            log.warning("No pude revisar SDVX de %s: %r", usuario, e)
    return vistos

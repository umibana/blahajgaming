"""Récords nuevos de AquaDX. No tiene webhooks: se consulta su API pública, que solo pide el nombre de usuario."""
import asyncio
import logging

import aiohttp
import discord

log = logging.getLogger("ritmo")
WEB = "https://aquadx.net"
# clave en AquaDX: (nombre, campo que marca el récord, dificultades, rangos)
JUEGOS = {
    "mai2": ("maimai", "isAchieveNewRecord",
             {0: "BASIC", 1: "ADVANCED", 2: "EXPERT", 3: "MASTER", 4: "Re:MASTER", 10: "UTAGE"},
             [(1005000, "SSS+"), (1000000, "SSS"), (995000, "SS+"), (990000, "SS"), (980000, "S+"), (970000, "S"),
              (940000, "AAA"), (900000, "AA"), (800000, "A")]),
    "chu3": ("CHUNITHM", "isNewRecord",
             {0: "BASIC", 1: "ADVANCED", 2: "EXPERT", 3: "MASTER", 4: "ULTIMA", 5: "WORLD'S END"},
             [(1009000, "SSS+"), (1007500, "SSS"), (1005000, "SS+"), (1000000, "SS"), (990000, "S+"), (975000, "S"),
              (950000, "AAA"), (925000, "AA"), (900000, "A"), (800000, "BBB"), (700000, "BB"), (600000, "B")]),
}
# AquaDX también marca como récord un primer intento abandonado al 3 %. En ambos juegos 1.000.000 equivale a 100 %.
# No sirve isClear: en CHUNITHM puede ser falso con más de un millón de puntos.
MINIMO = 800000
COLORES = {0: 0x6FD43D, 1: 0xF8B709, 2: 0xFF5A66, 3: 0x9F51DC, 4: 0xDBAAFF}
canciones = {}  # {juego: {id: datos}}; el bot lo vacía cada noche para ver canciones nuevas


async def pedir(ruta, metodo="POST", base=WEB, **parametros):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40)) as s:
        async with s.request(metodo, base + ruta, params=parametros) as r:
            r.raise_for_status()
            return await r.json(content_type=None)


async def ultimas(usuario):
    """{juego: fecha de la última partida, o "" si no juega}. Respuesta mínima, apta para consultar seguido."""
    datos = await pedir("/aqua/api/v2/card/user-games", username=usuario)
    return {j: (datos.get(j) or {}).get("lastLogin") or "" for j in JUEGOS}


async def historial(usuario, juego):
    return await pedir(f"/aqua/api/v2/game/{juego}/recent", username=usuario)


def completar(lista, oficial):
    for c in oficial:
        lista.setdefault(c["id"], {
            "name": c["title"], "notes": [{"lv": c[f"lev_{n}"]} for n in ("bas", "adv", "exp", "mas", "ult")],
            "img": "https://new.chunithm-net.com/chuni-mobile/html/mobile/img/" + c["image"]})


async def musica(juego):
    if juego not in canciones:
        lista = await pedir(f"/d/{juego}/00/all-music.json", "GET")
        if juego == "chu3":
            try:  # AquaDX tarda en agregar las canciones nuevas; la lista oficial usa los mismos números
                completar(lista, await pedir("/storage/json/music.json", "GET", base="https://chunithm.sega.jp"))
            except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, TypeError, ValueError) as e:
                log.warning("Sin la lista de SEGA: %r", e)
        canciones[juego] = lista
    return canciones[juego]


def records(juego, partidas, desde):
    """[(partida, récord anterior o None)] posteriores a `desde`: solo la mejor de cada canción y dificultad."""
    mejores, previos = {}, {}
    for p in partidas:
        clave = p["musicId"], p["level"]
        if p["userPlayDate"] <= desde:
            previos[clave] = max(previos.get(clave, 0), p["achievement"])
        elif p[JUEGOS[juego][1]] and p["achievement"] >= MINIMO:
            mejores[clave] = max(mejores.get(clave, p), p, key=lambda x: x["achievement"])
    return [(p, previos.get(c)) for c, p in sorted(mejores.items(), key=lambda t: t[1]["userPlayDate"])]


def puntaje(juego, n):
    return f"{n / 10000:.4f} %".replace(".", ",") if juego == "mai2" else f"{n:,}".replace(",", ".")


def tarjeta(juego, usuario, partida, previo, musica):
    nombre, _, dificultades, rangos = JUEGOS[juego]
    n, nivel, numero = partida["achievement"], partida["level"], partida["musicId"]
    cancion = musica.get(str(numero)) or {}
    notas = cancion.get("notes") or []
    lv = f" {notas[nivel]['lv']}" if nivel < len(notas) else ""
    renglones = [f"**{puntaje(juego, n)}**  {next((r for minimo, r in rangos if n >= minimo), '')}".rstrip()]
    if n > (previo or 0) >= MINIMO:  # contra un intento abandonado la mejora no dice nada
        renglones.append(f"+{puntaje(juego, n - previo)} sobre su récord anterior")
    if partida.get("isAllPerfect") or partida.get("isAllJustice"):
        renglones.append("ALL PERFECT" if juego == "mai2" else "ALL JUSTICE")
    elif partida.get("isFullCombo"):
        renglones.append("FULL COMBO")
    antes, despues = partida.get("beforeRating") or 0, partida.get("afterRating") or 0
    if despues > antes > 0:
        a, b = (antes, despues) if juego == "mai2" else (f"{antes / 100:.2f}", f"{despues / 100:.2f}")
        renglones.append(f"Rating: {a} → {b}")
    # El final de la URL es único a propósito: Discord puede fusionar las tarjetas de un mensaje que comparten enlace
    e = discord.Embed(title=discord.utils.escape_markdown(cancion.get("name") or f"Canción {numero}")[:250],
                      url=f"{WEB}/u/{usuario}/{juego}#{numero}-{nivel}", description="\n".join(renglones), color=COLORES.get(nivel, 0xFF5C9E))
    e.set_thumbnail(url=cancion.get("img") or f"{WEB}/d/{juego}/music/{numero % 10000:06d}.png")
    e.set_footer(text=f"{nombre} · {dificultades.get(nivel, nivel)}{lv}")
    return e

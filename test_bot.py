"""Ejecutar con: python test_bot.py. No usa Discord ni OpenRouter reales."""
import asyncio
import os
import sys
import tempfile
from datetime import date, datetime, timedelta
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock

import bot

REF = datetime(2026, 12, 21, 17, 50)
bot.ahora = lambda: REF
MAR, MIE, SAB = date(2026, 12, 22), date(2026, 12, 23), date(2026, 12, 26)
H = bot.clave_hora
A, B = "Arcade Uno", "Beta"
TODOS = dict.fromkeys("LMJVSD", "10am-11pm")
UNO = {"arcade": A, "ubicacion": "Calle 1", "juegos": ["maimai", "DDR", "piu", "chunithm"], "horario": TODOS}
DOS = {"arcade": B, "ubicacion": "Calle 2", "juegos": ["ddr", "sdvx", "beatmania"], "horario": {**TODOS, "X": "12pm-12am"}}
bot.ARCADES = bot.leer_arcades([UNO, DOS])  # miércoles: A cerrado


def falla(error, fragmento, funcion, *args):
    try:
        funcion(*args)
    except error as e:
        assert fragmento in str(e), e
    else:
        raise AssertionError(f"debió fallar con {fragmento!r}")


def m(fecha, hora, juego="maimai", arcade=None):
    return {"fecha": fecha, "hora": hora, "juego": juego, "arcade": arcade}


def config():
    assert bot.leer_horario("10am - 8PM") == (10, 20)
    assert bot.leer_horario("12pm-12am") == (12, 24)
    for malo in ("10-20", "10:30am-8pm", "8pm-2am", "13am-8pm"):
        falla(ValueError, "horario", bot.leer_horario, malo)
    for cambio, dice in (({"juegos": ["tetris"]}, "tetris"), ({"horario": {"W": "10am-8pm"}}, "miércoles"),
                         ({"horario": {}}, "falta")):
        falla(SystemExit, dice, bot.leer_arcades, [{**UNO, **cambio}])
    falla(SystemExit, "falta 'juegos'", bot.leer_arcades, [{"arcade": "x"}])
    falla(SystemExit, "repetido", bot.leer_arcades, [UNO, UNO])


def entorno():
    with tempfile.TemporaryDirectory() as d:
        ruta = bot.Path(d) / ".env"
        ruta.write_text("# nota=1\nPRUEBA_A='uno=1'\nPRUEBA_B=dos\n")
        os.environ["PRUEBA_B"] = "previo"
        bot.cargar_env(ruta)
    assert (os.environ["PRUEBA_A"], os.environ["PRUEBA_B"]) == ("uno=1", "previo")
    assert "# nota" not in os.environ


def datos():
    con = bot.abrir(":memory:")
    bot.marcar(con, 1, "Nico", [("ddr", H(MAR, 13), A), ("ddr", H(MAR, 14), A), ("maimai", H(MAR, 14), A)])
    bot.marcar(con, 1, "Nico", [("ddr", H(MAR, 13), A)])  # repetir no duplica
    bot.marcar(con, 2, "José", [("ddr", H(MAR, 14), A)])
    bot.marcar(con, 3, "Vale", [("ddr", H(MAR, 14), B)])
    assert len(bot.proximas(con, REF)) == 5
    assert bot.mejor_hora(bot.proximas(con, REF)) == (H(MAR, 14), A, 2)  # Vale está en otro arcade
    assert [f[1] for f in bot.buscar(con, MAR, MAR, persona="jose")] == ["José"]
    assert len(bot.buscar(con, MAR, MAR, arcade=B)) == 1
    assert "13:00 a 15:00` DDR en Arcade Uno" in bot.lineas(bot.buscar(con, MAR, MAR, "ddr", "Nico"))[1]
    # Nadie en dos lugares a la vez: moverse borra las marcas del otro arcade a esa hora
    bot.marcar(con, 1, "Nico", [("sdvx", H(MAR, 14), B)])
    assert [(f[2], f[3][-2:]) for f in bot.buscar(con, MAR, MAR, persona="Nico")] == [("ddr", "13"), ("sdvx", "14")]
    bot.fijar(con, 1, "Nico", A, "ddr", MAR, [15, 23], REF)
    assert [f[3] for f in bot.buscar(con, MAR, MAR, "ddr", "Nico")] == [H(MAR, 15)]  # 23 está cerrado
    bot.fijar(con, 1, "Nico", A, "ddr", MIE, [15], REF)
    assert not bot.buscar(con, MIE, MIE)
    # Hoy no se puede tocar lo pasado
    bot.marcar(con, 1, "Nico", [("ddr", H(REF.date(), 11), A)])
    bot.fijar(con, 1, "Nico", A, "ddr", REF.date(), [12, 18], REF)
    assert [f[3][-2:] for f in bot.buscar(con, REF.date(), REF.date())] == ["11", "18"]


def validacion():
    def v(*marcas):
        return bot.validar_marcas({"marcas": list(marcas)}, REF)
    assert v(m("2026-12-22", 13), m("2026-12-22", 14, "sdvx"), m("2026-12-22", 13)) == \
        [("maimai", H(MAR, 13), A), ("sdvx", H(MAR, 14), B)]
    assert v(m("2026-12-23", 23, "ddr")) == [("ddr", H(MIE, 23), B)]  # único abierto
    for marcas, dice in (([m("2026-12-19", 18)], "ya pasó"), ([m("2026-12-21", 16)], "ya pasó"),
                         ([m("2026-12-22", 3)], "10:00 a 23:00"), ([m("2026-12-23", 15)], "cerrado"),
                         ([m("2027-02-01", 15)], "anticipación"), ([m("2026-12-22", 15, "tetris")], "No conozco"),
                         ([m("2026-12-22", 15, "ddr")], "¿En qué arcade"), ([m("2026-12-22", 15, "sdvx", A)], "no tiene"),
                         ([m("2026-12-22", 15), m("2026-12-22", 15, "sdvx")], "dos arcades"), ([], "falta")):
        falla(bot.Rechazo, dice, v, *marcas)


def inter(cliente, uid, nombre):
    return NS(client=cliente, user=NS(id=uid, display_name=nombre), response=AsyncMock(), message=NS(content="x"))


async def flujo():
    con = bot.abrir(":memory:")
    c = bot.Ritmo(con)
    c.refrescar = AsyncMock()
    nico, vale, jefe = (NS(id=i, display_name=n) for i, n in ((1, "Nico"), (2, "Vale"), (99, "Jefe")))
    assert bot.Tablero().is_persistent()
    ficha = bot.Ficha(con, nico, "piu", A)
    ficha.dia = SAB
    ficha.armar()
    ficha.sel_horas._values = ["17", "18"]
    await ficha.sel_horas.callback(inter(c, 1, "Nico"))
    assert [o.value for o in ficha.sel_horas.options if o.default] == ["17", "18"]
    c.refrescar.assert_awaited_once()
    otra = bot.Ficha(con, vale, "piu", A)
    otra.dia = SAB
    otra.armar()
    assert [o.description for o in otra.sel_horas.options if o.value == "17"] == ["Va Nico"]
    otra.dia = MIE  # cerrado
    otra.armar()
    assert otra.sel_horas.disabled and otra.to_components()

    # Permisos: solo el admin ve y puede usar el menú de personas
    assert ficha.sel_usuario not in ficha.children and len(ficha.children) == 4
    ficha.sel_usuario._values = [vale]
    await ficha.sel_usuario.callback(inter(c, 1, "Nico"))
    assert ficha.usuario is nico
    ajena = bot.Mias(con, vale)
    ajena.sel_borrar._values = [f"piu|{H(SAB, 17)}"]  # valor falsificado: hora de Nico
    await ajena.sel_borrar.callback(inter(c, 2, "Vale"))
    assert len(bot.buscar(con, SAB, SAB)) == 2
    admin = bot.Mias(con, jefe)
    assert len(bot.Ficha(con, jefe).to_components()) == 5
    admin.sel_usuario._values = [nico]
    await admin.sel_usuario.callback(inter(c, 99, "Jefe"))
    assert admin.sel_borrar.options[0].label == "Sábado 26/12, 17:00 · PIU"
    admin.sel_borrar._values = [f"piu|{H(SAB, 18)}"]
    await admin.sel_borrar.callback(inter(c, 99, "Jefe"))
    assert [f[3] for f in bot.buscar(con, SAB, SAB)] == [H(SAB, 17)]

    base = {"marcas": [], "desde": None, "hasta": None, "juego": None, "arcade": None, "persona": None, "texto": None}
    bot.interpretar = AsyncMock(return_value={**base, "accion": "marcar", "marcas": [m("2026-12-26", 17)]})
    texto, extra = await c.responder("voy", vale)
    vista = extra["view"]
    assert "maimai en Arcade Uno" in texto and not bot.buscar(con, SAB, SAB, "maimai")  # falta confirmar
    assert not await vista.interaction_check(inter(c, 1, "Nico"))
    i = inter(c, 2, "Vale")
    await vista.si.callback(i)
    assert "Coincides con Nico" in i.response.edit_message.call_args.kwargs["content"]
    bot.interpretar.return_value = {**base, "accion": "marcar", "marcas": [m("2026-12-26", 17, "sdvx")]}
    assert "lo reemplaza" in (await c.responder("mejor sdvx", vale))[0]
    bot.interpretar.return_value = {**base, "accion": "consultar", "persona": "yo"}
    texto, _ = await c.responder("¿cuándo voy?", vale)
    assert "maimai" in texto and "PIU" not in texto
    bot.interpretar.return_value = {**base, "accion": "desmarcar", "marcas": [m("2026-12-26", 17, "piu")]}
    assert await c.responder("borra a Nico", vale) == ("No tienes esas horas marcadas.", {})
    bot.interpretar.return_value = {**base, "accion": "desmarcar", "marcas": [m("2026-12-26", 17)]}
    _, extra = await c.responder("ya no voy", vale)
    vista = extra["view"]
    await vista.si.callback(inter(c, 2, "Vale"))
    assert [f[1] for f in bot.buscar(con, SAB, SAB)] == ["Nico"]
    # Pide la imagen: sin avatar disponible usa la inicial, y respeta los filtros
    c.fetch_user = AsyncMock(side_effect=bot.discord.DiscordException("sin red"))
    bot.interpretar.return_value = {**base, "accion": "calendario"}
    assert (await c.responder("muéstrame el calendario", vale))[1]["file"].filename == "calendario.png"
    bot.interpretar.return_value = {**base, "accion": "calendario", "persona": "nadie"}
    assert await c.responder("calendario de nadie", vale) == (bot.NADA, {})
    # Busca en internet y cita solo enlaces https, sin repetir
    def cita(url, titulo):
        return {"type": "url_citation", "url_citation": {"url": url, "title": titulo}}
    bot.openrouter = AsyncMock(return_value={"content": "Salió ayer.", "annotations": [
        cita("https://a.cl/x", "Nota [1]"), cita("https://a.cl/x", "Nota"), cita("javascript:x", "malo")]})
    bot.interpretar.return_value = {**base, "accion": "buscar"}
    assert (await c.responder("¿qué salió?", vale))[0] == "Salió ayer.\n-# Fuentes: [Nota  1](<https://a.cl/x>)"
    assert bot.openrouter.call_args.kwargs["tools"][0]["type"] == "openrouter:web_search"
    # Conversa y recuerda el hilo, separado por canal
    bot.interpretar.return_value = {**base, "accion": "conversar", "texto": "Prueba con barra."}
    assert await c.responder("¿cómo mejoro en DDR?", vale, 7) == ("Prueba con barra.", {})
    await c.responder("¿y en PIU?", vale, 7)
    previos = bot.interpretar.call_args.args[-1]
    assert [p["content"] for p in previos] == ["Vale: ¿cómo mejoro en DDR?", "Prueba con barra."]
    await c.responder("hola", vale, 8)
    assert bot.interpretar.call_args.args[-1] == []
    for roto in ({}, {**base, "accion": "marcar", "marcas": [m("mañana", 17)]}, []):
        bot.interpretar.return_value = roto
        assert "No pude interpretar" in (await c.responder("?", vale))[0]
    assert "Beta, Calle 2" in bot.instrucciones(REF, "Vale", "")


def muestra(ruta):
    """Calendario de ejemplo para revisar el diseño a ojo."""
    con = bot.abrir(":memory:")
    ejemplo = [("Nico", "ddr", A, 1, (19, 20)), ("Vale", "ddr", A, 1, (19, 20)), ("Seba", "beatmania", B, 2, (18, 19)),
               ("Cami", "chunithm", A, 5, (15, 16, 17)), ("Nico", "maimai", A, 5, (16, 17)),
               ("Vale", "maimai", A, 5, (17, 18)), ("Seba", "sdvx", B, 5, (17,)), ("Tomi", "sdvx", B, 6, (14, 15)),
               ("Un nombre larguísimo", "piu", A, 4, (12,)), ("Tomi", "ddr", B, 0, (20,)), ("Cami", "sdvx", B, 1, (20,)),
               ("P1", "ddr", A, 6, (19,)), ("P2", "ddr", B, 6, (19,)), ("P3", "piu", A, 6, (19,)), ("P4", "sdvx", B, 6, (19,))]
    for nombre, juego, arcade, dia, horas in ejemplo:
        bot.marcar(con, sum(map(ord, nombre)), nombre,
                   [(juego, H(REF.date() + timedelta(days=dia), h), arcade) for h in horas])
    foto = bot.Image.linear_gradient("L").convert("RGB")
    bot.marcar(con, 50, "🦈 Blåhaj ツ", [("maimai", H(SAB, 17), A)])
    assert bot.dibujable("🦈") == "?"
    filas = bot.proximas(con, REF)
    agenda = bot.dibujar_agenda(filas, {50: foto}, "Lunes 21/12 al domingo 27/12").read()
    muchas = [(n, f"Persona {n}", "ddr", H(MAR, 10 + n % 12), f"L{n}") for n in range(40)]
    assert bot.dibujar_agenda(muchas, {}, "x").read()[:4] == agenda[:4] == b"\x89PNG"
    if ruta:
        bot.Path(ruta).with_name("agenda-ejemplo.png").write_bytes(agenda)
    png = bot.dibujar(bot.proximas(con, REF), REF).read()
    assert png[:4] == b"\x89PNG"
    if ruta:
        bot.Path(ruta).write_bytes(png)


os.environ.pop("OPENROUTER_API_KEY", None)
os.environ["ADMIN_ID"] = "99"
config()
entorno()
datos()
validacion()
asyncio.run(flujo())
muestra(sys.argv[1] if len(sys.argv) > 1 else None)
print("ok")

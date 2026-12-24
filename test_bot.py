"""Ejecutar con: python test_bot.py. No usa Discord ni OpenRouter reales."""
import asyncio
import base64
import io
import os
import sys
import tempfile
from datetime import date, datetime, timedelta
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, patch

from PIL import Image, ImageDraw

import bot

REF = datetime(2026, 12, 21, 17, 50)
bot.ahora = lambda: REF
bot.momento = lambda: REF.replace(tzinfo=bot.TZ)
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


def ultimo_arcade():
    con = bot.abrir(":memory:")
    pedido = {"marcas": [m("2026-12-22", 15, "ddr")]}
    falla(bot.Rechazo, "¿En qué arcade", bot.validar_marcas, pedido, REF, bot.ultimos_arcades(con, 1))
    for lugar in (A, B):
        bot.marcar(con, 1, "Nico", [("ddr", H(MAR, 20), lugar)])
        assert bot.validar_marcas(pedido, REF, bot.ultimos_arcades(con, 1))[0][2] == lugar
    pedido["marcas"][0]["arcade"] = A  # lo que se pide manda sobre la costumbre
    assert bot.validar_marcas(pedido, REF, bot.ultimos_arcades(con, 1))[0][2] == A
    assert not bot.ultimos_arcades(con, 2)


async def scores():
    def p(minuto, cancion, puntos, record=True, **mas):
        return {"userPlayDate": f"2026-12-20 07:{minuto:02d}:00.0", "musicId": cancion, "level": 3, "achievement": puntos,
                "isAchieveNewRecord": record, **mas}
    vieja, corte = p(10, 11553, 990000), "2026-12-20 07:20:00.0"
    todas = [vieja, p(30, 11553, 995000), p(31, 11553, 1003132, beforeRating=13600, afterRating=13615), p(32, 7, 32909),
             p(33, 8, 980000, record=False), p(34, 99999, 900000, isFullCombo=True)]
    nuevos = bot.aqua.records("mai2", todas, corte)
    assert [(x["musicId"], x["achievement"], previo) for x, previo in nuevos] == [(11553, 1003132, 990000), (99999, 900000, None)]
    musica = {"11553": {"name": "A*B", "notes": [{"lv": 1}, {"lv": 2}, {"lv": 3}, {"lv": 13.1}]}}
    a, b = (bot.aqua.tarjeta("mai2", "x", *n, musica) for n in nuevos)
    assert a.description == "**100,3132 %**  SSS\n+1,3132 % sobre su récord anterior\nRating: 13600 → 13615"
    assert a.footer.text == "maimai · MASTER 13.1" and a.thumbnail.url.endswith("/mai2/music/001553.png")
    assert a.url != b.url
    assert b.title == "Canción 99999" and "FULL COMBO" in b.description
    assert "anterior" not in bot.aqua.tarjeta("mai2", "x", vieja, 32909, musica).description
    lista = {"1": {"name": "De AquaDX"}}
    bot.aqua.completar(lista, [{"id": i, "title": "De SEGA", "image": "x.jpg", "lev_bas": "2", "lev_adv": "6", "lev_exp": "9+",
                                "lev_mas": "12+", "lev_ult": ""} for i in ("1", "3066")])
    t = bot.aqua.tarjeta("chu3", "x", {"musicId": 3066, "level": 3, "achievement": 991888}, None, lista)
    assert lista["1"]["name"] == "De AquaDX" and t.title == "De SEGA" and t.footer.text == "CHUNITHM · MASTER 12+"
    assert bot.aqua.puntaje("chu3", 1007500) == "1.007.500"

    bot.ESPERA = 0
    c = bot.Ritmo(bot.abrir(":memory:"))
    canal = NS(send=AsyncMock())
    c.get_partial_messageable = lambda _: canal
    c.con.execute("INSERT INTO aqua VALUES (1, 'mai2', 'x', 5, ?)", (corte,))
    fin = "2026-12-20 07:40:00.0"
    with patch.multiple(bot.aqua, ultimas=AsyncMock(return_value={"mai2": corte, "chu3": ""}),
                        historial=AsyncMock(return_value=todas), musica=AsyncMock(return_value=musica)):
        await c.scores.coro(c)
        await c.scores.coro(c)
        bot.aqua.historial.assert_not_awaited()  # sin partidas nuevas no se baja el historial
        bot.aqua.ultimas.return_value = {"mai2": fin, "chu3": ""}
        canal.send.side_effect = bot.discord.DiscordException("sin red")
        await c.scores.coro(c)  # falla el envío: no se pierde
        canal.send.side_effect = None
        for _ in range(3):
            await c.scores.coro(c)
        assert canal.send.await_count == 2 and len(canal.send.await_args.kwargs["embeds"]) == 2
        assert canal.send.await_args.args == ("<@1> hizo 2 récords en maimai",)
        c.vistas.clear()  # tras reiniciar no repite
        for _ in range(3):
            await c.scores.coro(c)
        assert canal.send.await_count == 2


async def scores_sdvx():
    def s(i, chart, puntos):
        return {"scoreID": i, "songID": "s", "chartID": chart, "scoreData": {"score": puntos, "grade": "S", "lamp": "CLEAR"}}
    recientes, envios, caido = [s("viejo", "c18", 9_900_000)], [], [False]
    charts = [{"chartID": c, "difficulty": d, "level": n, "data": {}} for c, d, n in (("c18", "MXM", "18.5"), ("c20", "???", "20"))]
    pbs = {"c18": 9_700_000, "c20": 9_500_000}

    def pedir(url, datos=None):
        if datos:
            if caido[0]:
                raise OSError("sin red")
            return envios.append(datos)
        if "/pbs/" in url:
            return {"body": {"pb": {"scoreData": {"score": pbs[url.rsplit("/", 1)[1]]}}}}
        return {"body": {"scores": list(recientes), "songs": [{"id": "s", "title": "T", "artist": "A"}], "charts": charts}}

    con = bot.abrir(":memory:")
    c = bot.Ritmo(con)
    with patch.multiple(bot.sdvx, pedir=pedir, id_sdvxin=lambda _: None), \
            patch.dict(os.environ, SDVX_WEBHOOK="x", SDVX_USUARIOS="ana:7, beto"):
        assert bot.sdvx.usuarios() == {"ana": "7", "beto": ""}
        os.environ["SDVX_USUARIOS"] = "ana:7"
        await c.scores_sdvx.coro(c)
        assert not envios  # la primera vez no publica el historial
        # récord, bajo el mínimo del nivel, no es récord, y récord en una dificultad desconocida
        recientes[:0] = [s("d", "c20", 9_500_000), s("c", "c18", 9_650_000), s("b", "c18", 9_590_000), s("a", "c18", 9_700_000)]
        caido[0] = True
        await c.scores_sdvx.coro(c)  # falla el envío: no se pierde
        caido[0] = False
        c = bot.Ritmo(con)  # tras reiniciar no se pierde ni repite
        for _ in range(3):
            await c.scores_sdvx.coro(c)
    assert len(envios) == 1 and envios[0]["content"] == "<@7> hizo 2 récords en SDVX"
    assert [e["footer"]["text"] for e in envios[0]["embeds"]] == ["SDVX · MXM 18.5", "SDVX · ??? 20"]
    assert envios[0]["embeds"][0]["description"] == "**9.700.000** S\nCLEAR"


def inter(cliente, uid, nombre):
    return NS(client=cliente, guild_id=50, user=NS(id=uid, display_name=nombre), response=AsyncMock(), message=NS(content="x"))


async def flujo():
    con = bot.abrir(":memory:")
    c = bot.Ritmo(con)
    c.refrescar = AsyncMock()
    nico, vale, jefe = (NS(id=i, display_name=n) for i, n in ((1, "Nico"), (2, "Vale"), (99, "Jefe")))
    assert bot.Tablero().is_persistent()
    c.tree.sync = AsyncMock()
    c.medianoche.start = c.scores.start = c.avisar.start = lambda: None
    await c.setup_hook()
    await c.setup_hook()
    c.tree.sync.assert_awaited_once()  # el segundo arranque no vuelve a registrar los comandos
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
    # Un rango pedido muestra solo esos días; al revés no revienta
    bot.interpretar.return_value = {**base, "accion": "calendario", "desde": "2026-12-26"}
    assert "file" in (await c.responder("calendario del sábado", vale))[1]
    bot.interpretar.return_value = {**base, "accion": "calendario", "desde": "2026-12-26", "hasta": "2026-12-22"}
    assert await c.responder("raro", vale) == (bot.NADA, {})
    embed, archivo = await c.contenido()
    assert archivo.filename == "calendario.png" and "PIU" in embed.description
    # Conversa y recuerda el hilo, separado por canal
    bot.interpretar.return_value = {**base, "accion": "conversar", "texto": "Prueba con barra."}
    assert await c.responder("¿cómo mejoro en DDR?", vale, 7) == ("Prueba con barra.", {})
    await c.responder("¿y en PIU?", vale, 7)
    previos = bot.interpretar.call_args.args[-1]
    assert [p["content"] for p in previos] == ["Vale: ¿cómo mejoro en DDR?", "Prueba con barra."]
    await c.responder("hola", vale, 8)
    assert bot.interpretar.call_args.args[-1] == []
    # Recordatorio pedido en lenguaje natural: se guarda con el canal de la conversación
    bot.interpretar.return_value = {**base, "accion": "recordar", "cuando": "10 días", "texto": "pagar"}
    assert "Te lo recuerdo aquí" in (await c.responder("recuérdame en 10 días pagar", vale, 7))[0]
    assert con.execute("SELECT usuario_id, canal, texto FROM recordatorios").fetchall() == [(2, 7, "pagar")]
    bot.interpretar.return_value = {**base, "accion": "recordar", "cuando": None, "texto": "pagar"}
    assert "No entendí cuándo" in (await c.responder("recuérdame pagar", vale, 7))[0]
    for roto in ({}, {**base, "accion": "marcar", "marcas": [m("mañana", 17)]}, []):
        bot.interpretar.return_value = roto
        assert "No pude interpretar" in (await c.responder("?", vale))[0]
    assert "Beta, Calle 2" in bot.instrucciones(REF, "Vale", "")


async def acceso():
    assert bot.permitido(50, 1) and bot.permitido(60, 99) and bot.permitido(None, 99)
    assert not bot.permitido(60, 1) and not bot.permitido(None, 1)
    with patch.dict(os.environ, SERVIDOR_ID="", ADMIN_ID=""):  # sin configurar no queda abierto
        assert not bot.permitido(None, 1) and not bot.permitido(50, 1)
    c = bot.Ritmo(bot.abrir(":memory:"))
    yo = NS(id=7)
    c._connection.user = yo
    c.responder = AsyncMock(return_value=("hola", {}))

    class Escribiendo:
        __aenter__ = __aexit__ = AsyncMock(return_value=None)

    async def escribir(servidor, uid):
        c.responder.reset_mock()
        await c.on_message(NS(author=NS(id=uid, bot=False), mentions=[yo], guild=servidor and NS(id=servidor), clean_content="x",
                              channel=NS(id=5, typing=Escribiendo), reply=AsyncMock()))
        return c.responder.await_count
    with patch.dict(os.environ, OPENROUTER_API_KEY="x"):
        assert [await escribir(*caso) for caso in ((50, 1), (60, 1), (None, 1), (60, 99), (None, 99))] == [1, 0, 0, 1, 1]
    for revisa in (c.tree.interaction_check, bot.Tablero().interaction_check):  # comandos y botones del calendario
        i = inter(c, 1, "Nico")
        assert await revisa(i)
        i.guild_id = 60
        assert not await revisa(i)
        i.response.send_message.assert_awaited_once()


async def notas():
    con = bot.abrir(":memory:")
    c = bot.Ritmo(con)
    nico = NS(id=1, display_name="Nico")
    for n in range(45):
        bot.agregar_nota(con, 0, 1, "Nico", f"nota {n}")
    bot.agregar_nota(con, 0, 1, "Nico", "   ")  # vacía: no se guarda
    bot.agregar_nota(con, 0, 2, "Vale", "ajena")
    vista = bot.Notas(con, nico, 0, "x")
    assert vista.embed.description.startswith("**1.** nota 44\n**2.** nota 43") and "ajena" not in vista.embed.description
    assert [len(p) for p in bot.paginas_notas(con, 0, 1)] == [20, 20, 5]
    assert vista.anterior.disabled and not vista.siguiente.disabled
    await vista.siguiente.callback(inter(c, 1, "Nico"))
    assert vista.embed.description.startswith("**21.** nota 24") and vista.sel_borrar.options[0].label == "21. nota 24"
    assert not await vista.interaction_check(inter(c, 2, "Vale"))  # personal: solo su dueño
    # Servidor: todos ven y agregan; borra el autor o el admin, y nadie toca otro servidor
    for uid, nombre in ((1, "Nico"), (2, "Vale")):
        bot.agregar_nota(con, 50, uid, nombre, "hola")
    bot.agregar_nota(con, 60, 1, "Nico", "otro servidor")
    lista = bot.Notas(con, nico, 50, "x")
    assert lista.embed.description == "**1.** hola · agregado por **Vale**\n**2.** hola · agregado por **Nico**"
    assert await lista.interaction_check(inter(c, 2, "Vale"))
    lista.sel_borrar._values = [o.value for o in lista.sel_borrar.options]
    i = inter(c, 2, "Vale")
    i.followup = AsyncMock()
    await lista.sel_borrar.callback(i)
    i.followup.send.assert_awaited_once()
    [[(de_nico, *_)]] = bot.paginas_notas(con, 50, 2)
    assert bot.borrar_notas(con, 60, 99, [de_nico]) == 0 and bot.borrar_notas(con, 50, 99, [de_nico]) == 1
    personal = bot.paginas_notas(con, 0, 1)[0][0][0]
    assert bot.borrar_notas(con, 0, 99, [personal]) == 0  # las personales, ni el admin
    modal = bot.NuevaNota(lista)
    modal.nota._value = "desde el botón"
    await modal.on_submit(inter(c, 2, "Vale"))
    assert "desde el botón · agregado por **Vale**" in lista.embed.description
    for _ in range(20):  # notas largas: ninguna página supera el máximo de Discord
        bot.agregar_nota(con, 70, 1, "Nico", "*" * 1000)
    paginas = bot.paginas_notas(con, 70, 1)
    assert sum(map(len, paginas)) == 20
    assert all(len("\n".join(r for *_, r in p)) <= 4096 for p in paginas)
    i = inter(c, 3, "Pau")
    await bot.notas.callback(i, "directa")
    assert i.response.send_message.call_args.kwargs["embed"].description == "**1.** directa"


async def recordatorios():
    ref = bot.momento()
    for texto, espera in (("5 minutos", "2026-12-21 17:55"), ("en 10 horas", "2026-12-22 03:50"), ("1 día", "2026-12-22 17:50"),
                          ("10 DIAS", "2026-12-31 17:50"), ("un mes", "2027-01-21 17:50"), ("1h30m", "2026-12-21 19:20"),
                          ("2 semanas y 1 hora", "2027-01-04 18:50"), ("media hora", "2026-12-21 18:20"),
                          ("una hora y media", "2026-12-21 19:20"), ("1 año", "2027-12-21 17:50"),
                          ("2026-12-25T17:00", "2026-12-25 17:00")):
        assert f"{bot.leer_cuando(texto, ref):%Y-%m-%d %H:%M}" == espera, texto
    enero = datetime(2027, 1, 31, 12, tzinfo=bot.TZ)
    assert bot.leer_cuando("1 mes", enero).date() == date(2027, 2, 28)
    # Chile atrasa el reloj el 4 de abril de 2027: 5 horas son 5 horas reales
    if bot.TZ.key == "America/Santiago":
        noche = datetime(2027, 4, 3, 22, tzinfo=bot.TZ)
        assert bot.leer_cuando("5 horas", noche).timestamp() - noche.timestamp() == 5 * 3600
    for malo, dice in (("", "No entendí"), ("pronto", "No entendí"), ("5 bananas", "No entendí"), ("5", "No entendí"),
                       ("0 minutos", "ya pasó"), ("2026-12-20 10:00", "ya pasó"), ("999999 años", "lejos"),
                       ("999999 semanas", "lejos"), ("20 años", "lejos")):
        falla(bot.Rechazo, dice, bot.leer_cuando, malo, ref)

    con = bot.abrir(":memory:")
    c = bot.Ritmo(con)
    canal = NS(send=AsyncMock())
    persona = NS(send=AsyncMock())
    c.get_partial_messageable = lambda _: canal
    c.fetch_user = AsyncMock(return_value=persona)
    falla(bot.Rechazo, "¿Qué quieres", bot.recordar, con, 1, 5, "1 día", " ", ref)
    bot.recordar(con, 1, 5, "10 minutos", "pan", ref)
    bot.recordar(con, 1, 5, "1 día", "leche", ref)
    await c.avisar.coro(c)
    canal.send.assert_not_awaited()  # todavía no es la hora
    bot.momento = lambda: ref + timedelta(minutes=10)
    canal.send.side_effect = OSError("sin red")
    await c.avisar.coro(c)
    assert len(bot.pendientes(con, 1)) == 2  # falla el envío: no se pierde
    canal.send.side_effect = None
    canal.send.reset_mock()
    for _ in range(2):
        await c.avisar.coro(c)
    canal.send.assert_awaited_once()
    enviado = canal.send.await_args.kwargs
    assert enviado["content"] == "<@1> Recordatorio: pan"
    # Menciona de verdad a la persona, y a nadie más aunque el texto lo intente
    assert c.allowed_mentions.merge(enviado["allowed_mentions"]).to_dict() == {"parse": [], "users": [1]}
    bot.momento = lambda: ref + timedelta(days=1)
    canal.send.side_effect = bot.discord.NotFound(NS(status=404, reason="x"), "canal borrado")
    await c.avisar.coro(c)
    persona.send.assert_awaited_once()  # canal borrado: por mensaje directo
    assert not bot.pendientes(con, 1)
    bot.momento = lambda: ref

    for n in range(bot.RECORDATORIOS_MAX):
        bot.recordar(con, 1, 5, "1 día", "x" * 1000, ref)
    falla(bot.Rechazo, "Ya tienes", bot.recordar, con, 1, 5, "1 día", "otro", ref)
    vista = bot.Recordatorios(con, 1)
    assert len(vista.embed.description) <= 4096 and len(vista.sel_borrar.options) == 25
    bot.recordar(con, 2, 5, "1 día", "ajeno", ref)
    vista.sel_borrar._values = [vista.sel_borrar.options[0].value, str(bot.pendientes(con, 2)[0][0])]
    await vista.sel_borrar.callback(inter(c, 1, "Nico"))
    assert len(bot.pendientes(con, 1)) == 24 and len(bot.pendientes(con, 2)) == 1


def foto(n):
    """Foto de perfil inventada, en el mismo formato que entrega Discord."""
    fondo, piel = [("#ff9a3c", "#5b2a86"), ("#3ec6a8", "#ffe08a"), ("#4a6cf7", "#ffb3c7"), ("#e8436f", "#fff3d6")][n % 4]
    img = Image.new("RGB", (128, 128), fondo)
    d = ImageDraw.Draw(img)
    d.ellipse((30, 26, 98, 94), fill=piel)
    d.ellipse((8, 92, 120, 200), fill=piel)
    d.ellipse((46, 52, 56, 62), fill="#17121c")
    d.ellipse((72, 52, 82, 62), fill="#17121c")
    b = io.BytesIO()
    img.save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode()


def dibujo(ruta):
    con = bot.abrir(":memory:")
    ejemplo = [("Tomi", "ddr", B, 0, (19, 20)), ("Fran", "ddr", B, 0, (19, 20)), ("Nico", "maimai", A, 1, (17, 18)),
               ("Vale", "maimai", A, 1, (17, 18)), ("Pau", "maimai", A, 1, (18,)), ("Cami", "sdvx", B, 1, (20, 21)),
               ("Seba", "chunithm", A, 3, (18, 19)), ("Un nombre larguísimo", "chunithm", A, 3, (18, 19)),
               ("Pau", "beatmania", B, 3, (15, 16)), ("Nico", "maimai", A, 5, (15, 16, 17)),
               ("🦈 Blåhaj ツ", "maimai", A, 5, (15, 16, 17)), ("Cami", "maimai", A, 5, (16, 17)),
               ("Seba", "maimai", A, 5, (15, 17)), ("Pau", "maimai", A, 5, (16,)), ("Tomi", "ddr", B, 5, (16, 17)),
               ("Fran", "ddr", B, 5, (16, 17)), ("Cami", "sdvx", B, 5, (19, 20)), ("Vale", "chunithm", A, 6, (17,)),
               ("Tomi", "piu", A, 6, (18, 19)), ("Fran", "piu", A, 6, (18, 19)), ("Nico", "ddr", A, 9, (18,))]
    ids = {n: i for i, n in enumerate(dict.fromkeys(e[0] for e in ejemplo))}
    for nombre, juego, arcade, dia, horas in ejemplo:
        bot.marcar(con, ids[nombre], nombre, [(juego, H(REF.date() + timedelta(days=dia), h), arcade) for h in horas])
    filas = bot.proximas(con, REF)
    [junta] = [s for s in bot.sesiones(filas)[SAB] if s[2] == "maimai"]
    assert junta[:2] == (15, 18) and len(junta[4]) == 5 and junta[4][0][2] == [15, 16, 17]
    assert bot.dibujable("🦈") == "?" and bot.dibujable("a\x00<b>") == "a<b>"
    assert bot.titulo_semana(bot.semana(date(2026, 12, 28))) == "28 de diciembre al 3 de enero"
    png = bot.dibujar(filas, REF, {i: foto(i) for i in ids.values() if i != 2}, bot.semana(REF.date())).read()
    muchas = [(n, f"<P&{n}>", j, H(MAR, 12), A) for n in range(20) for j in bot.JUEGOS]
    for casos in (muchas, [], [(1, "x", "ddr", H(MAR, 23), A)]):
        assert bot.dibujar(casos, REF, {}, bot.semana(REF.date())).read()[:4] == png[:4] == b"\x89PNG"
    if ruta:
        bot.Path(ruta).write_bytes(png)


os.environ.pop("OPENROUTER_API_KEY", None)
os.environ.pop("SDVX_WEBHOOK", None)
os.environ["ADMIN_ID"] = "99"
os.environ["SERVIDOR_ID"] = "50"
config()
entorno()
datos()
validacion()
ultimo_arcade()
asyncio.run(scores())
asyncio.run(scores_sdvx())
asyncio.run(flujo())
asyncio.run(notas())
asyncio.run(acceso())
asyncio.run(recordatorios())
dibujo(sys.argv[1] if len(sys.argv) > 1 else None)
print("ok")

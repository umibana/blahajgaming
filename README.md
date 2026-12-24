# Ritmo

Bot de Discord para coordinar idas al arcade. Cada marca es **una persona, un juego, un arcade y una hora**. Dos horas seguidas son dos marcas.

![Calendario de ejemplo](docs/calendario-ejemplo.png)

## Uso

- **Marcar horas**: panel privado con día, arcade, juego y horas. Se guarda al instante.
- **Mis horas**: lo que tienes marcado, con un menú para borrarlo. Nadie puede borrar lo de otra persona.
- **@Ritmo voy mañana de 1 a 3 pm a DDR**: lo interpreta y pide confirmar.
- **@Ritmo ¿quién va el sábado a maimai?**: responde con lo guardado.
- **@Ritmo muéstrame el calendario** (o el botón **Ver calendario**): imagen de la semana con las fotos de perfil. Acepta filtros, como «del sábado» o «de maimai».
- **@Ritmo ¿cómo mejoro en DDR?**: también conversa de cualquier tema y recuerda los últimos mensajes que le escribieron en ese canal. Si hace falta, busca en internet y cita las fuentes (`BUSQUEDA` en `bot.py`; tiene un costo aparte por búsqueda).
- **/notas**: tus notas, de la más nueva a la más vieja, 20 por página. Se agregan con el botón o con `agregar`, y se borran con el menú. El mensaje lo ven todos en el canal.
- **/notas-servidor**: igual, pero una sola lista para todo el servidor, con quién agregó cada nota. Cada persona borra las suyas; el admin, cualquiera.
- **/recordar `cuando` `texto`**: te menciona en ese canal cuando llegue la hora. `cuando` puede ser `5 minutos`, `10 horas`, `10 días`, `1 mes` o `2026-12-25 17:00`. También sirve **@Ritmo recuérdame en 10 días pagar la cuenta**.
- **/recordatorios**: los que tienes pendientes (hasta 25), con un menú para borrarlos.
- **/calendario** (requiere «Gestionar servidor»): publica y fija el calendario en ese canal.
- **/aquadx `usuario`**: publica en ese canal tus récords nuevos de maimai y CHUNITHM en [AquaDX](https://aquadx.net). Revisa cada 5 minutos y no pide contraseña. Sin `usuario`, deja de publicarlos.
- **Récords de SDVX**: revisa [Kamaitachi](https://kamai.tachi.ac) cada 30 segundos y publica con un webhook los récords buenos (desde 9.400.000 en nivel 20 hasta 9.800.000 en 16 o menos; `minimo` en `sdvx.py`). Los usuarios y el webhook van en `.env`.

Modelo de IA (`MODELO`), juegos y anticipación máxima están al principio de `bot.py`. La zona horaria va en `.env`.

## Arcades

Se editan en `arcades.json`; después hay que reiniciar el bot. Si hay un error, el bot no parte y dice cuál es.

```json
{
  "arcade": "Happy Time",
  "ubicacion": "Huérfanos 1117",
  "juegos": ["maimai", "chunithm"],
  "horario": { "L": "10am-8pm", "M": "10am-8pm", "X": "10am-8pm" }
}
```

- Días: `L M X J V S D`. **X es miércoles.** Un día que no aparece está cerrado.
- Horas en punto, con cierre hasta `12am`.
- Juegos: `maimai`, `ddr`, `piu`, `beatmania`, `sdvx`, `chunithm`, `ongeki`.

## Admin

Pon tu ID de Discord en `ADMIN_ID`, dentro de `.env`. En Discord: Ajustes > Avanzado > Modo desarrollador, y luego clic derecho en tu nombre > Copiar ID de usuario. Tus paneles **Marcar horas** y **Mis horas** tendrán un menú extra para elegir a cualquier persona y editar o borrar sus horas.

## Servidor permitido

Pon el ID de tu servidor en `SERVIDOR_ID`, dentro de `.env` (clic derecho en el servidor > Copiar ID del servidor). Fuera de ahí, el bot ignora las menciones y rechaza comandos y botones, salvo los del admin. Si queda vacío, solo le responde al admin.

## Crear el bot en Discord

1. En <https://discord.com/developers/applications>, crea una aplicación. En **Bot**, genera el token. No hace falta activar intents privilegiados.
2. En **OAuth2 > URL Generator**, marca `bot` y `applications.commands`. Permisos: ver canales, enviar mensajes, insertar enlaces, adjuntar archivos, leer el historial y fijar mensajes.
3. Abre la URL generada e invítalo a tu servidor.

## Probar en local

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # en Ubuntu: sudo apt install python3-venv
cp .env.example .env    # completa el token, ADMIN_ID y SERVIDOR_ID; la clave de OpenRouter es opcional
.venv/bin/python test_bot.py
.venv/bin/python bot.py
```

## Dejarlo en una VPS con pm2 y [uv](https://docs.astral.sh/uv/) (Python 3.10 o superior)

```sh
git clone URL_DEL_REPO ritmo && cd ritmo
cp .env.example .env && chmod 600 .env && nano .env
pm2 start "$(which uv)" --name ritmo --interpreter none -- run --with-requirements requirements.txt bot.py
pm2 save
pm2 logs ritmo
```

Para que vuelva tras reiniciar la VPS, pm2 necesita `pm2 startup` configurado una vez.

Los datos viven en `ritmo.db`. Cada medianoche se copian a `respaldo.db`.
Si cambias `.env`, `arcades.json` o el código: `pm2 restart ritmo`.

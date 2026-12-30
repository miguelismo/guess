from flask import Flask, request
from flask_cors import CORS
import secrets
import random
import time
from datetime import datetime, timedelta, timezone

from flask_socketio import ( SocketIO, join_room )

TIMER_DURATION_MS = 60_000

app = Flask(__name__, static_folder="dist", static_url_path="/")
CORS(app, resources={r"/api/*": {"origins": "*"}})

salas = {}

socketio = SocketIO(
    app, cors_allowed_origins="*",
    async_mode="threading"
)

conexiones = {}

def actualizar_temporizador(sala):
    if sala["timer_running"]:
        sala["timer_remaining_ms"] = max(
            0,
            int(sala["timer_ends_at"] - time.time() * 1000)
        )
        if sala["timer_remaining_ms"] == 0:
            sala["timer_running"] = False
            sala["timer_ends_at"] = None

def obtener_sala_anfitrion():
    conexion = conexiones.get(request.sid)
    if not conexion:
        return None, None
    sala = salas.get(conexion["codigo"])
    if not sala or sala["anfitrion"] != conexion["name"]:
        return None, None
    return conexion, sala

def avatar_cuadrado(name, background):
    return (
        f"https://ui-avatars.com/api/?name={name.replace(' ', '+')}"
        f"&size=400&background={background}&color=FFFFFF&bold=true"
        "&length=2&format=png"
    )


personajesDeChile = [
    {"name": "Pedro Pascal", "image": "https://static01.nyt.com/images/2026/11/28/podcasts/28Interview-pedro-pascal/28Interview-pedro-pascal-mediumSquareAt3X.png"},
    {"name": "Sebastián Piñera", "image": "https://cfstorage.sfo3.cdn.digitaloceanspaces.com/speakers/webp/2015/sebastian-pinera.webp"},
    {"name": "Leonardo Farkas", "image": "https://www.infobae.com/resizer/v2/AAZNKSOPBJDEFM2OJJR3MP7YCE.jpg?auth=3847059ddb628ce50e78be9f9dc0b69d744ab9165ae6af605322fd87b29a3e6b&smart=true&width=1200&height=1200&quality=85"},
    {"name": "Nicolás Massú", "image": "https://pbs.twimg.com/profile_images/771183317936840704/R8PDTePR_400x400.jpg"},
    {"name": "Luis Jara", "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTBEBlMOiJkPUWfqUP0KxkTQvKxzH_-dQgF2xuobp6umRh4ivT8S0IcySQ&s=10"},
    {"name": "Arturo Vidal", "image": "https://www.publimetro.cl/resizer/v2/JKSQLG2APVG5THQDOXHUUZU37Y.jpeg?auth=92ee3d95ef8bcb22c13667652d6085fa262ce4f97af144d187b7aa3542f046f9&width=1200&height=1200&smart=true"},
    {"name": "Alexis Sánchez", "image": "https://pbs.twimg.com/profile_images/1640878524960571394/sAfSmnYc_400x400.jpg"},
    {"name": "Don Francisco", "image": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSNtSVDWthwTaiCzJOo-hZTXKsRpdnN6PEmaKur_7MuoZvG6YOvQtLt52jv&s=10"},
    {"name": "Tulio Triviño", "image": "https://public-platform.r2.fish.audio/cdn-cgi/image/width=600,format=webp/coverimage/d01e79ed61de46cebd0524f3a8a3fea6"},
    {"name": "Jose Antonio Kast", "image": "https://www.ap.org/wp-content/uploads/2026/03/CHILE_NUEVO_GOBIERNO_26062622465148.jpg?crop=176px,0px,683px,683px&resize=375,375"}
]

personajesDelMundo = [
    {"name": "Lionel Messi", "image": "https://sportal365images.com/process/smp-images-production/ballondor.com-es/09112026/81f480ec-a9ab-48d1-9ad0-a5dc694af651.jpg?operations=crop(969:0:4000:3031),fit(1920:)&format=webp"},
    {"name": "Taylor Swift", "image": "https://imageio.forbes.com/specials-images/imageserve/646e6affb9a2a85595a62c39/0x0.jpg?format=jpg&crop=1573,1574,x239,y256,safe&height=416&width=416&fit=bounds"},
    {"name": "Cristiano Ronaldo", "image": "https://s.france24.com/media/display/c254fa04-074f-11ec-b901-005056bfb2b6/w:1280/p:1x1/AP090415022483.jpg"},
    {"name": "Batman", "image": "https://i.blogs.es/83b1c0/batman-r/375_375.jpeg"},
    {"name": "Acuaman", "image": "https://http2.mlstatic.com/D_Q_NP_2X_817405-MLA118662682148_102026-P.webp"},
    {"name": "Jesus", "image": "https://i.pinimg.com/564x/12/f0/e4/12f0e47fcb08e38486abe3b2d33fbc22.jpg"},
    {"name": "Bob Esponja", "image": "https://hips.hearstapps.com/hmg-prod/images/bob-esponja-spin-off-1559834043.jpeg?crop=0.569xw:0.894xh;0,0.106xh&resize=1200:*"},
    {"name": "Brad Pitt", "image": "https://i0.wp.com/instyle.mx/wp-content/uploads/2026/12/5-cosas-que-no-imaginabas-sobre-brad-pitt.png?fit=1080%2C1080&ssl=1"},
    {"name": "Tom Cruise", "image": "https://hips.hearstapps.com/hmg-prod/images/tom-cruise-attends-the-uk-premiere-and-royal-film-news-photo-1688375274.jpg?crop=0.684xw:0.925xh;0.156xw,0.0396xh&resize=1200:*"},
    {"name": "Pinocho", "image": "https://hips.hearstapps.com/es.h-cdn.co/fotoes/images/peliculas-para-ninos-cine-infantil/disney-tambien-prepara-un-remake-de-pinocho-en-accion-real/47007830-1-esl-ES/Disney-tambien-prepara-un-remake-de-Pinocho-en-accion-real.jpg?resize=640:*"}
]

def asignar_personajes(personajes, cantidad):
    if cantidad > len(personajes):
        raise ValueError("No hay suficientes personajes para todos los jugadores.")
    return random.sample(personajes, cantidad)

def avanzar_ronda(codigo):
    salas[codigo]["ronda"] += 1
    salas[codigo]["time_limit"] = datetime.now(timezone.utc) + timedelta(minutes=1)
    personajes_asignados = asignar_personajes(
        salas[codigo]["personajes"],
        len(salas[codigo]["jugadores"])
    )
    salas[codigo]["jugadores"] = [
        {
            **jugador,
            "personaje": personajes_asignados[i],
            "pidiendo": False,
            "ya_pidio": False,
            "votos": []
        }
        for i, jugador in enumerate(salas[codigo]["jugadores"])
    ]



@app.get("/")
@app.get("/<codigo>")
def inicio(codigo=None):
    return app.send_static_file("index.html")

@app.route("/api/salas", methods=["POST"])
def create_salas():
    data = request.get_json()
    anfitrion = data.get("anfitrion")
    codigo = secrets.token_hex(2) # 4DQ2
    elegibles = []
    personajes_seleccionados = data.get("characters") or {}

    if personajes_seleccionados.get("personajesDeChile") is True:
        elegibles.extend(personajesDeChile)

    if personajes_seleccionados.get("personajesDelMundo") is True:
        elegibles.extend(personajesDelMundo)

    if not elegibles:
        return {"message": "Selecciona al menos un personaje"}, 400
    
    personaje_anfitrion = asignar_personajes(elegibles, 1)[0]
    salas[codigo] = {
        "time_limit": datetime.now(timezone.utc) + timedelta(minutes=1),
        "codigo": codigo,
        "anfitrion": anfitrion,
        "ronda": 1,
        "timer_remaining_ms": TIMER_DURATION_MS,
        "timer_running": False,
        "timer_ends_at": None,
        "personajes": elegibles,
        "jugadores": [{"name": anfitrion, "personaje": personaje_anfitrion, "puntaje": 0, "pidiendo": False, "ya_pidio": False, "votos": [] }]
    }
    return salas[codigo], 201


@app.route("/api/salas/<codigo>/jugadores", methods=["POST"])
def join_sala(codigo):
    sala = salas.get(codigo)
    if not sala:
        return {"message": "Sala no encontrada"}, 404
    data = request.get_json()
    for jugador in sala["jugadores"]:
        if jugador["name"] == data.get("name"):
            return salas[codigo], 200

    if len(sala["jugadores"]) >= len(sala["personajes"]):
        return {"message": "No quedan personajes disponibles para otro jugador."}, 409

    personajes_usados = {jugador["personaje"]["name"] for jugador in sala["jugadores"]}
    personajes_disponibles = [
        personaje for personaje in sala["personajes"]
        if personaje["name"] not in personajes_usados
    ]
    personaje_nuevo = random.choice(personajes_disponibles)
    sala["jugadores"].append({"name":data.get("name"), "personaje": personaje_nuevo, "puntaje": 0, "pidiendo": False, "ya_pidio": False, "votos": [] })
    publicar_sala(codigo)
    return salas[codigo], 200

@app.route("/api/salas/<codigo>", methods=["GET"])
def get_sala(codigo):
    sala = salas.get(codigo)
    if not sala:
        return {"message": "Sala no encontrada"}, 404
    if datetime.now(timezone.utc) > sala["time_limit"]:
        avanzar_ronda(codigo)
    return sala, 200

@app.route("/api/next-round/<codigo>", methods=["POST"])
def next_round(codigo):
    sala = salas.get(codigo)
    if not sala:
        return {"message": "Sala no encontrada"}, 404
    avanzar_ronda(codigo)
    publicar_sala(codigo)
    return sala, 200

@socketio.on("sala:entrar")
def entrar_sala(data):
    codigo, name = data.get("codigo"), data.get("name")
    sala = salas.get(codigo)
    conexiones[request.sid] = { "codigo": codigo, "name": name }
    join_room(codigo)
    publicar_sala(codigo)
    return { "ok": True }

def publicar_sala(codigo):
    sala = salas.get(codigo)
    actualizar_temporizador(sala)
    estado = {
        **sala,
        "time_limit": sala["time_limit"].isoformat()
    }
    socketio.emit("sala:estado", estado, to=codigo)

@socketio.on("temporizador:iniciar")
def iniciar_temporizador():
    conexion, sala = obtener_sala_anfitrion()
    if not sala:
        return {"ok": False, "message": "Solo el anfitrión puede controlar el tiempo."}
    actualizar_temporizador(sala)
    if sala["timer_remaining_ms"] == 0:
        return {"ok": False, "message": "El tiempo terminó; reinícialo para comenzar de nuevo."}
    if not sala["timer_running"]:
        sala["timer_running"] = True
        sala["timer_ends_at"] = int(time.time() * 1000) + sala["timer_remaining_ms"]
    publicar_sala(conexion["codigo"])
    return {"ok": True}

@socketio.on("temporizador:pausar")
def pausar_temporizador():
    conexion, sala = obtener_sala_anfitrion()
    if not sala:
        return {"ok": False, "message": "Solo el anfitrión puede controlar el tiempo."}
    actualizar_temporizador(sala)
    sala["timer_running"] = False
    sala["timer_ends_at"] = None
    publicar_sala(conexion["codigo"])
    return {"ok": True}

@socketio.on("temporizador:reiniciar")
def reiniciar_temporizador():
    conexion, sala = obtener_sala_anfitrion()
    if not sala:
        return {"ok": False, "message": "Solo el anfitrión puede controlar el tiempo."}
    actualizar_temporizador(sala)
    sala["timer_remaining_ms"] = TIMER_DURATION_MS
    sala["timer_running"] = True
    sala["timer_ends_at"] = int(time.time() * 1000) + TIMER_DURATION_MS
    publicar_sala(conexion["codigo"])
    return {"ok": True}

@socketio.on("sala:pressEmoji")
def send_emoji(data):
    emoji, name, codigo = data.get("emoji"), data.get("name"), data.get("codigo")
    print("emitire", emoji, name, codigo)
    socketio.emit("sala:emoji", {"emoji": emoji, "name": name}, to=codigo)

@socketio.on("sala:cederAnfitrion")
def ceder_anfitrion(data=None):
    conexion = conexiones.get(request.sid)
    if not conexion:
        return {"ok": False, "message": "No se pudo identificar la conexión."}
    sala = salas.get(conexion["codigo"])
    if not sala or sala["anfitrion"] != conexion["name"]:
        return {"ok": False, "message": "Solo el anfitrión actual puede ceder el rol."}
    nuevo_anfitrion = data.get("jugador") if isinstance(data, dict) else None
    if not isinstance(nuevo_anfitrion, str) or nuevo_anfitrion == conexion["name"]:
        return {"ok": False, "message": "Selecciona un jugador válido distinto del anfitrión."}
    if not any(jugador["name"] == nuevo_anfitrion for jugador in sala["jugadores"]):
        return {"ok": False, "message": "El jugador seleccionado no está en la sala."}
    sala["anfitrion"] = nuevo_anfitrion
    publicar_sala(conexion["codigo"])
    return {"ok": True}

@socketio.on("acierto:pedir")
def pedir_acierto():
    conexion = conexiones[request.sid]
    sala = salas[conexion["codigo"]]
    for jugador in sala["jugadores"]:
        if jugador["name"] == conexion["name"]:
            if jugador["ya_pidio"] == True:
                return
            jugador["pidiendo"] = True
            jugador["ya_pidio"] = True
            jugador["votos"] = []
            publicar_sala(conexion["codigo"])

@socketio.on("acierto:cancelar")
def cancelar_acierto():
    conexion = conexiones[request.sid]
    sala = salas[conexion["codigo"]]
    for jugador in sala["jugadores"]:
        if jugador["name"] == conexion["name"] and jugador["pidiendo"]:
            jugador["pidiendo"] = False
            jugador["ya_pidio"] = False
            jugador["votos"] = []
            publicar_sala(conexion["codigo"])
            return

@socketio.on("acierto:aprobar")
def aprobar_acierto():
    conexion = conexiones[request.sid]
    sala = salas[conexion["codigo"]]
    for jugador in sala["jugadores"]:
        if jugador["pidiendo"] == True:
            if conexion["name"] == jugador["name"] or conexion["name"] in jugador["votos"]:
                return
            jugador["votos"].append(conexion["name"])
            if len(jugador["votos"]) >= (len(sala["jugadores"]) // 2):
                jugador["puntaje"] += 1
                avanzar_ronda(conexion["codigo"])
            publicar_sala(conexion["codigo"])
            return


if __name__ == "__main__":
    app.run(debug=True)
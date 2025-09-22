import asyncio
import base64
import ctypes
import http.server
import json
import os
import socketserver
import ssl
import threading
import time
import winreg
from typing import Any

import websockets
import win32con
import win32gui
import win32ui
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from pywebpush import WebPushException, webpush
from gestor_archivos_cs import gestor_archivos_cs
from extraer_estado_cliente import LogWatcher
from seleccion_mapas import seleccion_mapas

# Archivos donde guardaremos las claves
PRIVATE_KEY_FILE = "vapid_private_key.pem"
PUBLIC_KEY_FILE = "vapid_public_key.pem"
SERVER_CERT_PATH = "certs/server_cert.pem"
SERVER_KEY_PATH = "certs/server_key.pem"
CERT_PATH = "certs/ca_cert.crt"

def load_or_generate_keys():
    if os.path.exists(PRIVATE_KEY_FILE) and os.path.exists(PUBLIC_KEY_FILE):
        # 🔹 Cargar claves existentes
        with open(PRIVATE_KEY_FILE, "rb") as f:
            private_key_obj = serialization.load_pem_private_key(
                f.read(),
                password=None
            )

        with open(PUBLIC_KEY_FILE, "rb") as f:
            public_key_obj = serialization.load_pem_public_key(f.read())

    else:
        # 🔹 Generar nuevas claves
        private_key_obj = ec.generate_private_key(ec.SECP256R1())
        public_key_obj = private_key_obj.public_key()

        # Guardar en PEM
        with open(PRIVATE_KEY_FILE, "wb") as f:
            f.write(
                private_key_obj.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption()
                )
            )

        with open(PUBLIC_KEY_FILE, "wb") as f:
            f.write(
                public_key_obj.public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo
                )
            )

    return private_key_obj, public_key_obj


# ======================
# Uso en tu código
# ======================

private_key_obj, public_key_obj = load_or_generate_keys()

# ✅ Private key en DER -> Base64 urlsafe
private_bytes = private_key_obj.private_bytes(
    encoding=serialization.Encoding.DER,
    format=serialization.PrivateFormat.PKCS8,
    encryption_algorithm=serialization.NoEncryption()
)
VAPID_PRIVATE_KEY = base64.urlsafe_b64encode(private_bytes).decode('utf-8').rstrip("=")

# ✅ Public key en DER/X9.62 -> Base64 urlsafe
public_bytes = public_key_obj.public_bytes(
    encoding=serialization.Encoding.X962,
    format=serialization.PublicFormat.UncompressedPoint
)
VAPID_PUBLIC_KEY = base64.urlsafe_b64encode(public_bytes).decode('utf-8').rstrip("=")

VAPID_CLAIMS = {"sub": "mailto:example@example.com"}

print(VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY)

SUBS_FILE = "subscriptions.json"
cfg = {
    "ACEPTAR_AUTOMATICAMENTE_PARTIDAS" : True

}

subscriptions = []
# Cargar suscripciones al iniciar (si existe)
if os.path.exists(SUBS_FILE):
    with open(SUBS_FILE, "r", encoding="utf-8") as f:
        subscriptions = json.load(f)

html_home = open("home_page/home.html",mode="rb").read()

estados =  {
    #SACAR ESTO Y  PONERLO COMO VARIABLE
    "2" : "Menu",
    "3" : "confirmacion_partida",
    "4" : "seleccion_mapa",
    "5" : "cargando_partida",
    "6" : "calentamiento",
    "7" : "compra",
    "8" : "jugando",
    "9" : "bomba_plantada",
    "10" : "fin_ronda",
    "11" : "modo_no_competitivo"

} #  AGREGAR TIEMPO A LOS ESTADOS DE PARTIDA

# ----------------------------
# Handler HTTP
# ----------------------------


#REVISAR SI ULTIMO MENSAJE INTERFIERE CON EL ENVIO DE MENSAJES
class Handler(http.server.BaseHTTPRequestHandler):
    
    juego_abierto = False
    estado_anterior = None
    estado = None
    sub_estado = None
    en_partida = False
    idle = False
    ronda_actual = -1
    modo_competitivo = None
    ultimo_timespam = None
    logwatch = None
    ultimo_mensaje = None
    mapa_actual = None
    def cambiar_estado(nombre_estado):
        Handler.estado_anterior = Handler.estado
        Handler.estado = nombre_estado

    #ACEPTAR DESDE NGROK
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(html_home)
        
        elif self.path == "/vapidPublicKey":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()

            # Enviar la clave como JSON
            payload = {"publicKey":  VAPID_PUBLIC_KEY}
            self.wfile.write(json.dumps(payload).encode("utf-8"))

            
        elif self.path == "/service-worker.js":
            self.send_response(200)
            self.send_header("Content-type", "application/javascript")
            self.end_headers()
            self.wfile.write(b"""
const iconos = {

}
            
self.addEventListener('push', event => {
    const data = event.data ? event.data.text() : 'Mensaje sin datos';
    event.waitUntil(
        self.registration.showNotification("Notificacion Demo", {
            body: data,
            tag : 1,
            renotify: true,
            badge : "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAGAAAABgBAMAAAAQtmoLAAAAAXNSR0IB2cksfwAAAAlwSFlzAAAOxAAADsQBlSsOGwAAACFQTFRFAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAbdFIwQAAAAt0Uk5TAP+wgNCgQHCQIMAZ4IAwAAAA/UlEQVR4nO2S2w3CMAxFbQT/ZSLEJDACTICYgI7ACIzCHCBIO0Fp0oT6kVZUfFVy/vw4yb2xESYeNMAAAwwwwIBZAWuSeQMWfbh4kRq4CNCOpqIRNDWLKpT9bY5e+QPgWASO4W1VONAdGWBUUbW9K0kecN8cj+hZTwR8YXPDaKFv8RIGgW4O4Sn6cDrLpzDYAT6VB3xafEECiAYO8Ac6gFsYnyJEYPUYAqSiCBALjOCrGnSg9MzMhM3jRRwcVLioVkWUnhngjtc80Ks8lywUq6oAtarqkyRQF38BjuvdlZB+Ka/5dAA1hrQaOQmXvRx7BKYdAwwwwAADDJgJ8AGoBmphynQaLwAAAABJRU5ErkJggg==",
            icon :   "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAIAAABt+uBvAAAAAXNSR0IArs4c6QAAAARnQU1BAACxjwv8YQUAAAAJcEhZcwAADsMAAA7DAcdvqGQAAAdCSURBVHhe7Zh5TFRXFMbHxqqtNjFWRdxS41aXEhFxa6y7tWpqXFKXak1s09Ql0hhtUzUqVqowoIhLXACRzQGVIoogjMwMM4wwrRsIgsYtarUqY1GsC+D0nHvPDAPOIM5o+ef88r3Lfffc+73z7ty3oWAYhmEYhmEYhmEYhmEYhmEYhmEYhmEYhmEYhmEYhmkoOnb+aMXqdUnJKQajMTvnZLYBSz1UcsRutWDXiFGDUWfIwVLs6o0n884UeHp2IDvBu02aLli0JPHgYdOpM2cLL5w7Xwg6KyTrqAKroJ4vZNstKMo/X1RYVFx86Vpbj3bSU280FRSX5OdfQJ8C0rnzRQ5l61DdLb8wJnZ/l67dpVu9aNHigyOpmRa3yS+8QI6C9RuUVS8o5CbGPJP0nDLtK2pym5GjxkrPV9Cpc5eyJ89pkAVO6GXVaq+5+wIFBTBt+iwyVSg0hj9ET+hRZSHZjULZ2h2rylIpxiLjxk+StibTadEAwytFxTVwrLnssfSsi2bNmssRkA6epVU2bC3OJQZbLHfv/0OmMDv6PGh58eIZOkOP2kPqpSooxfzcuHlb2vbp64X7VkR6NNv2dbmLLY4QllDgHPX16iednZKaJq4sHFSBFTdYsPhH6Tnz62+o6Q0xd9630jl0205qcgOcNtzwnL28faSzY7r36IUjRNdbt+4sXfbLylVrg0PCNio3bwzaHBS8BaQM3hKo3BQYtDlQKRQUGqgMhahN0BgSsu3LydOkJ3DnXqmwtTwsLw8ICFy02G/12vVrUL9i6S9ELVY5alnr/5v/ug3DR4whX4WiQ8dOEZFR4RGRe8IjsRK5dzfUxS5VIiJ3h1dXwiP2QggEleDgkB07dj19CosaFhieMtxWyNcZ+xMOyTOpktdIqfn7BUso5iqDhg4Dq0rr8n5WadmydRfFGpTFfsvLHpVDSnjlijXhHxBIMYc0adLMdo3arlhtTi6FXUWjN6IhZgAF5lFqLqNYw+G3dDmeJ1AFN366mXi0a09hhyxc5Ce62WYJGeA7mMIu0b5DJzISPxHcZ6GcNnUmhRuO6zdvi3wqYJOnnHwkjWLOeFyB2cOCkycDXLxynWKu8vPKVWiJVzciniuWu/fM982PSh88KpWlA5WXmsvND8rv3X8YHavy8HD8w06ZOuPAoaTjGeq09IyMTHVGZmb68ay0dJD6WHo6Ka2G0tLSU1OP6cWilqcqZgefX979fcnXIaNGjxN9xZWF43CbMXMOhV0lbPt24QUzLpJxlf4+A8nRSpY+h2JvgpKSq+TrDG02Hg9mpxIuSFpAr7ql14MfFi5BIzS0mtYEfxDniC54g7j99x1yFChDQkUI3qjcnXrJ9BmzydohXbv1FN3gSJVYiMyCQsIo7AaNGzepEDdm6ekAPJwQUb1+CfjJxOR+4tWfTBUKEYBGCIEvXCnQ3/WZOn22kHydsSd8H/QT9vJVFautPmxNYffo1cer4vUzty4fXCQyn5FjxklDWpUyX5g/977u0o5rpa1T7J/uApyhjBOvGvY6wBf83HnzlSFbgkDBofKFs5YCoVRCh1D/9YHqE1qZigDzAdpYv90vXrkmW2xcunw1al9s3P6EuHgVliSoC6lsLdQYv1+lSjgYGrbDd+BQ6VkXy35aQcchMCGfAYMo3BAYjCaZigDz0ej0MjRs+EjRWOM37edd5wPITe6YzXQcK8UllynWEHh7D6A8CJyLsZ9PkNFMrU40VU9QUcklGXorjBs/CQ9S8xqbMHEKhRsC1cEUysPK9Ru3ZKh1Gw/RIG+U8ATDP2PHT5TRt0KGRi+PaE+WRqfO0p3Q6rN0qBNYGmCRa7INWp0BG7V6jEKp0auzsjVa/Z9nC+C1TXq2beuZmJSSazplOJlXSzm5pjqkzzVpDPLthu47kvnfLZDOe6KiYReTtUs4XnUoOk4VE6+KjU2MiVPFxifGxCfExCVAGVuH4hKTj6T7+A6Rzk65ePUKHMN+xTp9Hr+Kps3ek55/3b5PTa5in8GDsifSFngKn004eVDWmEGXId86UGuyoR98altzggPbHqwwb3aiVpuoA2xQg59OGvb38RUROQreqmSlPoJD45cRutOGDP30M+n8fnP5nzzoUYlpYh8h3HDmrHkLkedLopcmfPlUbtoqneti8BD8XwQeRJzqa0rMJsoCr5rSMEONT2jx8va6AkPYpCFUkRGj6d1HUvYvftPBx3el5XnNTOorKMga3hvaeJBv3azxD6ARrqLPyZNW3brLN/I3gC4nr2XLVtLWxheTJlPYbTLVOjKtDz0/7r0xODQpJfX3lKNJh48mJVsFdXvZ2q2hw0dTA4JCGjV6R/pMnzErPvFA+N69EVH7nCmSKlH2jULRkfuiw7bvnD1nnmf7jtLwZXr07L1tx87klFTI4VC1jlhl3yhVuxEGHsvU9OnrRY4MwzAMwzAMwzAMwzAMwzAMwzAMwzAMwzAMwzAMwzD/GwrFf0CJpKid19mAAAAAAElFTkSuQmCC",
            
            actions: [
            { action: "pedir_timeout", title: "Pedir Timeout" }
            ]
         })   
    );
});
""")

        elif self.path == "/manifest.json":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(b"""
{
  "name": "Demo PWA Push",
  "short_name": "PushDemo",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#ffffff",
  "theme_color": "#000000"
}
""")
        

        #CREAR UNA MINIVENTANA EN EL CLIENTE CUANDO SE DESCARGUE EL CERTIFICADO
        elif self.path == "/certificado":
            
            if os.path.exists(CERT_PATH):
                self.send_response(200)
                self.send_header("Content-Type", "application/x-x509-ca-cert")
                self.send_header("Content-Disposition", f'attachment; filename="{os.path.basename(CERT_PATH)}"')
                self.end_headers()

                with open(CERT_PATH, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.send_error(404, "Certificado no encontrado")

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/subscribe":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            subscription = json.loads(body)

            if subscription not in subscriptions:
                subscriptions.append(subscription)
                # Guardar en archivo
                with open(SUBS_FILE, "w", encoding="utf-8") as f:
                    json.dump(subscriptions, f, ensure_ascii=False, indent=2)
                print("✅ Nueva suscripción registrada")
            else:
                print("⚠ Suscripción ya existente, no se guardó")
            
            
            
            
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
        
        if self.path == "/gsi":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            #REDICCIONAR A WEBSOCKET
            data = json.loads(post_data)
            
            if data is None:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"No data received")
                return
            
            auth = data.get("auth")
            if auth is None or auth.get("token") != "Q79v5tcxVQ8u":
                self.send_response(401)
                self.end_headers()
                self.wfile.write(b"Bad Auth")
                return
            
            self.parsear_respuesta(data)
            
            #falta VALIDAR QUE logwatch se haya creado
            if Handler.en_partida:
                Handler.sub_estado = None
                print("parando logwatcher")
                Handler.logwatch.stop_watching()
            
            elif Handler.juego_abierto :
                print("iniciando logwatcher")
                Handler.logwatch.start_watching()
            
            
            if Handler.estado == "compra" and Handler.idle and Handler.estado_anterior != "compra":
                print("COMPRA IDLE")
                
                mensaje = f"Inicio de Ronda {Handler.ronda_actual} en idle, {Handler.mapa_actual}"

                if mensaje != Handler.ultimo_mensaje:
                    self.enviar_notificacion(mensaje)
                    Handler.ultimo_mensaje = mensaje
            
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")


    def parsear_respuesta(self, json_data):
       
        #print(json_data)
        try:
            
            if json_data.get("provider") and Handler.sub_estado is None: #EVITAR SOBREESCRIBIR CUANDO YA SE ESTA EN EL MENU
                #REALIZAR VALIDACIONES CON KEY
                llaves = json_data.keys()
                if len(json_data) == 2 or (len(json_data) == 3 and json_data.get("previously")) :
                    Handler.cambiar_estado("menu")
                    Handler.en_partida = False
                    Handler.sub_estado = None
                    return
            
            if json_data.get("map") is None:
                return

            if json_data.get("map").get("mode") != "competitive":
                Handler.cambiar_estado("modo_no_competitivo")
                Handler.modo_competitivo = False
                return
            else:
                Handler.modo_competitivo = True
            
            
            Handler.en_partida = True
            Handler.mapa_actual = json_data.get("map").get("name")
            Handler.ronda_actual = json_data.get("map").get("round")
            

            round_data = json_data.get("round", {})
            prev_data = json_data.get("previously", {}).get("round", {})
            fase = round_data.get("phase")
            bomba = round_data.get("bomb")
            
            anterior_fase = prev_data.get("phase")
            anterior_bomba = prev_data.get("bomb")
            
            if fase == "freezetime":
                Handler.cambiar_estado("compra")
            #AGREGAR ACTUALIZACION DE TIMESTAMP SI ES QUE ES NULL
            elif anterior_fase == "freezetime" and fase == "live":
                Handler.ultimo_timespam =  json_data.get("provider").get("timestamp")
                Handler.cambiar_estado("jugando")

            elif anterior_bomba is None and bomba == "planted":
                Handler.ultimo_timespam =  json_data.get("provider").get("timestamp")
                Handler.cambiar_estado("bomba_plantada")
            elif fase == "over":
                Handler.cambiar_estado("fin_ronda")


        except Exception as e:
            print("Error al parsear:", e.args)

    #AGREGAR CONFIGURACION EN CASO DE NO QUERER HACER RUIDO O DEMAS
    def enviar_notificacion(self, mensaje):
        for sub in list(subscriptions):
            try:
                webpush(
                    subscription_info=sub,
                    data=mensaje,
                    vapid_private_key=VAPID_PRIVATE_KEY,
                    vapid_claims=VAPID_CLAIMS
                )
            except WebPushException as e:
                print("❌ Error enviando:", e)
    def log_message(self, format: str, *args: Any) -> None:
        return  # Silenciar logs

    #__str__ devuelve la clase
    def estados_a_diccionario():
        return {'juego_abierto' : Handler.juego_abierto,
                'estado' : Handler.estado,
                'en_partida' : Handler.en_partida,
                'idle' : Handler.idle,
                'ronda_actual' : Handler.ronda_actual,
                'modo_competitivo' : Handler.modo_competitivo,
                'ultimo_timespam' : Handler.ultimo_timespam,
                'mapa_actual' : Handler.mapa_actual,
                'sub_estado' : Handler.sub_estado
                }




def obtener_ruta_steam():
    try:
        clave = r"SOFTWARE\Wow6432Node\Valve\cs2"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, clave) as key:
            valor, _ = winreg.QueryValueEx(key, "InstallPath")
            return valor
    except Exception as e:
        print("Error al leer el registro:", e)
        return None
    




def juego_abierto():
    try:
        win32ui.FindWindow(None, "Counter-Strike 2")
    except win32ui.error:
        return False
    else:
        return True


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint, ),
                ("dwTime", ctypes.c_uint)]

def tiempo_inactivo():
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
        millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
        return millis / 1000.0  # segundos
    return 0

TIEMPO_MINIMO_CONSIDERAR_IDLE = 3
def validar_estados():
    while True:
        if not juego_abierto():
            Handler.juego_abierto = False
            Handler.en_partida = False
        else:
            Handler.juego_abierto = True
        
        Handler.idle = tiempo_inactivo() > TIEMPO_MINIMO_CONSIDERAR_IDLE

        #print(Handler.a_string())
        time.sleep(1)

clientes = set()
sm = seleccion_mapas()

async def recibir_mensajes(websocket):
    """Escucha mensajes desde un cliente específico"""
    try:
        async for mensaje in websocket:
            try:
                if mensaje == "SOLICITAR_TIMEOUT":
                   
                    hwnd = win32gui.FindWindow(None, "Counter-Strike 2")
                    sm.focus_app()
                    print("INTENTANDO SOLICITAR TIMEOUT", hwnd)
                    KEYEVENTF_KEYUP = 0x0002
                    VK_SCROLL = 0x91  # ScrollLock

                    ctypes.windll.user32.keybd_event(VK_SCROLL, 0, 0, 0)
                    time.sleep(0.05)
                    ctypes.windll.user32.keybd_event(VK_SCROLL, 0, KEYEVENTF_KEYUP, 0)

                    continue

                    
                data = json.loads(mensaje)
                print(f"Mensaje recibido: {data}")

                # Verifica si es la acción de click en un mapa
                if data.get("accion") == "mapa_seleccionado" and "mapa" in data:
                    nombre_mapa = data["mapa"]
                    sm.clickear_mapa_premier(nombre_mapa)  
                    print(f"Se hizo click en el mapa: {nombre_mapa}")

                #ACA NO SE ESTA VALIDANDO QUE EL JUEGO ESTE ABIERTO
                elif data.get("accion") == "aceptar_partida":
                    sm.clickear_aceptar_partida()

                elif data.get("accion") == "seleccionar_premier":
                    sm.seleccionar_modo_juego("premier")
                elif data.get("accion") == "seleccionar_competitivo":
                    sm.seleccionar_modo_juego("competitive")
                elif data.get("accion") == "buscar_partida":
                    sm.buscar_partida()

            except json.JSONDecodeError:
                print("Mensaje no es JSON válido:", mensaje)

    except websockets.exceptions.ConnectionClosed:
        print("Cliente desconectado")

async def ws_handler(websocket):
    print("LLEGO UN HANDSHAKE")
    clientes.add(websocket)
    try:
        await websocket.send(json.dumps(Handler.estados_a_diccionario()))
        await recibir_mensajes(websocket)
    finally:
        clientes.remove(websocket)


#CREAR FUNCION EN QUE PERMITA VALIDAR QUE EL ESTADO TIENE VALIDES, COMO SI ESTA EN MENU ES PORQUE TODAS LAS VARIABLES LO DICEN
async def broadcaster():
    respuesta_anterior = None
    while True:
        if clientes:
            res = {"estados" : None, "mapas" : None}

            if Handler.juego_abierto and not Handler.en_partida and Handler.sub_estado == "seleccion_mapas":
                #las 3 primeras etapas tienen mapas seleccionables
                etapa_seleccion = sm.etapa_actual()
                print("Etapa seleccion", etapa_seleccion)
                if etapa_seleccion is None:
                    print("NO SE ENCONTRO LA ETAPA DE SELECCION")
                
                    #and etapa_seleccion <= 2:
                res["mapas"] = sm.extraer_mapas()
            
            res["estados"] = Handler.estados_a_diccionario()

            desconectados = set()
            for c in clientes:
                try:
                    await c.send(json.dumps(res))
                except websockets.exceptions.ConnectionClosedOK:
                    desconectados.add(c)
            clientes.difference_update(desconectados)
        await asyncio.sleep(0.5)  # enviar cada 0.5s, ajustar según necesidad

def run_ws():
    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_context.load_cert_chain(certfile=SERVER_CERT_PATH, keyfile=SERVER_KEY_PATH)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    # Cambiar ws a wss con SSL
    ws_server = websockets.serve(ws_handler, "0.0.0.0", 54545, ssl=ssl_context)
    loop.run_until_complete(ws_server)
    loop.create_task(broadcaster())
    loop.run_forever()


#REVISAR COMO MANTENER LAS SUBSCRIPCIONES 
if __name__ == "__main__":
    puerto = 54544
    ruta_steam = obtener_ruta_steam()
    #MOVER AL GESTOR Y OBTENER LA RUTA DE STEAM DESDE LA CLASE
    gestor_archivos = gestor_archivos_cs()

    if ruta_steam:
        gestor_archivos.crear_archivo_gsi(ruta_steam, True)
        gestor_archivos.crear_bind_timeout(ruta_steam, tecla="ScrollLock", sobreescribir=True)

    def cambiar_estado(id_estado):
        if id_estado == 1:
            #TALVEZ EL MENSAJE LLEGA ANTES DE QUE APARESCA EL BOTON
            print("Cambio de estado LogWatcher", id_estado)
            if cfg.get("ACEPTAR_AUTOMATICAMENTE_PARTIDAS") :
                sm.clickear_aceptar_partida()
                return 
            
            Handler.sub_estado = "confirmar_partida"        

        if id_estado == 3:
            Handler.sub_estado = "seleccion_mapas"
    
    Handler.logwatch = LogWatcher(os.path.join(ruta_steam, r"game\csgo\console.log"), cambiar_estado)
    Handler.logwatch.start()

    threading.Thread(target=run_ws, daemon=True).start()

    validacion_estados = threading.Thread(target=validar_estados, daemon=True)
    validacion_estados.start()

    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_context.load_cert_chain(certfile=SERVER_CERT_PATH, keyfile=SERVER_KEY_PATH)

    # Crear servidor TCP normal
    with socketserver.TCPServer(("", puerto), Handler) as httpd:
        # Envolver socket con SSL
        httpd.socket = ssl_context.wrap_socket(httpd.socket, server_side=True)
        print(f"Servidor HTTPS corriendo en https://localhost:{puerto}")
        httpd.serve_forever()
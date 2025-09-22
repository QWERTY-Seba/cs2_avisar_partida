
import cv2
import win32gui
import win32con
import mouse
import win32ui
from ctypes import windll
import numpy as np
import base64
import ctypes
import time
#APLICAR ANALISIS ANTES DE DEVOLVER COSAS O ANTES DE CLICKEAR COSAS
#AGREGAR MANERA DE DETECTAR  CS2 EN CASO DE PERDER EL HWND O QUE SE ABRA ANTES DE TIEMPO,ETC
class seleccion_mapas:
    def __init__(self):
        self.resolucion_pantalla = (2560,1080)
        self.ancho_cuadrado_mapa = 142
        #CAMBIAR NOMBRES A OFICIALES
        #X Y
        self.coordenadas_premier = {
            "de_overpass" : (947,325),
            "de_inferno" : (1209, 211),
            "de_mirage" : (1471,325),
            "de_train" : (1525,590),
            "de_dust2" : (1349,827),
            "de_nuke" : (1069, 827),
            "de_ancient" : (893,590)
        }
        self.pos_extraer_validar_mapa_competitivo = {
            "x" : 621, "x_offset" : 268,
            "y_top" : 184, "y_bottom" :  590,
            "cantidad_columnas" : 7,
            "altura_check" : 24

        }

        #NORMALIZAR TODA ESTA WEA PORFAVOR, MUCHA REPETICION
        #AJUSTAR OFFSET, CREAR OFFSET ACUMULADO DE 1 POR CADA 1 VISITADO, NO SE ESTA CONSIDERANDO AL CALCULAR
        self.pos_validar_mapa_competitivo = {
            'de_dust2' :  (621, 184),
            'de_mirage' :  (889, 184),
            'de_inferno' :  (1156, 184),
            'de_ancient' :  (1424, 184),
            'de_nuke' :  (1692, 184),
            'de_train' :  (1960, 184),
            'de_overpass' :  (2228, 184),
            'de_anubis' :  (621, 590),
            'de_vertigo' :  (889, 590),
            'de_jura' :  (1156, 590),
            'de_grail' :  (1424, 590),
            'de_agency' :  (1692, 590),
            'de_office' :  (1960, 590),
            'de_italy' :  (2228, 590)
            
        }
        self.coordenadas_competitivo = {
            'play': {'px': (1308, 33), 'rel': (51.09, 3.06)}, 
            'matchmaking': {'px': (1142, 91), 'rel': (44.61, 8.43)},
            'premier': {'px': (931, 131), 'rel': (36.37, 12.13)}, 
            'competitive': {'px': (1042, 131), 'rel': (40.7, 12.13)}, 

            'de_dust2': {'px': (524, 366), 'rel': (20.47, 33.89)},
            'de_mirage': {'px': (776, 325), 'rel': (30.31, 30.09)}, 
            'de_inferno': {'px': (1072, 362), 'rel': (41.88, 33.52)},
            'de_ancient': {'px': (1338, 374), 'rel': (52.27, 34.63)},
            'de_nuke': {'px': (1598, 369), 'rel': (62.42, 34.17)}, 
            'de_train': {'px': (1865, 368), 'rel': (72.85, 34.07)},
            'de_overpass': {'px': (2139, 365), 'rel': (83.55, 33.8)},
            'de_anubis': {'px': (529, 775), 'rel': (20.66, 71.76)}, 
            'de_vertigo': {'px': (800, 776), 'rel': (31.25, 71.85)}, 
            'de_jura': {'px': (1068, 781), 'rel': (41.72, 72.31)}, 
            'de_grail': {'px': (1338, 770), 'rel': (52.27, 71.3)}, 
            'de_agency': {'px': (1596, 779), 'rel': (62.34, 72.13)},
            'de_office': {'px': (1870, 773), 'rel': (73.05, 71.57)}, 
            'de_italy': {'px': (2138, 776), 'rel': (83.52, 71.85)},

            'go': {'px': (2322, 1031), 'rel': (90.7, 95.46)}, 
            'seleccion_mapa_label': {'px': (620, 185), 'rel': (24.22, 17.13)},
            'mapa_seleccionado_label_2': {'px': (626, 586), 'rel': (24.45, 54.26)}
        }


        self.coordenadas_etapa = [(561,84),(1997,84)]
        self.altura_etapa = 84
        self.final_etapa = [845,1133,1421,1709,1997]
    def generar_posiciones_mapas(self):

        mapas = [
            'de_dust2', 'de_mirage', 'de_inferno', 'de_ancient', 'de_nuke', 'de_train', 'de_overpass',
            'de_anubis', 'de_vertigo', 'de_jura', 'de_grail', 'de_agency', 'de_office', 'de_italy'
        ]

        cfg = self.pos_extraer_validar_mapa_competitivo
        x_base = cfg["x"]
        y_top = cfg["y_top"]
        x_offset = cfg["x_offset"]
        columnas = cfg["cantidad_columnas"]

        posiciones = {}
        for i, mapa in enumerate(mapas):
            columna = i % columnas
            fila = i // columnas

            x = x_base + columna * x_offset
            y = y_top if fila == 0 else  cfg["y_bottom"]

            posiciones[mapa] = (x, y)

        # imprimir
        # for k, v in posiciones.items():
        #     print(f"{k}: {v}")

        return posiciones

    def extraer_mapas(self):
        img = self.capturar_pantalla_cs2()
        if img is None:
            print("NO SE PUDO CAPTURAR IMAGEN DE CS2")
        if False:
            img = cv2.imread(r"C:\Program Files (x86)\Steam\userdata\1202384437\760\remote\730\screenshots\20250831031348_1.jpg")
        res = {}
        for mapa, coord in self.coordenadas_premier.items():
            x , y =  coord
            frame = img[y:y+self.ancho_cuadrado_mapa, x:x+self.ancho_cuadrado_mapa]
            _, buffer = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            res[mapa] = base64.b64encode(buffer).decode("utf-8")

        return res
    
    def etapa_actual(self):
        try:
            self.focus_app()
        except Exception as e:
            print(e)
        
        img = self.capturar_pantalla_cs2()

        for idx, horizontal in enumerate(self.final_etapa):
            
            b, g, r = img[self.altura_etapa, horizontal, :3]
            if b <= 10 and g <= 10 and r <= 10:
                return idx
        
        return None
        
    #CAMBIAR PARA VALIDAR QUE NO ESTE
    def seleccionar_mapas_premier_jugador(self, preferencias):
        orden = self.etapa_actual


    def clickear_mapa_premier(self, nombre_mapa):
        x , y = self.coordenadas_premier.get(nombre_mapa)

        try:
            self.focus_app()
        except Exception as e:
            print(e)
        
        mitad = self.ancho_cuadrado_mapa // 2
        x += mitad
        y += mitad
        mouse.move(x, y)        
        mouse.click()

    def clickear_mapa_competitivo(self, nombre_mapa):
        x , y = self.pos_validar_mapa_competitivo.get(nombre_mapa)

        try:
            self.focus_app()
        except Exception as e:
            print(e)
        
        mouse.move(x, y)        
        mouse.click()


    def clickear_aceptar_partida(self):
        x , y = (1280, 450)
        
        try:
            self.focus_app()
              
        except Exception as e:
            print(e)
            return False

        mouse.move(x, y)        
        mouse.click()
        return True
        
    def capturar_pantalla_cs2(self):
        hwnd = win32gui.FindWindow(None, "Counter-Strike 2")
        
        if hwnd is None or not hwnd:
            return None
        self.focus_app()
            

        left, top, right, bot = win32gui.GetWindowRect(hwnd)

        if left < 0 or top < 0 or right < 0 or bot < 0:
            return None

        w = right - left
        h = bot - top

        hwndDC = win32gui.GetWindowDC(hwnd)
        mfcDC  = win32ui.CreateDCFromHandle(hwndDC)
        saveDC = mfcDC.CreateCompatibleDC()

        saveBitMap = win32ui.CreateBitmap()
        saveBitMap.CreateCompatibleBitmap(mfcDC, w, h)

        saveDC.SelectObject(saveBitMap)

        # Captura
        result = windll.user32.PrintWindow(hwnd, saveDC.GetSafeHdc(), 3)
        bmpinfo = saveBitMap.GetInfo()
        bmpstr = saveBitMap.GetBitmapBits(True)

        # Convertir BGRA a NumPy array
        imagen_juego = np.frombuffer(bmpstr, dtype=np.uint8).reshape((bmpinfo['bmHeight'], bmpinfo['bmWidth'], 4)).copy()

        # Liberar recursos inmediatamente
        win32gui.DeleteObject(saveBitMap.GetHandle())
        saveDC.DeleteDC()
        mfcDC.DeleteDC()
        win32gui.ReleaseDC(hwnd, hwndDC)

        return imagen_juego  

    #REVISAR SI NO SE PUEDE CAMBIAR FOCUS DESDE UN THREAD
    def focus_app(self):
        hwnd = win32gui.FindWindow(None, "Counter-Strike 2")

        # active_hwnd = win32gui.GetForegroundWindow()

        # if hwnd == active_hwnd:
        #     return True
        
        #PARA EVITAR ACCESO NEGADO
        mouse.move(x = -10000,y = 500)

        # Restaurar si está minimizada
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

        # Permitir que nuestro proceso pueda traer ventana al frente
        # 0x00000001 == ASFW_ANY
        ctypes.windll.user32.AllowSetForegroundWindow(0x00000001)

        # Traer ventana al frente
        win32gui.BringWindowToTop(hwnd)
        win32gui.SetForegroundWindow(hwnd)

        # Verificar si tiene focus
        active_hwnd = win32gui.GetForegroundWindow()
        return hwnd == active_hwnd

    #MOVER EL MOUSE FUERA DE PANTALLA ANTES DE TOMAR FOTO PARA EVITAR OVERLAYS DEL JUEGO
    def extraer_mapas_seleccionados(self):
        """
        Extrae los checks de mapas en escala de grises.
        Retorna un diccionario {mapa: True/False}
        """

        # capturar pantalla (BGRA)
        screenshot = self.capturar_pantalla_cs2()

        # convertir a GRAYSCALE
        if screenshot.shape[2] == 4:
            screenshot_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGRA2GRAY)
        else:
            screenshot_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)

        # referencia del check (solo tamaño, no comparación directa)
        check_ref = cv2.imread("check_mapas.png", cv2.IMREAD_GRAYSCALE)
        h_ref, w_ref = check_ref.shape

        posiciones = self.generar_posiciones_mapas()
        resultados = {}

        for mapa, (x, y) in posiciones.items():
            # validar bordes
            if (y + h_ref > screenshot_gray.shape[0]) or (x + w_ref > screenshot_gray.shape[1]):
                resultados[mapa] = False
                continue

            # recortar en gris
            crop = screenshot_gray[y:y+h_ref, x:x+w_ref]

            # calcular brillo promedio
            mean_val = np.mean(crop)

            # umbral: si es muy brillante → check activo
            resultados[mapa] = mean_val > 200  # ajustar según tu captura

        return resultados

    #AGREGAR VALIDACIONes
    def buscar_partida(self):
        self.focus_app()
        mouse.move(*self.coordenadas_competitivo["go"]["px"])
        time.sleep(0.2)
        mouse.click()
        
    def seleccionar_modo_juego(self, modo):
        if modo not in ["competitive","premier"]:
            return 
        
        self.focus_app()

        mouse.move(*self.coordenadas_competitivo["play"]["px"])
        mouse.click()
        time.sleep(0.2)
        mouse.move(*self.coordenadas_competitivo["matchmaking"]["px"])
        mouse.click()
        time.sleep(0.2)
        mouse.move(*self.coordenadas_competitivo[modo]["px"])
        mouse.click()
        


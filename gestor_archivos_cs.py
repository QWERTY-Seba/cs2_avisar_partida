import os
#CREAR VALIDAR Y AGREGAR TECLA DENTRO DE AUTOEXEC PARA RECARGAR NUESTRO ARCHIVO BIND
class gestor_archivos_cs:
    def crear_archivo_gsi(self, ruta_steam, sobreescribir=True, mantener_si_igual=True):
        ruta_cfg = os.path.join(ruta_steam, r"game\csgo\cfg")
        archivo = os.path.join(ruta_cfg, "gamestate_integration_RONDAS.cfg")

        contenido = '''"RONDAS"
                    {
                    "uri" "https://localhost:54544/gsi"
                    "timeout" "5.0"
                    "buffer"  "0.5"
                    "throttle" "0"
                    "heartbeat" "10.0"
                    "data"
                        {
                        "provider" "1"
                        "round" "1"
                        "map" "1"
                        }
                    "auth"
                    {
                    "token" "Q79v5tcxVQ8u"
                    }
                    }'''

        try:
            os.makedirs(ruta_cfg, exist_ok=True)

            if os.path.exists(archivo):
                with open(archivo, "r", encoding="utf-8") as f:
                    contenido_existente = f.read()

                if contenido_existente == contenido and mantener_si_igual:
                    print(f"El archivo ya existe y el contenido es idéntico: {archivo}")
                    return

                if not sobreescribir:
                    print(f"El archivo ya existe en: {archivo} (no sobrescrito)")
                    return

            # Crear o sobrescribir el archivo
            with open(archivo, "w", encoding="utf-8") as f:
                f.write(contenido)
            print(f"Archivo creado/sobrescrito en: {archivo}")

        except Exception as e:
            print("Error al crear el archivo:", e)


    def crear_bind_timeout(self, ruta_steam, tecla="ScrollLock", sobreescribir=True, mantener_si_igual=True):
        ruta_cfg = os.path.join(ruta_steam, r"game\csgo\cfg")
        archivo = os.path.join(ruta_cfg, "bind_timeout.cfg")

        contenido = f'''bind "{tecla}" "callvote StartTimeOut"'''

        try:
            os.makedirs(ruta_cfg, exist_ok=True)

            if os.path.exists(archivo):
                with open(archivo, "r", encoding="utf-8") as f:
                    contenido_existente = f.read()

                if contenido_existente == contenido and mantener_si_igual:
                    print(f"El archivo ya existe y el contenido es idéntico: {archivo}")
                    return

                if not sobreescribir:
                    print(f"El archivo ya existe en: {archivo} (no sobrescrito)")
                    return

            # Crear o sobrescribir el archivo
            with open(archivo, "w", encoding="utf-8") as f:
                f.write(contenido)
            print(f"Archivo creado/sobrescrito en: {archivo}")

        except Exception as e:
            print("Error al crear el archivo:", e)
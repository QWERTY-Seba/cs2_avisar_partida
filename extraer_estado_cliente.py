import time
import threading
import re

#REVISAR SI YA EXPIRO EL ESTADO
class LogWatcher(threading.Thread):
    def __init__(self, file_path, callback):
        super().__init__(daemon=True)
        self.file_path = file_path
        self.running = False   # controlado por GSI
        self.stop_flag = False # parar completamente el thread
        self.funcion_callback = callback
        self.log_pattern = re.compile(r"^(?:\d{2}\/\d{2} \d{2}:\d{2}:\d{2}) \[Client\] Message received from =\[[\d\w]+:[\d\w]+:\d+:\d+\] \[(\d)\] \d+ byte\(s\)")
        self.id_servidor_actual = None
    #ASEGURARSE AQUI DE QUE EXISTAN LOS PARAMETROS DE INICIACION
    #SI EL JUEGO ESTA ABIERTO Y FALLA N VECES AL INTENTAR EXTRAER ENTONCES ESTA MAL CONFIGURADO O NO ESTA EL ARCHIVO    
    def run(self):
        
        with open(self.file_path, "r", encoding="utf-8", errors="ignore") as f:
            
            f.seek(0, 2)  # ir al final
            while not self.stop_flag:
                if not self.running:
                    time.sleep(1)
                    continue
                
                lines = f.readlines()  # lee TODAS las nuevas líneas
                if not lines:
                    time.sleep(0.5)
                    continue

                for line in lines:
                    match = self.log_pattern.match(line.strip())
                    if not match:
                        continue  
                    print("Match en log watcher", match.group(1))
                    self.funcion_callback(int(match.group(1)))
    
    #EVITAR QUE EXISTAN ESTADOS FANTASMAS QUE PROVOQUEN CAMBIOS, ELIMINAR SI NO SE USAN
    def iniciar_conteo_expiracion_estado():
        pass                
                    
    def start_watching(self):
        self.running = True

    def stop_watching(self):
        self.running = False

    def stop_completely(self):
        self.stop_flag = True
        self.running = False









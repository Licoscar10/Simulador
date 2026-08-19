from collections import deque
from copy import deepcopy


class SimuladorRoundRobin:
    # Esta clase hace toda la simulacion paso a paso.
    def __init__(self, procesos, quantum=2, memoria_total=512):
        self.procesos = deepcopy(procesos)
        self.quantum = quantum
        self.memoria_total = memoria_total
        self.memoria_usada = 0
        self.memoria_maxima = 0
        self.tiempo = 0
        self.cpu_ocupada = 0
        self.cola_listos = deque()
        self.en_cpu = None
        self.quantum_usado = 0
        self.linea_tiempo = []
        self.eventos = []

    def registrar(self, texto):
        self.eventos.append(f"t={self.tiempo}: {texto}")

    def admitir_procesos(self):
        for proceso in sorted(self.procesos, key=lambda p: (p.llegada, p.pid)):
            if proceso.admitido or proceso.llegada > self.tiempo:
                continue

            memoria_disponible = self.memoria_total - self.memoria_usada
            if proceso.memoria <= memoria_disponible:
                proceso.admitido = True
                proceso.tiempo_admision = self.tiempo
                proceso.estado = "LISTO"
                self.memoria_usada += proceso.memoria
                if self.memoria_usada > self.memoria_maxima:
                    self.memoria_maxima = self.memoria_usada
                self.cola_listos.append(proceso)
                self.registrar(f"{proceso.pid} entra en memoria y queda LISTO.")
            else:
                proceso.estado = "ESPERA_MEMORIA"

    def desbloquear_procesos(self):
        for proceso in self.procesos:
            if proceso.estado == "BLOQUEADO" and proceso.bloqueado_hasta == self.tiempo:
                proceso.estado = "LISTO"
                proceso.bloqueado_hasta = None
                self.cola_listos.append(proceso)
                self.registrar(f"{proceso.pid} termina su E/S y vuelve a LISTO.")

    def sumar_espera(self):
        for proceso in self.procesos:
            if proceso.estado == "LISTO":
                proceso.espera_cpu += 1

    def tomar_cpu(self):
        if self.en_cpu is None and self.cola_listos:
            self.en_cpu = self.cola_listos.popleft()
            self.en_cpu.estado = "EJECUTANDO"
            self.quantum_usado = 0

            if self.en_cpu.primer_inicio is None:
                self.en_cpu.primer_inicio = self.tiempo

            self.registrar(f"La CPU atiende a {self.en_cpu.pid}.")

    def ejecutar_tick(self):
        self.desbloquear_procesos()
        self.admitir_procesos()
        self.sumar_espera()
        self.tomar_cpu()

        if self.en_cpu is None:
            self.linea_tiempo.append((self.tiempo, self.tiempo + 1, "IDLE"))
            self.tiempo += 1
            return

        if self.en_cpu.espera_cpu > 0:
            self.en_cpu.espera_cpu -= 1

        proceso = self.en_cpu
        self.linea_tiempo.append((self.tiempo, self.tiempo + 1, proceso.pid))
        self.cpu_ocupada += 1
        proceso.restante -= 1
        proceso.ejecutado += 1
        self.quantum_usado += 1
        fin = self.tiempo + 1

        if proceso.restante == 0:
            proceso.estado = "TERMINADO"
            proceso.finalizacion = fin
            self.memoria_usada -= proceso.memoria
            self.registrar(f"{proceso.pid} termina y libera memoria.")
            self.en_cpu = None
            self.quantum_usado = 0
        elif proceso.io_inicio is not None and not proceso.io_realizada and proceso.ejecutado == proceso.io_inicio:
            proceso.io_realizada = True
            proceso.estado = "BLOQUEADO"
            proceso.bloqueado_hasta = fin + proceso.io_duracion
            self.registrar(f"{proceso.pid} se bloquea por E/S.")
            self.en_cpu = None
            self.quantum_usado = 0
        elif self.quantum_usado == self.quantum:
            proceso.estado = "LISTO"
            self.cola_listos.append(proceso)
            self.registrar(f"{proceso.pid} consume su quantum y vuelve a la cola.")
            self.en_cpu = None
            self.quantum_usado = 0

        self.tiempo += 1

    def ejecutar(self):
        for proceso in self.procesos:
            if proceso.memoria > self.memoria_total:
                raise ValueError(f"{proceso.pid} necesita mas memoria de la disponible.")

        while any(proceso.estado != "TERMINADO" for proceso in self.procesos):
            self.ejecutar_tick()

        return self.resultados()

    def resultados(self):
        filas = []
        for proceso in self.procesos:
            filas.append(
                {
                    "PID": proceso.pid,
                    "Usuario": proceso.usuario,
                    "Espera_memoria": proceso.tiempo_admision - proceso.llegada,
                    "Espera_CPU": proceso.espera_cpu,
                    "Respuesta": proceso.primer_inicio - proceso.llegada,
                    "Retorno": proceso.finalizacion - proceso.llegada,
                    "Finalizacion": proceso.finalizacion,
                }
            )

        total = self.tiempo
        resumen = {
            "Tiempo total": total,
            "Utilizacion CPU": (self.cpu_ocupada / total * 100) if total else 0,
            "Memoria maxima": self.memoria_maxima,
            "Espera CPU promedio": sum(f["Espera_CPU"] for f in filas) / len(filas),
            "Respuesta promedio": sum(f["Respuesta"] for f in filas) / len(filas),
            "Retorno promedio": sum(f["Retorno"] for f in filas) / len(filas),
        }
        return filas, resumen

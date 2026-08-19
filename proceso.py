from dataclasses import dataclass, field


@dataclass
class Proceso:
    # Esta clase guarda la informacion del proceso y tambien su estado durante la simulacion.
    pid: str
    usuario: str
    llegada: int
    rafaga: int
    memoria: int
    io_inicio: int | None = None
    io_duracion: int = 0

    restante: int = field(init=False)
    ejecutado: int = 0
    estado: str = "NUEVO"
    admitido: bool = False
    tiempo_admision: int | None = None
    primer_inicio: int | None = None
    finalizacion: int | None = None
    espera_cpu: int = 0
    bloqueado_hasta: int | None = None
    io_realizada: bool = False

    def __post_init__(self):
        # Al principio la rafaga restante es igual a toda la rafaga pedida.
        self.restante = self.rafaga

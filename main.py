import csv
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from proceso import Proceso
from simulador import SimuladorRoundRobin


class Aplicacion(tk.Tk):
    # Esta es la ventana principal. Desde aqui agregamos procesos y corremos la simulacion.
    def __init__(self):
        super().__init__()
        self.title("Simulador Round Robin")
        self.geometry("1180x760")
        self.procesos = []
        self.ultimos_resultados = None

        self.crear_interfaz()
        self.cargar_ejemplo()

    def crear_interfaz(self):
        marco_config = ttk.LabelFrame(self, text="Configuracion")
        marco_config.pack(fill="x", padx=10, pady=8)

        ttk.Label(marco_config, text="Tipo de usuario:").grid(row=0, column=0, padx=5, pady=5)
        self.tipo_usuario = ttk.Combobox(marco_config, values=["Monousuario", "Multiusuario"], state="readonly", width=15)
        self.tipo_usuario.set("Multiusuario")
        self.tipo_usuario.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(marco_config, text="Tipo de tarea:").grid(row=0, column=2, padx=5, pady=5)
        self.tipo_tarea = ttk.Combobox(marco_config, values=["Monotarea", "Multitarea"], state="readonly", width=15)
        self.tipo_tarea.set("Multitarea")
        self.tipo_tarea.grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(marco_config, text="Quantum:").grid(row=0, column=4, padx=5, pady=5)
        self.quantum = ttk.Entry(marco_config, width=8)
        self.quantum.insert(0, "2")
        self.quantum.grid(row=0, column=5, padx=5, pady=5)

        ttk.Label(marco_config, text="Memoria total MB:").grid(row=0, column=6, padx=5, pady=5)
        self.memoria_total = ttk.Entry(marco_config, width=10)
        self.memoria_total.insert(0, "512")
        self.memoria_total.grid(row=0, column=7, padx=5, pady=5)

        marco_entrada = ttk.LabelFrame(self, text="Nuevo proceso")
        marco_entrada.pack(fill="x", padx=10, pady=5)

        campos = [
            ("PID", "pid"),
            ("Usuario", "usuario"),
            ("Llegada", "llegada"),
            ("CPU", "rafaga"),
            ("Memoria MB", "memoria"),
            ("E/S tras CPU", "io_inicio"),
            ("Duracion E/S", "io_duracion"),
        ]

        self.entradas = {}
        for i, (texto, clave) in enumerate(campos):
            ttk.Label(marco_entrada, text=texto).grid(row=0, column=i, padx=3, pady=3)
            entrada = ttk.Entry(marco_entrada, width=12)
            entrada.grid(row=1, column=i, padx=3, pady=3)
            self.entradas[clave] = entrada

        ttk.Button(marco_entrada, text="Agregar", command=self.agregar_proceso).grid(row=1, column=len(campos), padx=6)
        ttk.Button(marco_entrada, text="Eliminar seleccionado", command=self.eliminar_proceso).grid(row=1, column=len(campos) + 1, padx=6)

        self.tabla = ttk.Treeview(self, columns=("pid", "usuario", "llegada", "cpu", "memoria", "io", "iod"), show="headings", height=8)
        for columna, texto in {
            "pid": "PID",
            "usuario": "Usuario",
            "llegada": "Llegada",
            "cpu": "CPU",
            "memoria": "Memoria MB",
            "io": "E/S tras CPU",
            "iod": "Duracion E/S",
        }.items():
            self.tabla.heading(columna, text=texto)
            self.tabla.column(columna, width=120, anchor="center")
        self.tabla.pack(fill="x", padx=10, pady=5)

        botones = ttk.Frame(self)
        botones.pack(fill="x", padx=10, pady=5)
        ttk.Button(botones, text="Ejecutar simulacion", command=self.simular).pack(side="left", padx=5)
        ttk.Button(botones, text="Exportar CSV", command=self.exportar_csv).pack(side="left", padx=5)
        ttk.Button(botones, text="Limpiar", command=self.limpiar).pack(side="left", padx=5)

        marco_resultados = ttk.LabelFrame(self, text="Resultados")
        marco_resultados.pack(fill="both", expand=True, padx=10, pady=5)

        self.resultados = ttk.Treeview(marco_resultados, columns=("pid", "user", "waitm", "waitcpu", "resp", "ret", "fin"), show="headings", height=7)
        for columna, texto, ancho in [
            ("pid", "PID", 80),
            ("user", "Usuario", 100),
            ("waitm", "Espera memoria", 120),
            ("waitcpu", "Espera CPU", 100),
            ("resp", "Respuesta", 100),
            ("ret", "Retorno", 100),
            ("fin", "Finalizacion", 100),
        ]:
            self.resultados.heading(columna, text=texto)
            self.resultados.column(columna, width=ancho, anchor="center")
        self.resultados.pack(fill="x", padx=5, pady=5)

        self.resumen = ttk.Label(marco_resultados, text="")
        self.resumen.pack(anchor="w", padx=5, pady=5)

        ttk.Label(marco_resultados, text="Diagrama temporal de CPU").pack(anchor="w", padx=5)
        self.canvas = tk.Canvas(marco_resultados, height=90, bg="white")
        self.canvas.pack(fill="x", padx=5, pady=5)

        ttk.Label(marco_resultados, text="Registro de eventos").pack(anchor="w", padx=5)
        self.log = tk.Text(marco_resultados, height=8)
        self.log.pack(fill="both", expand=True, padx=5, pady=5)

    def agregar_proceso(self):
        try:
            pid = self.entradas["pid"].get().strip()
            usuario = self.entradas["usuario"].get().strip()
            llegada = int(self.entradas["llegada"].get())
            rafaga = int(self.entradas["rafaga"].get())
            memoria = int(self.entradas["memoria"].get())
            io_texto = self.entradas["io_inicio"].get().strip()
            duracion_texto = self.entradas["io_duracion"].get().strip()

            io_inicio = int(io_texto) if io_texto else None
            io_duracion = int(duracion_texto) if duracion_texto else 0

            if not pid or not usuario:
                raise ValueError("PID y usuario son obligatorios.")
            if any(proceso.pid == pid for proceso in self.procesos):
                raise ValueError("El PID ya existe.")
            if self.tipo_usuario.get() == "Monousuario":
                usuarios = {proceso.usuario for proceso in self.procesos}
                if usuarios and usuario not in usuarios:
                    raise ValueError("En monousuario todos deben ser del mismo usuario.")

            proceso = Proceso(pid, usuario, llegada, rafaga, memoria, io_inicio, io_duracion)
            self.procesos.append(proceso)
            self.refrescar_tabla()

            for entrada in self.entradas.values():
                entrada.delete(0, tk.END)
        except Exception as error:
            messagebox.showerror("Error", str(error))

    def eliminar_proceso(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            return

        pid = self.tabla.item(seleccion[0])["values"][0]
        self.procesos = [proceso for proceso in self.procesos if proceso.pid != pid]
        self.refrescar_tabla()

    def refrescar_tabla(self):
        for item in self.tabla.get_children():
            self.tabla.delete(item)

        for proceso in self.procesos:
            self.tabla.insert("", "end", values=(
                proceso.pid,
                proceso.usuario,
                proceso.llegada,
                proceso.rafaga,
                proceso.memoria,
                "" if proceso.io_inicio is None else proceso.io_inicio,
                "" if proceso.io_inicio is None else proceso.io_duracion,
            ))

    def cargar_ejemplo(self):
        # Dejamos unos procesos cargados para que la app se pueda probar de una vez.
        self.procesos = [
            Proceso("P1", "Ana", 0, 8, 120, 3, 2),
            Proceso("P2", "Luis", 1, 5, 80),
            Proceso("P3", "Marta", 2, 6, 150, 2, 3),
            Proceso("P4", "Carlos", 4, 4, 100, 1, 2),
        ]
        self.refrescar_tabla()

    def simular(self):
        try:
            if not self.procesos:
                raise ValueError("Debe agregar al menos un proceso.")

            if self.tipo_tarea.get() == "Monotarea":
                messagebox.showinfo("Aviso", "Para esta simulacion usa la opcion Multitarea.")
                return

            simulador = SimuladorRoundRobin(
                self.procesos,
                int(self.quantum.get()),
                int(self.memoria_total.get()),
            )
            filas, resumen = simulador.ejecutar()
            self.ultimos_resultados = (filas, resumen)

            for item in self.resultados.get_children():
                self.resultados.delete(item)

            for fila in filas:
                self.resultados.insert("", "end", values=(
                    fila["PID"],
                    fila["Usuario"],
                    fila["Espera_memoria"],
                    fila["Espera_CPU"],
                    fila["Respuesta"],
                    fila["Retorno"],
                    fila["Finalizacion"],
                ))

            self.resumen.config(
                text=f"Tiempo total: {resumen['Tiempo total']} | "
                f"Utilizacion CPU: {resumen['Utilizacion CPU']:.2f}% | "
                f"Memoria maxima: {resumen['Memoria maxima']} MB | "
                f"Espera CPU promedio: {resumen['Espera CPU promedio']:.2f} | "
                f"Respuesta promedio: {resumen['Respuesta promedio']:.2f} | "
                f"Retorno promedio: {resumen['Retorno promedio']:.2f}"
            )

            self.dibujar_gantt(simulador.linea_tiempo)
            self.log.delete("1.0", tk.END)
            self.log.insert(tk.END, "\n".join(simulador.eventos))
        except Exception as error:
            messagebox.showerror("Error de simulacion", str(error))

    def dibujar_gantt(self, timeline):
        self.canvas.delete("all")
        if not timeline:
            return

        margen = 20
        total = timeline[-1][1]
        ancho = max(self.canvas.winfo_width(), 1000)
        escala = max((ancho - 2 * margen) / max(total, 1), 18)
        y1, y2 = 25, 60

        for inicio, fin, pid in timeline:
            x1 = margen + inicio * escala
            x2 = margen + fin * escala
            self.canvas.create_rectangle(x1, y1, x2, y2, outline="black")
            self.canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=pid)
            self.canvas.create_text(x1, y2 + 12, text=str(inicio), anchor="n")

        self.canvas.create_text(margen + total * escala, y2 + 12, text=str(total), anchor="n")

    def exportar_csv(self):
        if not self.ultimos_resultados:
            messagebox.showwarning("Sin resultados", "Ejecute primero la simulacion.")
            return

        ruta = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("Archivo CSV", "*.csv")])
        if not ruta:
            return

        filas, resumen = self.ultimos_resultados
        with open(ruta, "w", newline="", encoding="utf-8-sig") as archivo:
            writer = csv.writer(archivo)
            writer.writerow(["RESUMEN"])
            for clave, valor in resumen.items():
                writer.writerow([clave, valor])
            writer.writerow([])
            writer.writerow(["RESULTADOS"])
            writer.writerow(list(filas[0].keys()))
            for fila in filas:
                writer.writerow(list(fila.values()))

        messagebox.showinfo("Listo", "CSV generado correctamente.")

    def limpiar(self):
        self.procesos = []
        self.refrescar_tabla()
        for item in self.resultados.get_children():
            self.resultados.delete(item)
        self.resumen.config(text="")
        self.canvas.delete("all")
        self.log.delete("1.0", tk.END)
        self.ultimos_resultados = None


def main():
    # Aqui empieza todo el programa.
    app = Aplicacion()
    app.mainloop()


if __name__ == "__main__":
    main()

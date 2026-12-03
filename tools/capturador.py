"""Reproductor de video con capturas de pantalla (manuales y automáticas)."""
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

try:
    import cv2
    from PIL import Image, ImageTk
except ImportError:
    raise SystemExit("Faltan librerías. Ejecutá: pip install opencv-python pillow")

DATASETS = Path(__file__).resolve().parent.parent / "datasets"
EXTENSIONES = {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".webm", ".m4v", ".flv", ".mpg", ".mpeg"}
VELOCIDADES = ["0.25", "0.5", "0.75", "1", "1.25", "1.5", "2", "3", "4", "8"]


def formato_tiempo(seg):
    ms = int(round(seg * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


class Capturador:
    def __init__(self, root):
        self.root = root
        root.title("Capturador de video")
        root.geometry("1100x720")
        root.minsize(900, 560)

        self.dir_videos = DATASETS / "videos"
        self.dir_capturas = DATASETS / "capturas"
        self.dir_videos.mkdir(parents=True, exist_ok=True)
        self.dir_capturas.mkdir(parents=True, exist_ok=True)

        self.cap = None
        self.ruta = None
        self.videos = []
        self.fps = 30.0
        self.total = 0
        self.indice = 0          # número del cuadro que se ve en pantalla
        self.cuadro = None
        self.reproduciendo = False
        self.reloj = 0.0         # momento real desde el que se mide el avance
        self.origen = 0          # cuadro que correspondía a ese momento
        self.proxima = 0.0       # segundo del video de la próxima captura automática
        self.guardadas = 0
        self.moviendo_barra = False

        self.velocidad = tk.StringVar(value="1")
        self.auto = tk.BooleanVar(value=False)
        self.intervalo = tk.StringVar(value="2")
        self.formato = tk.StringVar(value="jpg")

        self.armar_interfaz()
        self.atajos()
        self.listar_videos()
        root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.bucle()

    # ---------- interfaz ----------
    def armar_interfaz(self):
        carpetas = ttk.Frame(self.root, padding=6)
        carpetas.pack(fill="x")
        carpetas.columnconfigure(1, weight=1)
        self.lbl_videos = ttk.Label(carpetas)
        self.lbl_capturas = ttk.Label(carpetas)
        for fila, (texto, lbl, cmd) in enumerate((
                ("Carpeta de videos:", self.lbl_videos, self.elegir_videos),
                ("Carpeta de capturas:", self.lbl_capturas, self.elegir_capturas))):
            ttk.Label(carpetas, text=texto).grid(row=fila, column=0, sticky="w")
            lbl.grid(row=fila, column=1, sticky="w", padx=8)
            ttk.Button(carpetas, text="Cambiar...", command=cmd, takefocus=False).grid(row=fila, column=2, pady=1)
        self.lbl_videos.config(text=str(self.dir_videos))
        self.lbl_capturas.config(text=str(self.dir_capturas))

        self.estado = ttk.Label(self.root, text="Elegí un video de la lista (doble clic).", padding=6)
        self.estado.pack(side="bottom", fill="x")

        opciones = ttk.Frame(self.root, padding=6)
        opciones.pack(side="bottom", fill="x")
        ttk.Button(opciones, text="📷 Capturar (S)", command=self.capturar, takefocus=False).pack(side="left")
        ttk.Checkbutton(opciones, text="Captura automática (A) cada", variable=self.auto,
                        command=self.reiniciar_auto, takefocus=False).pack(side="left", padx=(20, 4))
        entrada = ttk.Spinbox(opciones, from_=0.1, to=3600, increment=0.5, width=7, textvariable=self.intervalo)
        entrada.pack(side="left")
        entrada.bind("<Return>", lambda e: (self.reiniciar_auto(), self.root.focus_set()))
        ttk.Label(opciones, text="segundos de video").pack(side="left", padx=4)
        ttk.Label(opciones, text="Formato:").pack(side="left", padx=(20, 4))
        ttk.Combobox(opciones, values=["jpg", "png"], textvariable=self.formato, width=5,
                     state="readonly", takefocus=False).pack(side="left")

        controles = ttk.Frame(self.root, padding=6)
        controles.pack(side="bottom", fill="x")
        for texto, cmd in (("⏪ 10 s", lambda: self.saltar(-10)), ("◀ 5 s", lambda: self.saltar(-5)),
                           ("Cuadro -1", lambda: self.paso(-1))):
            ttk.Button(controles, text=texto, command=cmd, takefocus=False).pack(side="left", padx=2)
        self.btn_play = ttk.Button(controles, text="▶ Reproducir", command=self.alternar, takefocus=False)
        self.btn_play.pack(side="left", padx=8)
        for texto, cmd in (("Cuadro +1", lambda: self.paso(1)), ("5 s ▶", lambda: self.saltar(5)),
                           ("10 s ⏩", lambda: self.saltar(10))):
            ttk.Button(controles, text=texto, command=cmd, takefocus=False).pack(side="left", padx=2)
        combo = ttk.Combobox(controles, values=VELOCIDADES, textvariable=self.velocidad, width=6,
                             state="readonly", takefocus=False)
        combo.pack(side="right")
        combo.bind("<<ComboboxSelected>>", lambda e: (self.sincronizar(), self.root.focus_set()))
        ttk.Label(controles, text="Velocidad (x):").pack(side="right", padx=4)

        linea = ttk.Frame(self.root, padding=(6, 0))
        linea.pack(side="bottom", fill="x")
        self.lbl_tiempo = ttk.Label(linea, text="00:00:00.000 / 00:00:00.000")
        self.lbl_tiempo.pack(side="right", padx=6)
        self.barra = ttk.Scale(linea, from_=0, to=1, takefocus=False)
        self.barra.pack(side="left", fill="x", expand=True)
        self.barra.bind("<Button-1>", self.barra_presionada)
        self.barra.bind("<B1-Motion>", self.barra_arrastrada)
        self.barra.bind("<ButtonRelease-1>", self.barra_soltada)

        centro = ttk.Frame(self.root, padding=6)
        centro.pack(fill="both", expand=True)
        lateral = ttk.Frame(centro)
        lateral.pack(side="left", fill="y", padx=(0, 6))
        ttk.Button(lateral, text="Actualizar lista", command=self.listar_videos, takefocus=False).pack(fill="x")
        self.lista = tk.Listbox(lateral, width=30, exportselection=False, takefocus=False)
        self.lista.pack(fill="y", expand=True, pady=(4, 0))
        self.lista.bind("<Double-Button-1>", self.abrir_seleccion)
        self.pantalla = tk.Canvas(centro, bg="black", highlightthickness=0)
        self.pantalla.pack(side="left", fill="both", expand=True)
        self.pantalla.bind("<Configure>", lambda e: self.mostrar())
        self.pantalla.bind("<Button-1>", lambda e: (self.root.focus_set(), self.alternar()))

    def atajos(self):
        teclas = {
            "<space>": self.alternar,
            "<Left>": lambda: self.saltar(-5), "<Right>": lambda: self.saltar(5),
            "<Shift-Left>": lambda: self.saltar(-30), "<Shift-Right>": lambda: self.saltar(30),
            "<Up>": lambda: self.cambiar_velocidad(1), "<Down>": lambda: self.cambiar_velocidad(-1),
            "<comma>": lambda: self.paso(-1), "<period>": lambda: self.paso(1),
            "s": self.capturar, "S": self.capturar,
            "a": self.alternar_auto, "A": self.alternar_auto,
        }
        for tecla, accion in teclas.items():
            self.root.bind(tecla, lambda e, f=accion: self.tecla(e, f))

    def tecla(self, evento, accion):
        # No disparar atajos mientras se escribe en el campo del intervalo
        if not isinstance(evento.widget, ttk.Spinbox):
            accion()

    # ---------- carpetas y archivos ----------
    def elegir_videos(self):
        d = filedialog.askdirectory(initialdir=self.dir_videos)
        if d:
            self.dir_videos = Path(d)
            self.lbl_videos.config(text=d)
            self.listar_videos()

    def elegir_capturas(self):
        d = filedialog.askdirectory(initialdir=self.dir_capturas)
        if d:
            self.dir_capturas = Path(d)
            self.lbl_capturas.config(text=d)

    def listar_videos(self):
        self.videos = sorted((p for p in self.dir_videos.glob("*")
                              if p.is_file() and p.suffix.lower() in EXTENSIONES),
                             key=lambda p: p.name.lower())
        self.lista.delete(0, "end")
        for p in self.videos:
            self.lista.insert("end", p.name)
        if not self.videos:
            self.estado.config(text="No hay videos. Copialos en la carpeta de videos y tocá 'Actualizar lista'.")

    def abrir_seleccion(self, _evento=None):
        sel = self.lista.curselection()
        if sel:
            self.abrir(self.videos[sel[0]])

    def abrir(self, ruta):
        cap = cv2.VideoCapture(str(ruta))
        ok, cuadro = cap.read()
        if not ok:
            cap.release()
            messagebox.showerror("Error", f"No se pudo abrir el video:\n{ruta.name}")
            return
        if self.cap:
            self.cap.release()
        self.cap, self.ruta, self.cuadro, self.indice = cap, ruta, cuadro, 0
        fps = cap.get(cv2.CAP_PROP_FPS)
        self.fps = fps if 0 < fps < 1000 else 30.0
        self.total = max(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), 1)
        self.barra.config(to=max(self.total - 1, 1))
        self.guardadas = 0
        self.proxima = 0.0
        self.reproducir(True)
        self.revisar_auto()
        self.mostrar()
        self.estado.config(text=f"Reproduciendo: {ruta.name}")

    # ---------- reproducción ----------
    def sincronizar(self):
        self.reloj, self.origen = time.perf_counter(), self.indice

    def reproducir(self, si):
        self.reproduciendo = si
        self.btn_play.config(text="⏸ Pausa" if si else "▶ Reproducir")
        self.sincronizar()

    def alternar(self):
        if not self.cap:
            self.abrir_seleccion()
            return
        if not self.reproduciendo and self.indice >= self.total - 1:
            self.ir_a(0)
        self.reproducir(not self.reproduciendo)

    def cambiar_velocidad(self, sentido):
        i = VELOCIDADES.index(self.velocidad.get()) + sentido
        self.velocidad.set(VELOCIDADES[min(max(i, 0), len(VELOCIDADES) - 1)])
        self.sincronizar()

    def avanzar_uno(self):
        """Lee el cuadro siguiente sin decodificar la imagen. False si terminó."""
        if not self.cap.grab():
            return False
        self.indice += 1
        return True

    def decodificar(self):
        ok, cuadro = self.cap.retrieve()
        if ok:
            self.cuadro = cuadro

    def ir_a(self, destino):
        if not self.cap:
            return
        destino = int(min(max(destino, 0), self.total - 1))
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, destino)
        ok, cuadro = self.cap.read()
        if not ok:
            # Algunos videos informan más cuadros de los que tienen
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, self.indice + 1)
            return
        self.indice, self.cuadro = destino, cuadro
        self.proxima = destino / self.fps
        self.sincronizar()
        self.mostrar()

    def saltar(self, segundos):
        if self.cap:
            self.ir_a(self.indice + round(segundos * self.fps))

    def paso(self, n):
        if self.cap:
            self.reproducir(False)
            self.ir_a(self.indice + n)

    def bucle(self):
        inicio = time.perf_counter()
        if self.cap and self.reproduciendo and not self.moviendo_barra:
            objetivo = self.origen + int((inicio - self.reloj) * float(self.velocidad.get()) * self.fps)
            avanzo = False
            while self.indice < objetivo:
                if not self.avanzar_uno():
                    self.total = self.indice + 1
                    self.reproducir(False)
                    # tras fallar grab() no se puede decodificar: releer el último cuadro
                    avanzo = False
                    self.ir_a(self.indice)
                    self.estado.config(text=f"Fin del video. Capturas guardadas: {self.guardadas}")
                    break
                avanzo = True
                self.total = max(self.total, self.indice + 1)
                self.revisar_auto()
                # Si la PC no llega a esa velocidad, refrescar la pantalla igual
                if time.perf_counter() - inicio > 0.05:
                    self.sincronizar()
                    break
            if avanzo:
                self.decodificar()
                self.mostrar()
        self.root.after(10, self.bucle)

    def mostrar(self):
        if self.cuadro is None:
            return
        ancho, alto = self.pantalla.winfo_width(), self.pantalla.winfo_height()
        h, w = self.cuadro.shape[:2]
        escala = min(ancho / w, alto / h)
        if escala <= 0:
            return
        chico = cv2.resize(self.cuadro, (max(int(w * escala), 1), max(int(h * escala), 1)))
        self.foto = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(chico, cv2.COLOR_BGR2RGB)))
        self.pantalla.delete("all")
        self.pantalla.create_image(ancho // 2, alto // 2, image=self.foto)
        self.lbl_tiempo.config(text=f"{formato_tiempo(self.indice / self.fps)} / {formato_tiempo(self.total / self.fps)}")
        if not self.moviendo_barra:
            self.barra.set(self.indice)

    # ---------- barra de tiempo ----------
    def posicion_barra(self, evento):
        fraccion = min(max(evento.x / max(self.barra.winfo_width(), 1), 0), 1)
        return fraccion * max(self.total - 1, 0)

    def barra_presionada(self, evento):
        self.moviendo_barra = True
        return self.barra_arrastrada(evento)

    def barra_arrastrada(self, evento):
        self.barra.set(self.posicion_barra(evento))
        self.ir_a(self.posicion_barra(evento))
        return "break"

    def barra_soltada(self, _evento):
        self.moviendo_barra = False
        self.sincronizar()
        return "break"

    # ---------- capturas ----------
    def leer_intervalo(self):
        try:
            valor = float(self.intervalo.get().replace(",", "."))
        except ValueError:
            return None
        return valor if valor > 0 else None

    def reiniciar_auto(self):
        if self.auto.get() and self.leer_intervalo() is None:
            self.auto.set(False)
            messagebox.showwarning("Intervalo", "Ingresá un número de segundos mayor que 0.")
            return
        self.proxima = self.indice / self.fps

    def alternar_auto(self):
        self.auto.set(not self.auto.get())
        self.reiniciar_auto()

    def revisar_auto(self):
        """Mientras se reproduce, captura al cruzar cada marca de tiempo."""
        intervalo = self.leer_intervalo()
        if not (self.auto.get() and self.reproduciendo and intervalo):
            return
        actual = self.indice / self.fps
        if actual + 1e-6 >= self.proxima:
            self.decodificar()
            self.capturar()
            while self.proxima <= actual + 1e-6:
                self.proxima += intervalo

    def capturar(self):
        if self.cuadro is None:
            return
        carpeta = self.dir_capturas / self.ruta.stem
        marca = formato_tiempo(self.indice / self.fps).replace(":", "-")
        destino = carpeta / f"{self.ruta.stem}_{marca}.{self.formato.get()}"
        try:
            carpeta.mkdir(parents=True, exist_ok=True)
            ok, datos = cv2.imencode(destino.suffix, self.cuadro)
            if not ok:
                raise OSError("no se pudo codificar la imagen")
            # write_bytes admite tildes y ñ en la ruta (cv2.imwrite falla en Windows)
            destino.write_bytes(datos.tobytes())
        except (OSError, cv2.error) as error:
            self.auto.set(False)
            self.reproducir(False)
            messagebox.showerror("Error al guardar", str(error))
            return
        self.guardadas += 1
        self.estado.config(text=f"Guardada ({self.guardadas}): {destino}")

    def cerrar(self):
        if self.cap:
            self.cap.release()
        self.root.destroy()


if __name__ == "__main__":
    ventana = tk.Tk()
    Capturador(ventana)
    ventana.mainloop()

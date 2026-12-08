import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
import os
import subprocess
import platform
import sys

from modules import config as cfg
from modules import backup as bk
from modules.estilos import (AZUL, AZUL_OSC, VERDE, VERDE_OSC, ROJO, ROJO_OSC,
                              AMARILLO, AMARILLO_OSC, FONDO, PANEL, PANEL_2,
                              CAMPO, SECUNDARIO, SECUNDARIO_HOVER, BORDE, SELECCION,
                              TEXTO, TEXTO2, GRIS, RADIO_CHICO)


def _abrir_carpeta(ruta):
    try:
        if platform.system() == "Windows":
            os.startfile(ruta)
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", ruta])
        else:
            subprocess.Popen(["xdg-open", ruta])
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo abrir la carpeta:\n{e}")


class Seccion(ctk.CTkFrame):
    """Tarjeta con título usada para agrupar cada bloque de configuración."""
    def __init__(self, master, titulo, **kwargs):
        super().__init__(master, fg_color=PANEL, corner_radius=10,
                          border_width=1, border_color=BORDE, **kwargs)
        ctk.CTkLabel(self, text=titulo, font=("Segoe UI", 13, "bold"),
                     text_color=TEXTO).pack(anchor="w", padx=16, pady=(12, 6))
        self.cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        self.cuerpo.pack(fill="x", padx=16, pady=(0, 14))


class ModuloConfiguracion(ctk.CTkScrollableFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._build()

    # ── Construcción de la pantalla ───────────────────────────────────────────

    def _build(self):
        ctk.CTkLabel(self, text="⚙  Configuración",
                     font=("Segoe UI", 15, "bold"), text_color=TEXTO
                     ).pack(anchor="w", pady=(0, 10))

        self._build_negocio()
        self._build_cajon()
        self._build_atajos()
        self._build_respaldos()
        self._build_datos()

    def _entry(self, parent, texto_inicial="", ancho=320, **kwargs):
        e = ctk.CTkEntry(parent, width=ancho, height=32,
                          fg_color=CAMPO, border_color=AZUL,
                          text_color=TEXTO, font=("Segoe UI", 12), **kwargs)
        e.insert(0, texto_inicial)
        return e

    # ── Datos del negocio (van impresos en la boleta) ────────────────────────

    def _build_negocio(self):
        datos = cfg.cargar_config()
        s = Seccion(self, "🧾  Datos del negocio (aparecen en la boleta impresa)")
        s.pack(fill="x", pady=(0, 12))
        f = s.cuerpo

        filas = [
            ("Nombre del negocio", "nombre_negocio"),
            ("Dirección",          "direccion"),
            ("Teléfono",           "telefono"),
            ("RUT",                "rut"),
        ]
        self._entradas_negocio = {}
        for i, (etiqueta, clave) in enumerate(filas):
            ctk.CTkLabel(f, text=etiqueta, text_color=GRIS,
                         font=("Segoe UI", 11)).grid(row=i, column=0, sticky="w", pady=4)
            entry = self._entry(f, datos.get(clave, ""))
            entry.grid(row=i, column=1, sticky="w", padx=(10, 0), pady=4)
            self._entradas_negocio[clave] = entry

        ctk.CTkLabel(f, text="Mensaje al pie de la boleta", text_color=GRIS,
                     font=("Segoe UI", 11)).grid(row=len(filas), column=0, sticky="nw", pady=4)
        self.txt_pie = ctk.CTkTextbox(f, width=320, height=60,
                                       fg_color=CAMPO, text_color=TEXTO,
                                       font=("Segoe UI", 12))
        self.txt_pie.insert("1.0", datos.get("mensaje_pie", ""))
        self.txt_pie.grid(row=len(filas), column=1, sticky="w", padx=(10, 0), pady=4)

        ctk.CTkButton(f, text="Guardar datos del negocio",
                      command=self._guardar_negocio,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=("Segoe UI", 11, "bold"), height=34
                      ).grid(row=len(filas) + 1, column=1, sticky="w", padx=(10, 0), pady=(10, 0))

    def _guardar_negocio(self):
        nuevos = {clave: entry.get().strip() for clave, entry in self._entradas_negocio.items()}
        nuevos["mensaje_pie"] = self.txt_pie.get("1.0", "end").strip()
        cfg.guardar_config(nuevos)
        messagebox.showinfo("Guardado", "Los datos del negocio se actualizaron.\n"
                             "Se usarán desde la próxima boleta que se imprima.")

    # ── Cajón de dinero ───────────────────────────────────────────────────────

    def _build_cajon(self):
        datos = cfg.cargar_config()
        s = Seccion(self, "💰  Cajón de dinero")
        s.pack(fill="x", pady=(0, 12))
        f = s.cuerpo

        ctk.CTkLabel(f, text="Cómo está conectado el cajón:", text_color=GRIS,
                     font=("Segoe UI", 11)).grid(row=0, column=0, sticky="w", pady=4)

        self.metodo_cajon_var = ctk.StringVar(value=datos.get("metodo_cajon", "impresora"))
        opciones = [
            ("impresora", "A la impresora (RJ11), se abre al imprimir la boleta"),
            ("serial",    "Por puerto serial (COM1, COM2, etc.)"),
            ("ninguno",   "No hay cajón conectado"),
        ]
        fila_opts = ctk.CTkFrame(f, fg_color="transparent")
        fila_opts.grid(row=1, column=0, columnspan=2, sticky="w")
        for val, txt in opciones:
            ctk.CTkRadioButton(fila_opts, text=txt, value=val,
                                variable=self.metodo_cajon_var,
                                text_color=TEXTO, fg_color=AZUL,
                                font=("Segoe UI", 11)
                                ).pack(anchor="w", pady=2)

        ctk.CTkLabel(f, text="Puerto serial (si aplica)", text_color=GRIS,
                     font=("Segoe UI", 11)).grid(row=2, column=0, sticky="w", pady=(10, 4))
        self.entry_puerto = self._entry(f, datos.get("puerto_serial", "COM1"), ancho=120)
        self.entry_puerto.grid(row=2, column=1, sticky="w", padx=(10, 0), pady=(10, 4))

        ctk.CTkButton(f, text="Guardar", command=self._guardar_cajon,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=("Segoe UI", 11, "bold"), height=34
                      ).grid(row=3, column=0, sticky="w", pady=(10, 0))

    def _guardar_cajon(self):
        cfg.guardar_config({
            "metodo_cajon": self.metodo_cajon_var.get(),
            "puerto_serial": self.entry_puerto.get().strip() or "COM1",
        })
        messagebox.showinfo("Guardado", "Configuración del cajón actualizada.")

    # ── Atajos de teclado rápido en Ventas ───────────────────────────────────

    def _build_atajos(self):
        datos = cfg.cargar_config()
        atajos_guardados = datos.get("atajos", {}) or {}
        s = Seccion(self, "⌨  Atajos de teclado rápido (pantalla de Ventas)")
        s.pack(fill="x", pady=(0, 12))
        f = s.cuerpo

        ctk.CTkLabel(f,
            text="Asigna una acción a cada tecla símbolo. En Ventas: se presiona "
                 "la tecla (se resalta el botón correspondiente) y luego Enter "
                 "para confirmar — así nunca se dispara una acción por accidente.",
            text_color=GRIS, font=("Segoe UI", 11), wraplength=620, justify="left"
            ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))

        teclas = ["+", "'", "{", "}", "¿"]
        self._combos_atajos = {}
        acciones_valores = list(cfg.ACCIONES_ATAJO.values())
        acciones_claves  = list(cfg.ACCIONES_ATAJO.keys())

        for i, tecla in enumerate(teclas, start=1):
            chip = ctk.CTkLabel(f, text=tecla, width=34, height=30,
                                 fg_color=PANEL_2, corner_radius=RADIO_CHICO,
                                 text_color=TEXTO, font=("Consolas", 14, "bold"))
            chip.grid(row=i, column=0, sticky="w", pady=4)

            valor_actual = atajos_guardados.get(tecla, "ninguno")
            texto_actual = cfg.ACCIONES_ATAJO.get(valor_actual, cfg.ACCIONES_ATAJO["ninguno"])
            combo = ctk.CTkComboBox(f, values=acciones_valores, width=340,
                                     fg_color=CAMPO, button_color=AZUL,
                                     button_hover_color=AZUL_OSC,
                                     dropdown_fg_color=CAMPO, text_color=TEXTO,
                                     font=("Segoe UI", 11))
            combo.set(texto_actual)
            combo.grid(row=i, column=1, sticky="w", padx=(10, 0), pady=4)
            self._combos_atajos[tecla] = combo

        ctk.CTkButton(f, text="Guardar atajos", command=self._guardar_atajos,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=("Segoe UI", 11, "bold"), height=34
                      ).grid(row=len(teclas) + 1, column=0, sticky="w", pady=(10, 0))

    def _guardar_atajos(self):
        # El combo muestra el texto humano; lo convertimos de vuelta a la
        # clave interna (ej. "cobrar_efectivo") para guardarlo.
        texto_a_clave = {v: k for k, v in cfg.ACCIONES_ATAJO.items()}
        nuevos = {}
        for tecla, combo in self._combos_atajos.items():
            nuevos[tecla] = texto_a_clave.get(combo.get(), "ninguno")
        cfg.guardar_config({"atajos": nuevos})
        messagebox.showinfo("Guardado",
            "Atajos actualizados. Se aplican de inmediato en Ventas.")

    # ── Respaldos ─────────────────────────────────────────────────────────────

    def _build_respaldos(self):
        s = Seccion(self, "🛟  Respaldos de la base de datos")
        s.pack(fill="x", pady=(0, 12))
        f = s.cuerpo

        ctk.CTkLabel(f,
            text="La app respalda tu inventario y ventas automáticamente al "
                 "abrir, cada rato mientras la usas, y al cerrar. Aquí puedes "
                 "respaldar de inmediato o volver a un respaldo anterior.",
            text_color=GRIS, font=("Segoe UI", 11), wraplength=560, justify="left"
            ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))

        botones = ctk.CTkFrame(f, fg_color="transparent")
        botones.grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 10))
        ctk.CTkButton(botones, text="Respaldar ahora", command=self._respaldar_ahora,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=("Segoe UI", 11, "bold"), height=34
                      ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(botones, text="Abrir carpeta de respaldos",
                      command=lambda: _abrir_carpeta(cfg.ruta_backups()),
                      fg_color=SECUNDARIO, hover_color=SECUNDARIO_HOVER,
                      font=("Segoe UI", 11), height=34, text_color=TEXTO
                      ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(botones, text="Actualizar lista", command=self._cargar_respaldos,
                      fg_color=SECUNDARIO, hover_color=SECUNDARIO_HOVER,
                      font=("Segoe UI", 11), height=34, text_color=TEXTO
                      ).pack(side="left")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Cfg.Treeview",
            background=CAMPO, foreground=TEXTO,
            rowheight=26, fieldbackground=CAMPO,
            borderwidth=0, font=("Consolas", 10))
        style.configure("Cfg.Treeview.Heading",
            background=PANEL, foreground=AZUL,
            font=("Segoe UI", 10, "bold"), relief="flat")
        style.map("Cfg.Treeview", background=[("selected", SELECCION)])

        cols = ("Fecha", "Archivo", "Tamaño")
        self.tree_backups = ttk.Treeview(f, columns=cols, show="headings",
                                          style="Cfg.Treeview", height=6)
        for col, w in zip(cols, [140, 320, 90]):
            self.tree_backups.heading(col, text=col)
            self.tree_backups.column(col, width=w,
                                      anchor="w" if col == "Archivo" else "center")
        self.tree_backups.grid(row=2, column=0, columnspan=3, sticky="ew")

        ctk.CTkButton(f, text="Restaurar respaldo seleccionado",
                      command=self._restaurar_seleccionado,
                      fg_color=ROJO, hover_color=ROJO_OSC,
                      font=("Segoe UI", 11, "bold"), height=34
                      ).grid(row=3, column=0, sticky="w", pady=(10, 0))

        self._cargar_respaldos()

    def _cargar_respaldos(self):
        for item in self.tree_backups.get_children():
            self.tree_backups.delete(item)
        for b in bk.listar_backups():
            self.tree_backups.insert("", "end",
                values=(b["fecha"].strftime("%d/%m/%Y %H:%M:%S"), b["nombre"], f"{b['tamano_kb']:.0f} KB"),
                iid=b["ruta"])

    def _respaldar_ahora(self):
        ruta, error = bk.crear_backup(motivo="manual")
        if error:
            messagebox.showerror("Error al respaldar", error)
        else:
            messagebox.showinfo("Respaldo creado", f"Se guardó un respaldo en:\n{ruta}")
            self._cargar_respaldos()

    def _restaurar_seleccionado(self):
        sel = self.tree_backups.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecciona un respaldo de la lista.")
            return
        ruta_backup = sel[0]
        if not messagebox.askyesno(
                "Confirmar restauración",
                "Esto reemplazará el inventario y las ventas actuales por los "
                "del respaldo seleccionado.\n\n"
                "Se guardará un respaldo de seguridad de lo que hay ahora antes "
                "de restaurar, por si es necesario deshacerlo.\n\n"
                "¿Continuar?"):
            return
        try:
            bk.restaurar_backup(ruta_backup)
            messagebox.showinfo("Restaurado",
                "Se restauró el respaldo seleccionado.\n"
                "Cierra y vuelve a abrir la app para ver los datos restaurados.")
            self._cargar_respaldos()
        except Exception as e:
            messagebox.showerror("Error al restaurar", str(e))

    # ── Ubicación e importar/exportar base de datos ──────────────────────────

    def _build_datos(self):
        s = Seccion(self, "📁  Base de datos")
        s.pack(fill="x", pady=(0, 12))
        f = s.cuerpo

        ctk.CTkLabel(f, text=f"Ubicación actual: {cfg.ruta_db()}",
                     text_color=GRIS, font=("Consolas", 10), wraplength=560, justify="left"
                     ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        botones = ctk.CTkFrame(f, fg_color="transparent")
        botones.grid(row=1, column=0, columnspan=2, sticky="w")
        ctk.CTkButton(botones, text="Abrir carpeta de datos",
                      command=lambda: _abrir_carpeta(cfg.ruta_datos()),
                      fg_color=SECUNDARIO, hover_color=SECUNDARIO_HOVER,
                      font=("Segoe UI", 11), height=34, text_color=TEXTO
                      ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(botones, text="Exportar copia de la base de datos...",
                      command=self._exportar_db,
                      fg_color=SECUNDARIO, hover_color=SECUNDARIO_HOVER,
                      font=("Segoe UI", 11), height=34, text_color=TEXTO
                      ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(botones, text="Importar base de datos...",
                      command=self._importar_db,
                      fg_color=AMARILLO, hover_color=AMARILLO_OSC,
                      font=("Segoe UI", 11, "bold"), height=34
                      ).pack(side="left")

    def _exportar_db(self):
        destino = filedialog.asksaveasfilename(
            title="Guardar copia de la base de datos",
            defaultextension=".db",
            initialfile="minimarket_copia.db",
            filetypes=[("Base de datos SQLite", "*.db")])
        if not destino:
            return
        ruta, error = bk.crear_backup(motivo="exportado_manual")
        if error:
            messagebox.showerror("Error", error)
            return
        import shutil
        shutil.copy2(ruta, destino)
        messagebox.showinfo("Exportado", f"Copia guardada en:\n{destino}")

    def _importar_db(self):
        origen = filedialog.askopenfilename(
            title="Selecciona el archivo minimarket.db a importar",
            filetypes=[("Base de datos SQLite", "*.db"), ("Todos los archivos", "*.*")])
        if not origen:
            return
        if not messagebox.askyesno(
                "Confirmar importación",
                "Esto reemplazará el inventario y las ventas actuales por los "
                "del archivo seleccionado.\n\n"
                "Se guardará un respaldo de seguridad de lo que hay ahora antes "
                "de importar.\n\n¿Continuar?"):
            return
        try:
            cfg.importar_base_datos(origen)
            messagebox.showinfo("Importado",
                "Base de datos importada correctamente.\n"
                "Cierra y vuelve a abrir la app para ver los datos importados.")
        except Exception as e:
            messagebox.showerror("Error al importar", str(e))

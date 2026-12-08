"""
╔══════════════════════════════════════════════════════════╗
║          MINIMARKET V&T  —  Sistema de Gestión          ║
║          Versión 1.3.0  |  Python 3.10+                 ║
╚══════════════════════════════════════════════════════════╝

Dependencias:
    ver requirements.txt (pip install -r requirements.txt)

Para correr:
    python main.py
"""

import customtkinter as ctk
from tkinter import messagebox
import sys, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from modules.database import inicializar_db
from modules.inventario import ModuloInventario
from modules.ventas import ModuloVentas
from modules.analisis import ModuloAnalisis
from modules.alertas import ModuloAlertas
from modules.historial import ModuloHistorial
from modules.configuracion import ModuloConfiguracion
from modules import config as cfg
from modules import backup as bk
from modules.estilos import (AZUL, AZUL_OSC, VERDE, VERDE_OSC, ROJO, AMARILLO,
                              AMARILLO_OSC, ADVERTENCIA_BG,
                              FONDO, PANEL, BUENO_BG, TEXTO, GRIS, BORDE)

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")


NAV_ITEMS = [
    ("🛒", "Ventas",       "ventas"),
    ("📦", "Inventario",   "inventario"),
    ("⚠",  "Alertas",     "alertas"),
    ("📊", "Análisis",    "analisis"),
    ("🧾", "Historial",   "historial"),
    ("⚙",  "Config.",     "configuracion"),
]


class NavButton(ctk.CTkFrame):
    def __init__(self, master, icono, texto, seccion, callback, **kwargs):
        # OJO: sin height explicito, CTkFrame usa 200px de alto por defecto.
        # Con varios botones eso hace que los ultimos queden sin espacio y
        # no se vean (era un bug ya presente antes de agregar "Config.").
        super().__init__(master, fg_color="transparent", cursor="hand2",
                          height=64, **kwargs)
        self.pack_propagate(False)
        self.seccion  = seccion
        self.callback = callback
        self.activo   = False

        self.indicator = ctk.CTkFrame(self, width=4, fg_color="transparent",
                                       corner_radius=2)
        self.indicator.pack(side="left", fill="y", padx=(6, 0))

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(side="left", fill="both", expand=True)

        self.lbl_icono = ctk.CTkLabel(inner, text=icono,
                                       font=("Segoe UI Emoji", 18),
                                       text_color=GRIS)
        self.lbl_icono.pack(pady=(14, 0))

        self.lbl_txt = ctk.CTkLabel(inner, text=texto,
                                     font=("Segoe UI", 9),
                                     text_color=GRIS)
        self.lbl_txt.pack(pady=(0, 14))

        self.bind("<Button-1>", self._click)
        for child in self.winfo_children():
            child.bind("<Button-1>", self._click)
            for grandchild in child.winfo_children():
                grandchild.bind("<Button-1>", self._click)

    def _click(self, event=None):
        self.callback(self.seccion)

    def set_activo(self, activo):
        self.activo = activo
        color_ind  = VERDE   if activo else "transparent"
        color_bg   = BUENO_BG if activo else "transparent"
        color_icon = VERDE  if activo else GRIS
        color_txt  = VERDE   if activo else GRIS

        self.configure(fg_color=color_bg)
        self.indicator.configure(fg_color=color_ind)
        self.lbl_icono.configure(text_color=color_icon)
        self.lbl_txt.configure(text_color=color_txt)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MiniMarket V&T")
        self.geometry("1200x720")
        self.minsize(900, 600)
        self.configure(fg_color=FONDO)

        self._preparar_datos()
        inicializar_db()

        self.nav_buttons = {}
        self.modulos     = {}
        self.seccion_actual = None

        try:
            self.iconbitmap(cfg.ruta_recurso("minimarket.ico"))
        except Exception:
            pass

        self._build_ui()
        self.mostrar("ventas")

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._respaldo_periodico()

    def _preparar_datos(self):
        """
        Se corre antes de tocar la base de datos: trae datos antiguos si
        corresponde (solo aplica a la app empaquetada), revisa que la base
        de datos no esté dañada y, si lo está, intenta restaurarla sola
        desde el último respaldo sano. Cualquier problema se avisa, pero
        nunca debe impedir que la app abra.
        """
        try:
            cfg.migrar_datos_legados()
        except Exception as e:
            print(f"[Datos] No se pudo migrar datos antiguos: {e}")

        try:
            mensaje = bk.recuperacion_automatica()
            if mensaje:
                messagebox.showwarning("Base de datos", mensaje)
        except Exception as e:
            print(f"[Datos] No se pudo verificar la integridad de la base de datos: {e}")

        try:
            bk.crear_backup(motivo="inicio")
        except Exception as e:
            print(f"[Datos] No se pudo crear el respaldo de inicio: {e}")

    def _respaldo_periodico(self):
        try:
            bk.crear_backup(motivo="auto")
        except Exception as e:
            print(f"[Datos] Respaldo automatico fallo: {e}")
        minutos = cfg.cargar_config().get("respaldo_auto_minutos", 20)
        self.after(max(1, int(minutos)) * 60 * 1000, self._respaldo_periodico)

    def _on_close(self):
        try:
            bk.crear_backup(motivo="cierre")
        except Exception as e:
            print(f"[Datos] Respaldo de cierre fallo: {e}")
        self.destroy()

    def _build_ui(self):
        # ── Sidebar de navegación ────────────────────────────────────────────
        self.sidebar = ctk.CTkFrame(self, width=88, fg_color=PANEL,
                                     corner_radius=0,
                                     border_width=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        # línea divisoria sutil entre el menú y el contenido
        ctk.CTkFrame(self, width=1, fg_color=BORDE).pack(side="left", fill="y")

        # Logo: insignia verde redondeada, como en el resto de la marca
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent",
                                    height=86, corner_radius=0)
        logo_frame.pack(fill="x")
        logo_frame.pack_propagate(False)

        insignia = ctk.CTkFrame(logo_frame, fg_color=VERDE, width=44, height=44,
                                 corner_radius=13)
        insignia.pack(expand=True)
        insignia.pack_propagate(False)
        ctk.CTkLabel(insignia, text="V&T",
                     font=("Segoe UI", 13, "bold"),
                     text_color="#ffffff").pack(expand=True)

        # Botones nav
        for icono, texto, seccion in NAV_ITEMS:
            btn = NavButton(self.sidebar, icono, texto, seccion,
                            callback=self.mostrar)
            btn.pack(fill="x")
            self.nav_buttons[seccion] = btn

        # Versión al fondo
        ctk.CTkLabel(self.sidebar, text="v1.3", text_color=GRIS,
                     font=("Segoe UI", 9)).pack(side="bottom", pady=12)

        # ── Área de contenido ────────────────────────────────────────────────
        self.content_area = ctk.CTkFrame(self, fg_color=FONDO, corner_radius=0)
        self.content_area.pack(side="right", fill="both", expand=True)

        # Header
        self.header = ctk.CTkFrame(self.content_area, fg_color=PANEL,
                                    height=64, corner_radius=0,
                                    border_width=0)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)
        ctk.CTkFrame(self.content_area, height=1, fg_color=BORDE).pack(fill="x")

        self.lbl_header = ctk.CTkLabel(self.header, text="",
                                        font=("Segoe UI", 17, "bold"),
                                        text_color=TEXTO)
        self.lbl_header.pack(side="left", padx=24)

        # Fecha/hora
        self.lbl_clock = ctk.CTkLabel(self.header, text="",
                                       font=("Consolas", 12),
                                       text_color=GRIS)
        self.lbl_clock.pack(side="right", padx=20)
        self._tick()

        # Alerta de stock en header, como una píldora de aviso
        self.lbl_stock_badge = ctk.CTkLabel(self.header, text="",
                                             font=("Segoe UI", 12, "bold"),
                                             text_color=AMARILLO_OSC,
                                             fg_color=ADVERTENCIA_BG,
                                             corner_radius=20,
                                             padx=14, pady=5)
        self.lbl_stock_badge.pack(side="right", padx=8)
        self._check_stock_badge()

        # Contenedor de módulos
        self.frame_modulos = ctk.CTkFrame(self.content_area,
                                           fg_color=FONDO, corner_radius=0)
        self.frame_modulos.pack(fill="both", expand=True, padx=16, pady=12)

    def mostrar(self, seccion):
        if self.seccion_actual == seccion:
            return

        # Ocultar actual
        if self.seccion_actual and self.seccion_actual in self.modulos:
            self.modulos[self.seccion_actual].pack_forget()

        # Actualizar nav
        for s, btn in self.nav_buttons.items():
            btn.set_activo(s == seccion)

        # Crear módulo si no existe
        if seccion not in self.modulos:
            if seccion == "ventas":
                modulo = ModuloVentas(self.frame_modulos)
            elif seccion == "inventario":
                modulo = ModuloInventario(self.frame_modulos)
            elif seccion == "alertas":
                modulo = ModuloAlertas(self.frame_modulos)
            elif seccion == "analisis":
                modulo = ModuloAnalisis(self.frame_modulos)
            elif seccion == "historial":
                modulo = ModuloHistorial(self.frame_modulos)
            elif seccion == "configuracion":
                modulo = ModuloConfiguracion(self.frame_modulos)
            else:
                return
            self.modulos[seccion] = modulo

        self.modulos[seccion].pack(fill="both", expand=True)
        self.seccion_actual = seccion

        # Actualizar header
        labels = {
            "ventas":        "🛒  Gestor de Ventas",
            "inventario":    "📦  Inventario",
            "alertas":       "⚠   Alertas de Stock",
            "analisis":      "📊  Análisis de Ventas",
            "historial":     "🧾  Historial de Ventas",
            "configuracion": "⚙  Configuración",
        }
        self.lbl_header.configure(text=labels.get(seccion, ""))

        # Si es analisis, actualizar datos
        if seccion == "analisis":
            self.modulos[seccion].actualizar_todo()
        if seccion == "historial":
            self.modulos[seccion].cargar()
        if seccion == "alertas":
            self.modulos[seccion].cargar()
        if seccion == "ventas":
            self.modulos[seccion].refrescar_favoritos()

    def _tick(self):
        from datetime import datetime
        ahora = datetime.now()
        self.lbl_clock.configure(
            text=ahora.strftime("%A, %d/%m/%Y  —  %H:%M:%S").capitalize())
        self.after(1000, self._tick)

    def _check_stock_badge(self):
        from modules.database import obtener_alertas_stock
        try:
            alertas = obtener_alertas_stock()
        except Exception as e:
            print(f"[Stock] No se pudo revisar alertas de stock: {e}")
            self.after(30000, self._check_stock_badge)
            return
        if alertas:
            self.lbl_stock_badge.configure(
                text=f"⚠ {len(alertas)} con stock bajo")
            self.lbl_stock_badge.pack(side="right", padx=8)
        else:
            self.lbl_stock_badge.pack_forget()
        self.after(30000, self._check_stock_badge)  # revisar cada 30s


if __name__ == "__main__":
    app = App()
    app.mainloop()

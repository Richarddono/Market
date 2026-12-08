import customtkinter as ctk
from tkinter import ttk
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from modules import database as db
from modules.exportar import exportar_excel
import subprocess, os as _os
from datetime import date, timedelta
import calendar

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from modules.estilos import (AZUL, AZUL_OSC, VERDE, VERDE_OSC, ROJO, AMARILLO,
                              FONDO, PANEL, PANEL_2, CAMPO, BORDE, SELECCION,
                              TEXTO, TEXTO2, GRIS,
                              FUENTE, FUENTE_MONO, FS_TITULO, FS_SUBTITULO,
                              FS_TEXTO, FS_PEQUENO, FS_MINUSCULO,
                              ALTO_HEADER, RADIO, RADIO_CHICO, PAD, PAD_SEC)

DIAS_ES     = {0: "Dom", 1: "Lun", 2: "Mar", 3: "Mié", 4: "Jue", 5: "Vie", 6: "Sáb"}
MESES_ES    = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
               "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
COLORES_BAR = ["#2563eb", "#16a34a", "#d97706", "#7c5cff", "#dc2626",
               "#0d9488", "#c2410c", "#0369a1", "#15803d", "#a21caf"]


# ─── Helpers de rango de fechas (nada de esto toca la base de datos) ────────

def _iso(d):
    return d.isoformat()

def rango_hoy():
    hoy = date.today()
    return _iso(hoy), _iso(hoy)

def rango_ayer():
    ayer = date.today() - timedelta(days=1)
    return _iso(ayer), _iso(ayer)

def rango_esta_semana():
    hoy = date.today()
    inicio = hoy - timedelta(days=hoy.weekday())  # lunes
    return _iso(inicio), _iso(hoy)

def rango_semana_pasada():
    hoy = date.today()
    inicio_esta = hoy - timedelta(days=hoy.weekday())
    fin = inicio_esta - timedelta(days=1)
    inicio = fin - timedelta(days=6)
    return _iso(inicio), _iso(fin)

def rango_este_mes():
    hoy = date.today()
    return _iso(hoy.replace(day=1)), _iso(hoy)

def rango_mes_pasado():
    hoy = date.today()
    fin = hoy.replace(day=1) - timedelta(days=1)
    return _iso(fin.replace(day=1)), _iso(fin)

def rango_este_anio():
    hoy = date.today()
    return _iso(hoy.replace(month=1, day=1)), _iso(hoy)

def rango_mes(anio, mes):
    hoy = date.today()
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    inicio = date(anio, mes, 1)
    fin = date(anio, mes, ultimo_dia)
    if fin > hoy:
        fin = hoy if inicio <= hoy else fin
    return _iso(inicio), _iso(fin)

def rango_anio(anio):
    hoy = date.today()
    inicio = date(anio, 1, 1)
    fin = date(anio, 12, 31)
    if fin > hoy and anio == hoy.year:
        fin = hoy
    return _iso(inicio), _iso(fin)

def periodo_anterior_equivalente(fecha_ini, fecha_fin):
    """Mismo largo de días, inmediatamente antes del rango — para poder
    comparar 'cómo me fue vs. el período anterior'."""
    d1 = date.fromisoformat(fecha_ini)
    d2 = date.fromisoformat(fecha_fin)
    dias = (d2 - d1).days + 1
    prev_fin = d1 - timedelta(days=1)
    prev_ini = prev_fin - timedelta(days=dias - 1)
    return _iso(prev_ini), _iso(prev_fin)

def formato_fecha_cl(iso):
    try:
        d = date.fromisoformat(iso)
        return d.strftime("%d/%m/%Y")
    except Exception:
        return iso


def estilo_figura(figsize=(6, 3.0)):
    fig, ax = plt.subplots(figsize=figsize, facecolor=PANEL)
    ax.set_facecolor(PANEL_2)
    ax.tick_params(colors=TEXTO2, labelsize=9)
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.yaxis.grid(True, color=BORDE, linewidth=0.6, linestyle="--")
    ax.set_axisbelow(True)
    return fig, ax


class ModuloAnalisis(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.fecha_ini, self.fecha_fin = rango_este_mes()
        self.orden_top = "cantidad"
        self._build()
        self.actualizar_todo()

    # ── Construcción de la interfaz ──────────────────────────────────────

    def _build(self):
        # Encabezado
        header = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=RADIO, height=ALTO_HEADER,
                               border_width=1, border_color=BORDE)
        header.pack(fill="x", pady=(0, PAD_SEC))
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="📊  Análisis de Ventas y Ganancias",
                     font=(FUENTE, FS_TITULO, "bold"), text_color=TEXTO
                     ).pack(side="left", padx=PAD)
        ctk.CTkButton(header, text="Actualizar", command=self.actualizar_todo,
                      fg_color=AZUL, hover_color=AZUL_OSC,
                      font=(FUENTE, FS_PEQUENO, "bold"),
                      height=34, width=110
                      ).pack(side="right", padx=12)
        ctk.CTkButton(header, text="Exportar Excel",
                      command=self._exportar,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=(FUENTE, FS_PEQUENO, "bold"),
                      height=34, width=130
                      ).pack(side="right", padx=6)

        self._build_filtro_fechas()

        # Aviso del rango que se está mostrando
        self.lbl_rango = ctk.CTkLabel(self, text="", text_color=TEXTO2,
                                       font=(FUENTE, FS_PEQUENO, "bold"))
        self.lbl_rango.pack(anchor="w", padx=4, pady=(0, PAD_SEC))

        # Pestañas
        self.tabs = ctk.CTkTabview(
            self, fg_color=PANEL, corner_radius=RADIO,
            border_width=1, border_color=BORDE,
            segmented_button_fg_color=PANEL_2,
            segmented_button_selected_color=AZUL,
            segmented_button_selected_hover_color=AZUL_OSC,
            segmented_button_unselected_color=PANEL_2,
            segmented_button_unselected_hover_color=PANEL_2,
            text_color=TEXTO2, text_color_disabled=GRIS,
        )
        self.tabs.pack(fill="both", expand=True)

        self.tab_resumen    = self.tabs.add("Resumen")
        self.tab_tendencia  = self.tabs.add("Tendencia y horarios")
        self.tab_productos  = self.tabs.add("Productos")
        self.tab_pagos      = self.tabs.add("Categorías y pagos")
        self.tab_stock_lento = self.tabs.add("Stock sin movimiento")

        self._build_tab_resumen()
        self._build_tab_tendencia()
        self._build_tab_productos()
        self._build_tab_pagos()
        self._build_tab_stock_lento()

    def _build_filtro_fechas(self):
        filtro = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=RADIO,
                               border_width=1, border_color=BORDE)
        filtro.pack(fill="x", pady=(0, PAD_SEC))

        fila1 = ctk.CTkFrame(filtro, fg_color="transparent")
        fila1.pack(fill="x", padx=PAD, pady=(10, 4))
        ctk.CTkLabel(fila1, text="Período rápido:", text_color=GRIS,
                     font=(FUENTE, FS_PEQUENO)).pack(side="left", padx=(0, 10))

        presets = [
            ("Hoy",             self._aplicar_hoy),
            ("Ayer",            self._aplicar_ayer),
            ("Esta semana",     self._aplicar_esta_semana),
            ("Semana pasada",   self._aplicar_semana_pasada),
            ("Este mes",        self._aplicar_este_mes),
            ("Mes pasado",      self._aplicar_mes_pasado),
            ("Este año",        self._aplicar_este_anio),
        ]
        for texto, comando in presets:
            ctk.CTkButton(fila1, text=texto, command=comando,
                          fg_color=PANEL_2, hover_color=AZUL_OSC,
                          text_color=TEXTO2, font=(FUENTE, FS_MINUSCULO, "bold"),
                          height=28, corner_radius=RADIO_CHICO
                          ).pack(side="left", padx=3)

        fila2 = ctk.CTkFrame(filtro, fg_color="transparent")
        fila2.pack(fill="x", padx=PAD, pady=(2, 10))

        ctk.CTkLabel(fila2, text="Mes específico:", text_color=GRIS,
                     font=(FUENTE, FS_PEQUENO)).pack(side="left", padx=(0, 10))

        self.combo_mes = ctk.CTkComboBox(fila2, values=MESES_ES, width=130,
                                          font=(FUENTE, FS_MINUSCULO),
                                          fg_color=PANEL_2, button_color=AZUL,
                                          button_hover_color=AZUL_OSC,
                                          dropdown_fg_color=PANEL_2)
        self.combo_mes.set(MESES_ES[date.today().month - 1])
        self.combo_mes.pack(side="left", padx=(0, 6))

        anio_actual = date.today().year
        try:
            disponible = db.rango_fechas_disponible()
            anio_min = int((disponible["desde"] or str(anio_actual))[:4])
        except Exception:
            anio_min = anio_actual - 2
        anios = [str(a) for a in range(anio_min, anio_actual + 1)]
        if not anios:
            anios = [str(anio_actual)]

        self.combo_anio = ctk.CTkComboBox(fila2, values=anios, width=90,
                                           font=(FUENTE, FS_MINUSCULO),
                                           fg_color=PANEL_2, button_color=AZUL,
                                           button_hover_color=AZUL_OSC,
                                           dropdown_fg_color=PANEL_2)
        self.combo_anio.set(str(anio_actual))
        self.combo_anio.pack(side="left", padx=(0, 6))

        ctk.CTkButton(fila2, text="Ver mes", command=self._aplicar_mes_especifico,
                      fg_color=AZUL, hover_color=AZUL_OSC,
                      font=(FUENTE, FS_MINUSCULO, "bold"),
                      height=28, width=80, corner_radius=RADIO_CHICO
                      ).pack(side="left", padx=(0, 18))

        ctk.CTkButton(fila2, text="Ver año completo", command=self._aplicar_anio_especifico,
                      fg_color=AZUL, hover_color=AZUL_OSC,
                      font=(FUENTE, FS_MINUSCULO, "bold"),
                      height=28, width=120, corner_radius=RADIO_CHICO
                      ).pack(side="left", padx=(0, 18))

        ctk.CTkLabel(fila2, text="Rango personalizado (AAAA-MM-DD):", text_color=GRIS,
                     font=(FUENTE, FS_PEQUENO)).pack(side="left", padx=(0, 8))

        self.entry_desde = ctk.CTkEntry(fila2, width=100, placeholder_text=self.fecha_ini,
                                         font=(FUENTE_MONO, FS_MINUSCULO),
                                         fg_color=PANEL_2, text_color=TEXTO)
        self.entry_desde.pack(side="left", padx=(0, 4))
        ctk.CTkLabel(fila2, text="→", text_color=GRIS).pack(side="left")
        self.entry_hasta = ctk.CTkEntry(fila2, width=100, placeholder_text=self.fecha_fin,
                                         font=(FUENTE_MONO, FS_MINUSCULO),
                                         fg_color=PANEL_2, text_color=TEXTO)
        self.entry_hasta.pack(side="left", padx=(4, 8))
        ctk.CTkButton(fila2, text="Aplicar", command=self._aplicar_rango_personalizado,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=(FUENTE, FS_MINUSCULO, "bold"),
                      height=28, width=80, corner_radius=RADIO_CHICO
                      ).pack(side="left")

    # ── Presets de fecha ─────────────────────────────────────────────────

    def _aplicar(self, fecha_ini, fecha_fin):
        self.fecha_ini, self.fecha_fin = fecha_ini, fecha_fin
        self.actualizar_todo()

    def _aplicar_hoy(self):            self._aplicar(*rango_hoy())
    def _aplicar_ayer(self):           self._aplicar(*rango_ayer())
    def _aplicar_esta_semana(self):    self._aplicar(*rango_esta_semana())
    def _aplicar_semana_pasada(self):  self._aplicar(*rango_semana_pasada())
    def _aplicar_este_mes(self):       self._aplicar(*rango_este_mes())
    def _aplicar_mes_pasado(self):     self._aplicar(*rango_mes_pasado())
    def _aplicar_este_anio(self):      self._aplicar(*rango_este_anio())

    def _aplicar_mes_especifico(self):
        from tkinter import messagebox
        try:
            mes = MESES_ES.index(self.combo_mes.get()) + 1
            anio = int(self.combo_anio.get())
        except Exception:
            messagebox.showerror("Fecha inválida", "Elige un mes y un año válidos.")
            return
        self._aplicar(*rango_mes(anio, mes))

    def _aplicar_anio_especifico(self):
        from tkinter import messagebox
        try:
            anio = int(self.combo_anio.get())
        except Exception:
            messagebox.showerror("Fecha inválida", "Elige un año válido.")
            return
        self._aplicar(*rango_anio(anio))

    def _aplicar_rango_personalizado(self):
        from tkinter import messagebox
        desde = self.entry_desde.get().strip() or self.fecha_ini
        hasta = self.entry_hasta.get().strip() or self.fecha_fin
        try:
            d1 = date.fromisoformat(desde)
            d2 = date.fromisoformat(hasta)
        except Exception:
            messagebox.showerror("Fecha inválida",
                                  "Escribe las fechas como AAAA-MM-DD, por ejemplo 2026-08-01.")
            return
        if d1 > d2:
            d1, d2 = d2, d1
        self._aplicar(_iso(d1), _iso(d2))

    # ── Pestaña: Resumen ─────────────────────────────────────────────────

    def _build_tab_resumen(self):
        t = self.tab_resumen

        self.frame_gan = ctk.CTkFrame(t, fg_color="transparent")
        self.frame_gan.pack(fill="x", pady=(4, 8))
        self.kpi_ingresos = self._kpi_card(self.frame_gan, "💰  Ingresos", "$0", AZUL)
        self.kpi_costos   = self._kpi_card(self.frame_gan, "📦  Costos", "$0", AMARILLO)
        self.kpi_ganancia = self._kpi_card(self.frame_gan, "✅  Ganancia neta", "$0", VERDE)
        self.kpi_margen   = self._kpi_card(self.frame_gan, "📈  Margen", "—", TEXTO)
        for card in (self.kpi_ingresos, self.kpi_costos, self.kpi_ganancia, self.kpi_margen):
            card.pack(side="left", fill="x", expand=True, padx=4)

        self.frame_kpis2 = ctk.CTkFrame(t, fg_color="transparent")
        self.frame_kpis2.pack(fill="x", pady=(0, 8))
        self.kpi_ventas  = self._kpi_card(self.frame_kpis2, "N.º de ventas", "0", AZUL, small=True)
        self.kpi_unid    = self._kpi_card(self.frame_kpis2, "Unidades vendidas", "0", AZUL, small=True)
        self.kpi_ticket  = self._kpi_card(self.frame_kpis2, "Ticket promedio", "$0", AZUL, small=True)
        self.kpi_top     = self._kpi_card(self.frame_kpis2, "Producto más vendido", "—", AMARILLO, small=True)
        for card in (self.kpi_ventas, self.kpi_unid, self.kpi_ticket, self.kpi_top):
            card.pack(side="left", fill="x", expand=True, padx=4)

        comp = ctk.CTkFrame(t, fg_color=PANEL_2, corner_radius=RADIO)
        comp.pack(fill="x", pady=(0, 4))
        ctk.CTkLabel(comp, text="Comparado con el período anterior de igual duración",
                     text_color=GRIS, font=(FUENTE, FS_MINUSCULO, "bold")
                     ).pack(anchor="w", padx=PAD, pady=(8, 2))
        self.lbl_comparacion = ctk.CTkLabel(comp, text="—", text_color=TEXTO2,
                                             font=(FUENTE, FS_TEXTO))
        self.lbl_comparacion.pack(anchor="w", padx=PAD, pady=(0, 10))

    def _kpi_card(self, parent, titulo, valor, color, small=False):
        f = ctk.CTkFrame(parent, fg_color=PANEL_2, corner_radius=RADIO)
        ctk.CTkLabel(f, text=titulo, text_color=TEXTO2,
                     font=(FUENTE, FS_MINUSCULO if small else FS_PEQUENO, "bold")
                     ).pack(padx=PAD, pady=(10, 2), anchor="w")
        lbl = ctk.CTkLabel(f, text=valor, text_color=color,
                            font=(FUENTE_MONO, 15 if small else 19, "bold"))
        lbl.pack(padx=PAD, pady=(0, 10), anchor="w")
        f._valor_lbl = lbl
        return f

    # ── Pestaña: Tendencia y horarios ────────────────────────────────────

    def _build_tab_tendencia(self):
        t = self.tab_tendencia
        t.grid_columnconfigure((0, 1), weight=1)
        t.grid_rowconfigure(0, weight=1)
        t.grid_rowconfigure(1, weight=1)

        panel_serie = ctk.CTkFrame(t, fg_color=PANEL_2, corner_radius=RADIO)
        panel_serie.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=4, pady=(4, 4))
        ctk.CTkLabel(panel_serie, text="Evolución de ingresos y ganancia en el período elegido",
                     text_color=GRIS, font=(FUENTE, FS_PEQUENO, "bold")
                     ).pack(padx=PAD, pady=(10, 2), anchor="w")
        self.canvas_serie = ctk.CTkFrame(panel_serie, fg_color="transparent")
        self.canvas_serie.pack(fill="both", expand=True, padx=6, pady=(0, 8))

        panel_semana = ctk.CTkFrame(t, fg_color=PANEL_2, corner_radius=RADIO)
        panel_semana.grid(row=1, column=0, sticky="nsew", padx=(4, 2), pady=(0, 4))
        ctk.CTkLabel(panel_semana, text="¿Qué día de la semana vende más?",
                     text_color=GRIS, font=(FUENTE, FS_PEQUENO, "bold")
                     ).pack(padx=PAD, pady=(10, 2), anchor="w")
        self.canvas_semana = ctk.CTkFrame(panel_semana, fg_color="transparent")
        self.canvas_semana.pack(fill="both", expand=True, padx=6, pady=(0, 8))

        panel_hora = ctk.CTkFrame(t, fg_color=PANEL_2, corner_radius=RADIO)
        panel_hora.grid(row=1, column=1, sticky="nsew", padx=(2, 4), pady=(0, 4))
        ctk.CTkLabel(panel_hora, text="¿A qué hora hay más movimiento?",
                     text_color=GRIS, font=(FUENTE, FS_PEQUENO, "bold")
                     ).pack(padx=PAD, pady=(10, 2), anchor="w")
        self.canvas_hora = ctk.CTkFrame(panel_hora, fg_color="transparent")
        self.canvas_hora.pack(fill="both", expand=True, padx=6, pady=(0, 8))

    # ── Pestaña: Productos ───────────────────────────────────────────────

    def _build_tab_productos(self):
        t = self.tab_productos

        selector = ctk.CTkFrame(t, fg_color="transparent")
        selector.pack(fill="x", padx=4, pady=(4, 0))
        ctk.CTkLabel(selector, text="Ordenar por:", text_color=GRIS,
                     font=(FUENTE, FS_PEQUENO)).pack(side="left", padx=(0, 10))
        self.orden_var = ctk.StringVar(value="cantidad")
        for val, txt in [("cantidad", "Más unidades vendidas"),
                          ("ganancia", "Más ganancia"),
                          ("ingreso", "Más ingreso")]:
            ctk.CTkRadioButton(selector, text=txt, variable=self.orden_var, value=val,
                                text_color=TEXTO2, fg_color=AZUL,
                                command=self._actualizar_top,
                                font=(FUENTE, FS_PEQUENO)).pack(side="left", padx=10)

        panel_top = ctk.CTkFrame(t, fg_color=PANEL_2, corner_radius=RADIO)
        panel_top.pack(fill="both", expand=True, padx=4, pady=(6, 4))
        ctk.CTkLabel(panel_top, text="Top 10 productos del período elegido",
                     text_color=GRIS, font=(FUENTE, FS_PEQUENO, "bold")
                     ).pack(padx=PAD, pady=(10, 2), anchor="w")
        self.canvas_top = ctk.CTkFrame(panel_top, fg_color="transparent")
        self.canvas_top.pack(fill="both", expand=True, padx=6, pady=(0, 8))

    # ── Pestaña: Categorías y pagos ──────────────────────────────────────

    def _build_tab_pagos(self):
        t = self.tab_pagos
        t.grid_columnconfigure((0, 1), weight=1)
        t.grid_rowconfigure(0, weight=1)

        panel_cat = ctk.CTkFrame(t, fg_color=PANEL_2, corner_radius=RADIO)
        panel_cat.grid(row=0, column=0, sticky="nsew", padx=(4, 2), pady=4)
        ctk.CTkLabel(panel_cat, text="Ingresos por categoría",
                     text_color=GRIS, font=(FUENTE, FS_PEQUENO, "bold")
                     ).pack(padx=PAD, pady=(10, 2), anchor="w")
        self.canvas_cat = ctk.CTkFrame(panel_cat, fg_color="transparent")
        self.canvas_cat.pack(fill="both", expand=True, padx=6, pady=(0, 8))

        panel_pago = ctk.CTkFrame(t, fg_color=PANEL_2, corner_radius=RADIO)
        panel_pago.grid(row=0, column=1, sticky="nsew", padx=(2, 4), pady=4)
        ctk.CTkLabel(panel_pago, text="Mezcla de medios de pago",
                     text_color=GRIS, font=(FUENTE, FS_PEQUENO, "bold")
                     ).pack(padx=PAD, pady=(10, 2), anchor="w")
        self.canvas_pago = ctk.CTkFrame(panel_pago, fg_color="transparent")
        self.canvas_pago.pack(fill="both", expand=True, padx=6, pady=(0, 8))

    # ── Pestaña: Stock sin movimiento ────────────────────────────────────

    def _build_tab_stock_lento(self):
        t = self.tab_stock_lento
        ctk.CTkLabel(
            t, text="Productos activos que no tuvieron NINGUNA venta durante el período "
                    "elegido arriba. Útil para detectar mercadería que se está quedando "
                    "pegada en la bodega (bajarle el precio, dejar de reponerla, o revisar "
                    "si está bien exhibida).",
            text_color=GRIS, font=(FUENTE, FS_PEQUENO), justify="left", wraplength=900
        ).pack(anchor="w", padx=8, pady=(6, 8))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Analisis.Treeview",
            background=PANEL_2, foreground=TEXTO,
            rowheight=28, fieldbackground=PANEL_2,
            borderwidth=0, font=(FUENTE_MONO, 11))
        style.configure("Analisis.Treeview.Heading",
            background=PANEL, foreground=AMARILLO,
            font=(FUENTE, 10, "bold"), relief="flat")
        style.map("Analisis.Treeview", background=[("selected", SELECCION)])

        cont = ctk.CTkFrame(t, fg_color=PANEL_2, corner_radius=RADIO_CHICO,
                             border_width=1, border_color=BORDE)
        cont.pack(fill="both", expand=True, padx=4)

        cols = ("Código", "Nombre", "Categoría", "Stock actual", "Precio")
        self.tree_lento = ttk.Treeview(cont, columns=cols, show="headings",
                                        style="Analisis.Treeview")
        widths = [100, 260, 130, 110, 100]
        for col, w in zip(cols, widths):
            self.tree_lento.heading(col, text=col)
            self.tree_lento.column(col, width=w,
                                    anchor="w" if col in ("Nombre", "Categoría") else "center")
        sb = ttk.Scrollbar(cont, orient="vertical", command=self.tree_lento.yview)
        self.tree_lento.configure(yscrollcommand=sb.set)
        self.tree_lento.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        sb.pack(side="right", fill="y", padx=(0, 6), pady=6)

    # ── Embeber gráficos matplotlib ──────────────────────────────────────

    def _embed_fig(self, fig, frame):
        for w in frame.winfo_children():
            w.destroy()
        canvas = FigureCanvasTkAgg(fig, master=frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # ── Actualización de datos ───────────────────────────────────────────

    def actualizar_todo(self):
        d1 = formato_fecha_cl(self.fecha_ini)
        d2 = formato_fecha_cl(self.fecha_fin)
        dias = (date.fromisoformat(self.fecha_fin) - date.fromisoformat(self.fecha_ini)).days + 1
        if self.fecha_ini == self.fecha_fin:
            self.lbl_rango.configure(text=f"Mostrando: {d1}  ({dias} día)")
        else:
            self.lbl_rango.configure(text=f"Mostrando: {d1}  →  {d2}   ({dias} días)")

        self._actualizar_resumen()
        self._actualizar_serie()
        self._actualizar_patrones()
        self._actualizar_top()
        self._actualizar_categorias_pagos()
        self._actualizar_stock_lento()

    def _actualizar_resumen(self):
        datos = db.resumen_periodo(self.fecha_ini, self.fecha_fin)
        ingresos = datos["ingresos"] or 0
        costos   = datos["costos"] or 0
        ganancia = datos["ganancia"] or 0
        num_ventas = datos["num_ventas"] or 0
        unidades = datos["unidades"] or 0
        ticket = (ingresos / num_ventas) if num_ventas else 0

        self.kpi_ingresos._valor_lbl.configure(text=f"${ingresos:,.0f}")
        self.kpi_costos._valor_lbl.configure(text=f"${costos:,.0f}")
        color_gan = VERDE if ganancia >= 0 else ROJO
        self.kpi_ganancia._valor_lbl.configure(text=f"${ganancia:,.0f}", text_color=color_gan)
        margen_txt = f"{(ganancia / ingresos * 100):.1f}%" if ingresos > 0 else "—"
        self.kpi_margen._valor_lbl.configure(text=margen_txt)

        self.kpi_ventas._valor_lbl.configure(text=str(num_ventas))
        self.kpi_unid._valor_lbl.configure(text=str(unidades))
        self.kpi_ticket._valor_lbl.configure(text=f"${ticket:,.0f}")

        top = db.productos_mas_vendidos_rango(self.fecha_ini, self.fecha_fin, "cantidad", 1)
        self.kpi_top._valor_lbl.configure(
            text=top[0]["nombre_producto"][:20] if top else "Sin datos")

        # Comparación con período anterior equivalente
        prev_ini, prev_fin = periodo_anterior_equivalente(self.fecha_ini, self.fecha_fin)
        prev = db.resumen_periodo(prev_ini, prev_fin)
        prev_ing = prev["ingresos"] or 0
        prev_gan = prev["ganancia"] or 0

        def _delta_txt(actual, anterior, etiqueta):
            if anterior == 0:
                return f"{etiqueta}: sin datos en el período anterior para comparar"
            cambio = (actual - anterior) / anterior * 100
            flecha = "▲" if cambio >= 0 else "▼"
            return f"{etiqueta} {flecha} {abs(cambio):.1f}%  (antes ${anterior:,.0f})"

        texto = (f"{_delta_txt(ingresos, prev_ing, 'Ingresos')}     "
                 f"{_delta_txt(ganancia, prev_gan, 'Ganancia')}     "
                 f"— período anterior: {formato_fecha_cl(prev_ini)} → {formato_fecha_cl(prev_fin)}")
        self.lbl_comparacion.configure(text=texto)

    def _actualizar_serie(self):
        datos = db.ventas_por_dia_rango(self.fecha_ini, self.fecha_fin)
        fig, ax = estilo_figura(figsize=(11, 3.2))
        if not datos:
            ax.text(0.5, 0.5, "Sin ventas en este período", ha="center", va="center",
                    color=GRIS, transform=ax.transAxes)
        else:
            fechas = [date.fromisoformat(r["fecha"]) for r in datos]
            ingresos = [r["ingresos"] or 0 for r in datos]
            ganancias = [r["ganancia"] or 0 for r in datos]
            ax.plot(fechas, ingresos, color=AZUL, marker="o", markersize=3,
                    linewidth=1.6, label="Ingresos")
            ax.plot(fechas, ganancias, color=VERDE, marker="o", markersize=3,
                    linewidth=1.6, label="Ganancia")
            ax.fill_between(fechas, ingresos, color=AZUL, alpha=0.08)
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
            fig.autofmt_xdate(rotation=30)
            ax.legend(facecolor=PANEL_2, edgecolor=BORDE, labelcolor=TEXTO2, fontsize=9)
        fig.tight_layout()
        self._embed_fig(fig, self.canvas_serie)
        plt.close(fig)

    def _actualizar_patrones(self):
        # Por día de la semana
        datos = db.ventas_por_dia_semana_rango(self.fecha_ini, self.fecha_fin)
        fig, ax = estilo_figura(figsize=(5.2, 3.0))
        if not datos:
            ax.text(0.5, 0.5, "Sin datos", ha="center", va="center",
                    color=GRIS, transform=ax.transAxes)
        else:
            dias = [DIAS_ES.get(int(r["dia"]), r["dia"]) for r in datos]
            ingresos = [r["ingresos"] or 0 for r in datos]
            bars = ax.bar(dias, ingresos, color=AZUL, zorder=3)
            maxv = max(ingresos) if ingresos else 1
            for bar, val in zip(bars, ingresos):
                if val > 0:
                    ax.text(bar.get_x() + bar.get_width() / 2, val + maxv * 0.02,
                            f"${val/1000:.0f}k" if val >= 1000 else f"${val:.0f}",
                            ha="center", va="bottom", color=TEXTO2, fontsize=7)
        fig.tight_layout()
        self._embed_fig(fig, self.canvas_semana)
        plt.close(fig)

        # Por hora del día
        datos_h = db.ventas_por_hora_rango(self.fecha_ini, self.fecha_fin)
        fig2, ax2 = estilo_figura(figsize=(5.2, 3.0))
        if not datos_h:
            ax2.text(0.5, 0.5, "Sin datos", ha="center", va="center",
                     color=GRIS, transform=ax2.transAxes)
        else:
            horas = [f"{int(r['hora']):02d}h" for r in datos_h]
            ingresos_h = [r["ingresos"] or 0 for r in datos_h]
            ax2.bar(horas, ingresos_h, color=AMARILLO, zorder=3)
            ax2.tick_params(axis="x", labelrotation=0, labelsize=7.5)
        fig2.tight_layout()
        self._embed_fig(fig2, self.canvas_hora)
        plt.close(fig2)

    def _actualizar_top(self):
        orden = self.orden_var.get() if hasattr(self, "orden_var") else "cantidad"
        datos = db.productos_mas_vendidos_rango(self.fecha_ini, self.fecha_fin, orden, 10)
        fig, ax = estilo_figura(figsize=(10, 4.2))
        if not datos:
            ax.text(0.5, 0.5, "Sin ventas en este período", ha="center", va="center",
                    color=GRIS, transform=ax.transAxes)
            fig.tight_layout()
            self._embed_fig(fig, self.canvas_top)
            plt.close(fig)
            return

        nombres = [r["nombre_producto"][:22] for r in datos]
        cantidades = [r["total_vendido"] for r in datos]
        ganancias = [r["ganancia"] or 0 for r in datos]
        colores = COLORES_BAR[:len(nombres)]

        bars = ax.barh(nombres, cantidades, color=colores, height=0.55, zorder=3)
        for bar, val, gan in zip(bars, cantidades, ganancias):
            ax.text(bar.get_width() + max(cantidades) * 0.01,
                    bar.get_y() + bar.get_height() / 2,
                    f"{val} ud   +${gan:,.0f}",
                    va="center", ha="left", color=TEXTO2, fontsize=8)

        ax.invert_yaxis()
        ax.set_xlabel("Unidades vendidas", color=TEXTO2, fontsize=9)
        if cantidades:
            ax.set_xlim(0, max(cantidades) * 1.6)
        fig.tight_layout()
        self._embed_fig(fig, self.canvas_top)
        plt.close(fig)

    def _actualizar_categorias_pagos(self):
        datos_cat = db.ventas_por_categoria_rango(self.fecha_ini, self.fecha_fin)
        fig, ax = estilo_figura(figsize=(5.2, 3.2))
        if not datos_cat:
            ax.text(0.5, 0.5, "Sin datos", ha="center", va="center",
                    color=GRIS, transform=ax.transAxes)
        else:
            cats = [r["categoria"][:16] for r in datos_cat]
            ingresos = [r["ingresos"] or 0 for r in datos_cat]
            colores = COLORES_BAR[:len(cats)]
            ax.barh(cats, ingresos, color=colores, height=0.55, zorder=3)
            ax.invert_yaxis()
            ax.set_xlabel("Ingresos ($)", color=TEXTO2, fontsize=9)
        fig.tight_layout()
        self._embed_fig(fig, self.canvas_cat)
        plt.close(fig)

        datos_pago = db.metodos_pago_rango(self.fecha_ini, self.fecha_fin)
        fig2, ax2 = estilo_figura(figsize=(5.2, 3.2))
        if not datos_pago:
            ax2.text(0.5, 0.5, "Sin datos", ha="center", va="center",
                     color=GRIS, transform=ax2.transAxes)
        else:
            etiquetas = [r["metodo_pago"] for r in datos_pago]
            totales = [r["total"] or 0 for r in datos_pago]
            colores = COLORES_BAR[:len(etiquetas)]
            wedges, _ = ax2.pie(totales, colors=colores, startangle=90,
                                 wedgeprops={"width": 0.42, "edgecolor": PANEL_2})
            total_general = sum(totales) or 1
            ax2.legend(wedges,
                       [f"{e}  ${t:,.0f}  ({t/total_general*100:.0f}%)"
                        for e, t in zip(etiquetas, totales)],
                       loc="center left", bbox_to_anchor=(1.0, 0.5),
                       facecolor=PANEL_2, edgecolor=BORDE, labelcolor=TEXTO2, fontsize=8)
        fig2.tight_layout()
        self._embed_fig(fig2, self.canvas_pago)
        plt.close(fig2)

    def _actualizar_stock_lento(self):
        for item in self.tree_lento.get_children():
            self.tree_lento.delete(item)
        productos = db.productos_sin_movimiento(self.fecha_ini, self.fecha_fin)
        for p in productos:
            self.tree_lento.insert("", "end", values=(
                p["codigo"], p["nombre"], p["categoria"] or "General",
                p["stock"], f"${p['precio']:,.0f}"))

    def _exportar(self):
        from tkinter import messagebox
        ruta, error = exportar_excel(db)
        if error:
            messagebox.showerror("Error al exportar", error)
        else:
            messagebox.showinfo("Exportado", f"Archivo generado:\n{ruta}")
            try:
                _os.startfile(ruta)
            except Exception:
                subprocess.Popen(["explorer", "/select,", ruta])

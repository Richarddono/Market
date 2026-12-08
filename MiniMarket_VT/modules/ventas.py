import customtkinter as ctk
import tkinter
from tkinter import ttk, messagebox
from datetime import datetime
import threading
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from modules import database as db
from modules import config as cfg
from modules.impresion import imprimir_boleta, abrir_cajon_manual
from modules.estilos import (AZUL, AZUL_OSC, VERDE, VERDE_OSC, ROJO, ROJO_OSC,
                              AMARILLO, AMARILLO_OSC, FONDO, PANEL, PANEL_2,
                              CAMPO, BORDE, SECUNDARIO, SECUNDARIO_HOVER,
                              BUENO_BG, BUENO_FG, PELIGRO_BG, PELIGRO_FG,
                              TEXTO, TEXTO2, GRIS, FUENTE, FUENTE_MONO,
                              RADIO, RADIO_CHICO, PAD, PAD_SEC)


class FilaCarrito(ctk.CTkFrame):
    def __init__(self, master, item, on_remove, on_cambiar=None, on_fijar=None, **kwargs):
        super().__init__(master, fg_color=PANEL_2, corner_radius=RADIO_CHICO,
                          border_width=1, border_color=BORDE, **kwargs)
        self.item = item
        self.on_remove = on_remove
        self.on_cambiar = on_cambiar
        self.on_fijar = on_fijar
        self._build()

    def _build(self):
        nombre = self.item["nombre"][:28]
        cant   = self.item["cantidad"]
        precio = self.item["precio"]
        sub    = self.item["subtotal"]
        es_kg  = self.item.get("es_kg", False)

        ctk.CTkLabel(self, text=f"  {nombre}", font=(FUENTE, 13),
                     text_color=TEXTO, anchor="w", width=190
                     ).pack(side="left", padx=(6, 0), pady=10)

        cant_frame = ctk.CTkFrame(self, fg_color="transparent", width=96)
        cant_frame.pack(side="left")
        if es_kg or not self.on_cambiar:
            ctk.CTkLabel(cant_frame, text=f"x{cant:g}", font=(FUENTE_MONO, 12),
                         text_color=GRIS, width=96).pack()
        else:
            ctk.CTkButton(cant_frame, text="–", width=24, height=24,
                          fg_color=PANEL, hover_color=BORDE, text_color=TEXTO2,
                          font=(FUENTE, 12, "bold"), corner_radius=RADIO_CHICO - 2,
                          border_width=1, border_color=BORDE,
                          command=lambda: self.on_cambiar(-1)
                          ).pack(side="left", padx=2)
            # Campo editable: para cantidades grandes (ej. 100 unidades) es
            # mucho más rápido escribir el número que tocar "+" cien veces.
            self.cant_var = ctk.StringVar(value=f"{cant:g}")
            entry_cant = ctk.CTkEntry(cant_frame, textvariable=self.cant_var,
                                       width=36, height=26, justify="center",
                                       fg_color=PANEL, border_width=1, border_color=BORDE,
                                       text_color=TEXTO, font=(FUENTE_MONO, 13, "bold"))
            entry_cant.pack(side="left", padx=2)
            entry_cant.bind("<Return>", self._confirmar_cantidad)
            entry_cant.bind("<FocusOut>", self._confirmar_cantidad)
            entry_cant.bind("<FocusIn>", lambda e: entry_cant.select_range(0, "end"))
            ctk.CTkButton(cant_frame, text="+", width=24, height=24,
                          fg_color=PANEL, hover_color=BORDE, text_color=TEXTO2,
                          font=(FUENTE, 12, "bold"), corner_radius=RADIO_CHICO - 2,
                          border_width=1, border_color=BORDE,
                          command=lambda: self.on_cambiar(1)
                          ).pack(side="left", padx=2)

        ctk.CTkLabel(self, text=f"${precio:,.0f}", font=(FUENTE_MONO, 12),
                     text_color=GRIS, width=80).pack(side="left")
        ctk.CTkLabel(self, text=f"${sub:,.0f}", font=(FUENTE_MONO, 13, "bold"),
                     text_color=TEXTO, width=90).pack(side="left")
        ctk.CTkButton(self, text="✕", width=26, height=26,
                      fg_color="transparent", hover_color=PELIGRO_BG,
                      text_color=GRIS,
                      font=(FUENTE, 12, "bold"),
                      command=self.on_remove
                      ).pack(side="right", padx=6, pady=4)

    def _confirmar_cantidad(self, event=None):
        if self.on_fijar is None or not self.winfo_exists():
            return "break"
        self.on_fijar(self.cant_var.get().strip())
        return "break"


class TarjetaFavorito(ctk.CTkFrame):
    """Ficha de la fila de Favoritos en Ventas. Se puede tocar en cualquier
    parte para agregar 1, o usar los botones –/+ para sumar y restar del
    carrito sin tener que ir a buscarlo en la lista de abajo."""
    def __init__(self, master, producto, on_incrementar, on_decrementar, on_fijar=None, **kwargs):
        origen = producto.get("origen", "tendencia")
        es_manual = origen == "manual"
        es_kg = bool(producto.get("por_kg", 0))
        bg = "#fdf6e8" if es_manual else PANEL_2
        border = "#e8c976" if es_manual else BORDE
        super().__init__(master, fg_color=bg, corner_radius=RADIO_CHICO,
                          border_width=1, border_color=border,
                          cursor="hand2", **kwargs)
        self.producto = producto
        self.on_incrementar = on_incrementar
        self.on_decrementar = on_decrementar
        self.on_fijar = on_fijar
        self.es_kg = es_kg
        self.entry_cant = None
        self.cant_var = None
        self._build(es_manual, es_kg)
        self.bind("<Button-1>", self._click)
        for w in self.winfo_children():
            w.bind("<Button-1>", self._click)

    def _build(self, es_manual, es_kg):
        fila = ctk.CTkFrame(self, fg_color="transparent")
        fila.pack(fill="x", padx=10, pady=(8, 2))
        nombre = self.producto["nombre"]
        ctk.CTkLabel(fila, text=nombre[:20], font=(FUENTE, 12, "bold"),
                     text_color=TEXTO, anchor="w").pack(side="left", fill="x", expand=True)
        icono = "★" if es_manual else "↗"
        color_icono = AMARILLO_OSC if es_manual else "#b45309"
        ctk.CTkLabel(fila, text=icono, font=(FUENTE, 12, "bold"),
                     text_color=color_icono, width=16).pack(side="right")
        precio = self.producto["precio"]
        unidad = "/Kg" if es_kg else ""
        ctk.CTkLabel(self, text=f"${precio:,.0f}{unidad}", font=(FUENTE_MONO, 13, "bold"),
                     text_color=VERDE_OSC, anchor="w"
                     ).pack(fill="x", padx=10, pady=(0, 4), anchor="w")

        if es_kg:
            # Por peso: no tiene sentido un contador de unidades, cada toque
            # abre la ventana para ingresar el peso.
            ctk.CTkLabel(self, text="Toca para ingresar el peso",
                         font=(FUENTE, 9), text_color=GRIS
                         ).pack(fill="x", padx=10, pady=(0, 8), anchor="w")
            return

        pasos = ctk.CTkFrame(self, fg_color="transparent")
        pasos.pack(fill="x", padx=8, pady=(0, 8))
        ctk.CTkButton(pasos, text="–", width=26, height=24,
                      fg_color=PANEL, hover_color=BORDE, text_color=TEXTO2,
                      font=(FUENTE, 12, "bold"), corner_radius=RADIO_CHICO - 2,
                      border_width=1, border_color=BORDE,
                      command=self._restar
                      ).pack(side="left")
        # Campo editable: si son 100 unidades, escribir el número es mucho
        # más rápido que tocar "+" cien veces.
        self.cant_var = ctk.StringVar(value="0")
        self.entry_cant = ctk.CTkEntry(pasos, textvariable=self.cant_var,
                                        width=34, height=24, justify="center",
                                        fg_color=PANEL, border_width=1, border_color=BORDE,
                                        text_color=GRIS, font=(FUENTE_MONO, 12, "bold"))
        self.entry_cant.pack(side="left", expand=True, padx=2)
        self.entry_cant.bind("<Return>", self._confirmar_cantidad)
        self.entry_cant.bind("<FocusOut>", self._confirmar_cantidad)
        self.entry_cant.bind("<FocusIn>", lambda e: self.entry_cant.select_range(0, "end"))
        # Que el clic en el campo no se tome como "tocar la tarjeta" (que
        # agrega 1); solo debe editar el número.
        self.entry_cant.bind("<Button-1>", lambda e: "break", add="+")
        ctk.CTkButton(pasos, text="+", width=26, height=24,
                      fg_color=VERDE, hover_color=VERDE_OSC, text_color="#ffffff",
                      font=(FUENTE, 12, "bold"), corner_radius=RADIO_CHICO - 2,
                      border_width=0,
                      command=self._sumar
                      ).pack(side="right")

    def actualizar_cantidad(self, cantidad):
        if self.entry_cant is None or not self.entry_cant.winfo_exists():
            return
        # No pisar lo que la persona está escribiendo justo en este momento.
        if self.entry_cant.focus_get() is getattr(self.entry_cant, "_entry", None):
            return
        self.cant_var.set(f"{cantidad:g}" if cantidad else "0")
        self.entry_cant.configure(text_color=VERDE_OSC if cantidad else GRIS)

    def _sumar(self):
        self.on_incrementar(dict(self.producto))

    def _restar(self):
        self.on_decrementar(self.producto["id"])

    def _confirmar_cantidad(self, event=None):
        if self.on_fijar is None or not self.winfo_exists():
            return "break"
        self.on_fijar(self.producto["id"], dict(self.producto), self.cant_var.get().strip())
        return "break"

    def _click(self, event=None):
        # Tocar la tarjeta (fuera de los botones –/+) también agrega 1,
        # igual que antes.
        self.on_incrementar(dict(self.producto))


class VentanaBusqueda(ctk.CTkToplevel):
    def __init__(self, master, on_seleccionar):
        super().__init__(master)
        self.title("Buscar producto")
        self.geometry("520x440")
        self.resizable(False, False)
        self.configure(fg_color=FONDO)
        self.on_seleccionar = on_seleccionar
        self.producto_seleccionado = None
        self._build()
        # Centrar
        self.update_idletasks()
        x = (self.winfo_screenwidth()  // 2) - 260
        y = (self.winfo_screenheight() // 2) - 220
        self.geometry(f"520x440+{x}+{y}")
        self.grab_set()
        self.lift()
        self.focus_force()

    def _build(self):
        ctk.CTkLabel(self, text="Buscar producto por nombre",
                     font=(FUENTE, 13, "bold"), text_color=TEXTO
                     ).pack(padx=20, pady=(16, 8), anchor="w")

        self.busq_var = ctk.StringVar()
        self.busq_var.trace_add("write", lambda *_: self._buscar())
        self.entry = ctk.CTkEntry(self, textvariable=self.busq_var,
                             placeholder_text="Escribe el nombre del producto...",
                             height=38, fg_color=CAMPO,
                             border_color=AZUL, text_color=TEXTO,
                             font=(FUENTE, 13))
        self.entry.pack(fill="x", padx=20, pady=(0, 10))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Bus.Treeview",
            background=CAMPO, foreground=TEXTO,
            rowheight=30, fieldbackground=CAMPO,
            borderwidth=0, font=(FUENTE, 11))
        style.configure("Bus.Treeview.Heading",
            background=PANEL, foreground=AZUL,
            font=(FUENTE, 10, "bold"), relief="flat")
        style.map("Bus.Treeview", background=[("selected", "#dceee2")])

        cols = ("Codigo", "Nombre", "Stock", "Precio")
        self.tree = ttk.Treeview(self, columns=cols, show="headings",
                                  style="Bus.Treeview", height=9)
        for col, w in zip(cols, [100, 230, 60, 90]):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w,
                             anchor="w" if col == "Nombre" else "center")
        self.tree.pack(fill="both", expand=True, padx=20)
        self.tree.bind("<Double-1>", self._seleccionar)
        self.tree.bind("<Return>", self._seleccionar)

        ctk.CTkButton(self, text="Agregar al carrito",
                      command=self._seleccionar,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=(FUENTE, 12, "bold"), height=40
                      ).pack(fill="x", padx=20, pady=12)

        # Cargar todos los productos al abrir
        self._buscar()
        # Enfocar entry después de que la ventana esté lista
        self.after(100, lambda: self.entry.focus())

    def _buscar(self):
        texto = self.busq_var.get().strip()
        for item in self.tree.get_children():
            self.tree.delete(item)
        if texto:
            productos = db.buscar_productos(texto)
        else:
            productos = db.obtener_productos()
        for p in productos:
            self.tree.insert("", "end",
                values=(p["codigo"], p["nombre"], p["stock"], f"${p['precio']:,.0f}"),
                iid=str(p["id"]))

    def _seleccionar(self, event=None):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecciona un producto de la lista.", parent=self)
            return "break"
        pid = int(sel[0])
        # Buscar el producto completo en la BD
        todos = db.obtener_productos()
        prod = next((dict(p) for p in todos if p["id"] == pid), None)
        if prod:
            self.destroy()
            # Llamar callback DESPUÉS de destruir la ventana
            self.on_seleccionar(prod)
        return "break"


class VentanaPeso(ctk.CTkToplevel):
    """Ventana para ingresar el peso en Kg de un producto a granel."""
    def __init__(self, master, producto, on_confirmar):
        super().__init__(master)
        self.title("Ingresar peso")
        self.geometry("340x260")
        self.resizable(False, False)
        self.configure(fg_color=FONDO)
        self.producto   = producto
        self.on_confirmar = on_confirmar
        self._build()
        self.update_idletasks()
        x = (self.winfo_screenwidth()  // 2) - 170
        y = (self.winfo_screenheight() // 2) - 130
        self.geometry(f"340x260+{x}+{y}")
        self.grab_set()
        self.lift()
        self.focus_force()

    def _build(self):
        ctk.CTkLabel(self, text=self.producto["nombre"],
                     font=(FUENTE, 14, "bold"), text_color=TEXTO
                     ).pack(pady=(20, 4))
        ctk.CTkLabel(self,
                     text=f"Precio: ${self.producto['precio']:,.0f} / Kg",
                     font=(FUENTE, 12), text_color=GRIS
                     ).pack(pady=(0, 16))

        ctk.CTkLabel(self, text="Ingresa el peso (Kg):",
                     font=(FUENTE, 11, "bold"), text_color=TEXTO2
                     ).pack()

        self.peso_var = ctk.StringVar()
        self.entry = ctk.CTkEntry(self,
                                   textvariable=self.peso_var,
                                   placeholder_text="Ej: 0.350",
                                   height=46, width=200,
                                   fg_color=CAMPO,
                                   border_color=AZUL, border_width=2,
                                   text_color=TEXTO,
                                   font=(FUENTE_MONO, 20))
        self.entry.pack(pady=10)
        self.entry.bind("<Return>", lambda e: self._confirmar() or "break")
        self.entry.focus()

        # Subtotal en tiempo real
        self.lbl_sub = ctk.CTkLabel(self, text="Subtotal: $0",
                                     font=(FUENTE, 13, "bold"),
                                     text_color=VERDE)
        self.lbl_sub.pack(pady=(0, 10))
        self.peso_var.trace_add("write", lambda *_: self._calc())

        ctk.CTkButton(self, text="Agregar al carrito",
                      command=self._confirmar,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=(FUENTE, 13, "bold"), height=40, width=200
                      ).pack()

    def _calc(self):
        try:
            peso = float(self.peso_var.get().replace(",", ".") or 0)
            sub  = peso * self.producto["precio"]
            self.lbl_sub.configure(text=f"Subtotal: ${sub:,.0f}")
        except ValueError:
            self.lbl_sub.configure(text="Subtotal: $0")

    def _confirmar(self):
        try:
            peso = float(self.peso_var.get().replace(",", "."))
            if peso <= 0:
                return
            sub = peso * self.producto["precio"]
            # Crear item con cantidad = peso y nombre indicando kg
            item = dict(self.producto)
            item["cantidad"]  = round(peso, 3)
            item["subtotal"]  = round(sub, 0)
            item["es_kg"]     = True
            self.destroy()
            self.on_confirmar(item)
        except ValueError:
            pass


# Acciones de atajo -> qué widget de esta pantalla resaltar mientras está
# "armado" esperando el Enter de confirmación.
_ATAJOS_QUE_RESALTAN_COBRAR = ("cobrar", "cobrar_efectivo")


class ModuloVentas(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.carrito = []
        self.monto_digitos = ""
        self._timer_lector = None
        self._atajo_armado = None
        self._build()
        self._focus_scanner()
        # Respaldo global: si el foco del teclado no está sobre un campo de
        # texto (pasa fácil apenas se hace clic en un botón, una tarjeta de
        # favorito, o al cerrar una ventana emergente), Enter/números/atajos
        # dejaban de responder porque solo estaban atados al campo de
        # escaneo. Con esto responden desde cualquier parte de la pantalla
        # de Ventas, salvo que se esté escribiendo dentro de un campo real
        # (ahí se deja el comportamiento normal de escritura).
        # OJO: bind_all() está bloqueado en los widgets de customtkinter
        # (CTkFrame, CTkButton, etc. lo prohíben a propósito). Hay que
        # llamarlo sobre la ventana raíz (self.winfo_toplevel()), que es un
        # tkinter.Tk normal y sí lo permite.
        self.winfo_toplevel().bind_all("<KeyPress>", self._on_tecla_global, add="+")

    def _build(self):
        # ── Panel izquierdo (carrito) ─────────────────────────────────────────
        izq = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=RADIO,
                            border_width=1, border_color=BORDE)
        izq.pack(side="left", fill="both", expand=True, padx=(0, PAD_SEC))

        scan_frame = ctk.CTkFrame(izq, fg_color=CAMPO, corner_radius=RADIO_CHICO,
                                   border_width=1, border_color=BORDE)
        scan_frame.pack(fill="x", padx=PAD, pady=(PAD, PAD_SEC))

        scan_row = ctk.CTkFrame(scan_frame, fg_color="transparent")
        scan_row.pack(fill="x", padx=10, pady=8)

        self.codigo_var = ctk.StringVar()
        self.codigo_var.trace_add("write", self._detectar_lector)

        self.entry_scan = ctk.CTkEntry(scan_row, textvariable=self.codigo_var,
                                        placeholder_text="Escanea un código o busca un producto por nombre...",
                                        fg_color="transparent", border_width=0,
                                        text_color=TEXTO, font=(FUENTE_MONO, 14))
        self.entry_scan.pack(side="left", fill="x", expand=True, ipady=4)
        self.entry_scan.bind("<Return>", self._on_enter_scan)
        self.entry_scan.bind("<KeyPress>", self._on_tecla_scan, add="+")
        self.entry_scan.bind("<Escape>", lambda e: self._cancelar_atajo())

        ctk.CTkButton(scan_row, text="Agregar",
                      command=self._escanear,
                      fg_color=AZUL, hover_color=AZUL_OSC,
                      font=(FUENTE, 12, "bold"), height=34, width=80
                      ).pack(side="left", padx=(8, 6))

        ctk.CTkButton(scan_row, text="Buscar nombre",
                      command=self._abrir_busqueda,
                      fg_color=SECUNDARIO, hover_color=SECUNDARIO_HOVER,
                      font=(FUENTE, 12), height=34, width=115,
                      text_color=TEXTO,
                      border_width=1, border_color=BORDE
                      ).pack(side="left")

        self.lbl_estado = ctk.CTkLabel(izq, text="", text_color=VERDE_OSC,
                                        font=(FUENTE, 11))
        self.lbl_estado.pack(anchor="w", padx=PAD, pady=(2, 0))

        # ── Favoritos ────────────────────────────────────────────────────────
        fav_head = ctk.CTkFrame(izq, fg_color="transparent")
        fav_head.pack(fill="x", padx=PAD, pady=(10, 4))
        fav_izq = ctk.CTkFrame(fav_head, fg_color="transparent")
        fav_izq.pack(side="left")
        ctk.CTkLabel(fav_izq, text="★", font=(FUENTE, 13, "bold"),
                     text_color=AMARILLO_OSC).pack(side="left")
        ctk.CTkLabel(fav_izq, text=" Favoritos", font=(FUENTE, 12, "bold"),
                     text_color=TEXTO).pack(side="left")
        ctk.CTkLabel(fav_izq, text="  — más vendidos y marcados por ti",
                     font=(FUENTE, 10), text_color=GRIS).pack(side="left")
        ctk.CTkButton(fav_head, text="Editar en Inventario",
                      command=self._ir_a_gestion_favoritos,
                      fg_color="transparent", hover_color=PANEL_2,
                      text_color=VERDE_OSC, font=(FUENTE, 10, "bold"),
                      height=22, width=130
                      ).pack(side="right")

        self.frame_favoritos = ctk.CTkFrame(izq, fg_color="transparent")
        self.frame_favoritos.pack(fill="x", padx=PAD, pady=(0, PAD_SEC))
        self._render_favoritos()

        header = ctk.CTkFrame(izq, fg_color="transparent")
        header.pack(fill="x", padx=PAD, pady=(4, 2))
        for txt, w in [("Producto", 228), ("Cantidad", 96), ("Precio", 80), ("Subtotal", 90)]:
            ctk.CTkLabel(header, text=txt.upper(), text_color=GRIS,
                         font=(FUENTE, 10, "bold"), width=w, anchor="w"
                         ).pack(side="left")

        self.scroll_carrito = ctk.CTkScrollableFrame(izq, fg_color=FONDO, height=200,
                                                       corner_radius=RADIO_CHICO,
                                                       border_width=1, border_color=BORDE)
        self.scroll_carrito.pack(fill="both", expand=True, padx=PAD)

        sep = ctk.CTkFrame(izq, height=1, fg_color=BORDE)
        sep.pack(fill="x", padx=PAD, pady=(8, 4))

        tot_frame = ctk.CTkFrame(izq, fg_color="transparent")
        tot_frame.pack(fill="x", padx=PAD, pady=4)
        col_tot = ctk.CTkFrame(tot_frame, fg_color="transparent")
        col_tot.pack(side="left")
        ctk.CTkLabel(col_tot, text="Total a pagar", font=(FUENTE, 13, "bold"),
                     text_color=TEXTO2).pack(anchor="w")
        self.lbl_items = ctk.CTkLabel(col_tot, text="0 producto(s)",
                                       text_color=GRIS, font=(FUENTE, 11))
        self.lbl_items.pack(anchor="w")
        self.lbl_total = ctk.CTkLabel(tot_frame, text="$0",
                                       font=(FUENTE_MONO, 30, "bold"), text_color=VERDE)
        self.lbl_total.pack(side="right")

        ctk.CTkButton(izq, text="Vaciar carrito", command=self._limpiar,
                      fg_color="transparent", hover_color=PELIGRO_BG,
                      text_color=GRIS, border_width=1, border_color=BORDE,
                      font=(FUENTE, 11), height=32
                      ).pack(anchor="e", padx=PAD, pady=(6, PAD))

        # ── Panel derecho (pago) ──────────────────────────────────────────────
        der = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=RADIO, width=320,
                            border_width=1, border_color=BORDE)
        der.pack(side="right", fill="y")
        der.pack_propagate(False)

        ctk.CTkLabel(der, text="Método de pago",
                     font=(FUENTE, 14, "bold"), text_color=TEXTO
                     ).pack(pady=(18, 8), padx=PAD, anchor="w")

        self.metodo_var = ctk.StringVar(value="Efectivo")
        seg = ctk.CTkFrame(der, fg_color=CAMPO, corner_radius=RADIO_CHICO,
                            border_width=1, border_color=BORDE)
        seg.pack(fill="x", padx=PAD, pady=(0, 12))
        seg.grid_columnconfigure((0, 1, 2), weight=1, uniform="metodo")
        self._botones_metodo = {}
        for i, metodo in enumerate(("Efectivo", "Debito", "Credito")):
            b = ctk.CTkButton(seg, text=metodo, width=1,
                               command=lambda m=metodo: self._elegir_metodo(m),
                               fg_color="transparent", text_color=TEXTO2,
                               hover_color=PANEL_2, corner_radius=RADIO_CHICO - 1,
                               font=(FUENTE, 11, "bold"), height=34,
                               border_width=0)
            b.grid(row=0, column=i, sticky="ew", padx=2, pady=2)
            self._botones_metodo[metodo] = b
        self._refrescar_metodo()

        self.frame_efectivo = ctk.CTkFrame(der, fg_color="transparent")
        self.frame_efectivo.pack(fill="x", padx=PAD, pady=(2, 4))

        fila_recibido = ctk.CTkFrame(self.frame_efectivo, fg_color=CAMPO, corner_radius=RADIO_CHICO,
                                      border_width=1, border_color=BORDE)
        fila_recibido.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(fila_recibido, text="Recibido", text_color=TEXTO2,
                     font=(FUENTE, 12, "bold")).pack(side="left", padx=12, pady=10)
        self.lbl_recibido = ctk.CTkLabel(fila_recibido, text="$0",
                                          font=(FUENTE_MONO, 17, "bold"), text_color=TEXTO)
        self.lbl_recibido.pack(side="right", padx=12)

        fila_vuelto = ctk.CTkFrame(self.frame_efectivo, fg_color=BUENO_BG, corner_radius=RADIO_CHICO,
                                    border_width=1, border_color=BORDE)
        fila_vuelto.pack(fill="x")
        ctk.CTkLabel(fila_vuelto, text="Vuelto", text_color=BUENO_FG,
                     font=(FUENTE, 12, "bold")).pack(side="left", padx=12, pady=10)
        self.lbl_vuelto = ctk.CTkLabel(fila_vuelto, text="$0",
                                        font=(FUENTE_MONO, 17, "bold"), text_color=BUENO_FG)
        self.lbl_vuelto.pack(side="right", padx=12)

        # Teclado numérico grande, para no tener que escribir a mano
        teclado = ctk.CTkFrame(self.frame_efectivo, fg_color="transparent")
        teclado.pack(fill="x", pady=(8, 0))
        for i in range(3):
            teclado.grid_columnconfigure(i, weight=1)
        teclas = [("1", "1"), ("2", "2"), ("3", "3"),
                  ("4", "4"), ("5", "5"), ("6", "6"),
                  ("7", "7"), ("8", "8"), ("9", "9"),
                  ("C", "C"), ("0", "0"), ("⌫", "BS")]
        for idx, (txt, valor) in enumerate(teclas):
            fila_g, col_g = divmod(idx, 3)
            es_c   = valor == "C"
            fg     = PELIGRO_BG if es_c else CAMPO
            fgtext = PELIGRO_FG if es_c else TEXTO
            ctk.CTkButton(teclado, text=txt, width=0, height=42,
                          fg_color=fg, hover_color=BORDE, text_color=fgtext,
                          font=(FUENTE_MONO, 15, "bold"), corner_radius=RADIO_CHICO,
                          border_width=1, border_color=PELIGRO_FG if es_c else BORDE,
                          command=lambda v=valor: self._tecla_monto(v)
                          ).grid(row=fila_g, column=col_g, sticky="nsew", padx=3, pady=3)

        self.btn_cobrar = ctk.CTkButton(der, text="✓  COBRAR",
                      command=self._cobrar,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=(FUENTE, 17, "bold"), height=54,
                      corner_radius=RADIO_CHICO,
                      border_width=0)
        self.btn_cobrar.pack(fill="x", padx=PAD, pady=(14, 8))
        self.btn_cobrar.bind("<Return>", lambda e: self._cobrar())
        self.btn_cobrar.bind("<space>",  lambda e: self._cobrar())

        info_cajon = ctk.CTkFrame(der, fg_color=CAMPO, corner_radius=RADIO_CHICO,
                                   border_width=1, border_color=BORDE)
        info_cajon.pack(fill="x", padx=PAD, pady=(4, 6))
        ctk.CTkLabel(info_cajon, text="Cajón conectado — se abre solo al cobrar.",
                     text_color=TEXTO2, font=(FUENTE, 10), wraplength=250, justify="left"
                     ).pack(padx=10, pady=8, anchor="w")

        self.btn_cajon = ctk.CTkButton(der, text="Abrir cajón manual",
                      command=self._abrir_cajon,
                      fg_color="transparent", hover_color=PANEL_2,
                      border_width=1, border_color=BORDE,
                      font=(FUENTE, 11), height=32, text_color=TEXTO2)
        self.btn_cajon.pack(fill="x", padx=PAD, pady=(0, PAD))

    # ── Favoritos ────────────────────────────────────────────────────────────

    def _render_favoritos(self):
        for w in self.frame_favoritos.winfo_children():
            w.destroy()
        try:
            favoritos = db.obtener_favoritos(limite=6)
        except Exception as e:
            print(f"[Favoritos] No se pudieron cargar: {e}")
            favoritos = []
        if not favoritos:
            ctk.CTkLabel(self.frame_favoritos,
                         text="Aún no hay favoritos — marca productos con ★ en Inventario, "
                              "o espera a que se vendan lo suficiente para aparecer solos.",
                         text_color=GRIS, font=(FUENTE, 10)).pack(anchor="w")
            return
        for i in range(len(favoritos)):
            self.frame_favoritos.grid_columnconfigure(i, weight=1)
        self._tarjetas_favoritos = {}
        for i, prod in enumerate(favoritos):
            tarjeta = TarjetaFavorito(self.frame_favoritos, prod,
                                       on_incrementar=self._agregar_al_carrito,
                                       on_decrementar=self._restar_favorito,
                                       on_fijar=self._fijar_favorito)
            tarjeta.grid(row=0, column=i, sticky="nsew", padx=3)
            self._tarjetas_favoritos[prod["id"]] = tarjeta
        self._sync_cantidades_favoritos()

    def refrescar_favoritos(self):
        self._render_favoritos()

    def _restar_favorito(self, producto_id):
        """Botón '–' de una tarjeta de favorito: resta 1 del carrito si ese
        producto ya está agregado (por unidad, no por kg)."""
        for idx, item in enumerate(self.carrito):
            if item["id"] == producto_id and not item.get("es_kg"):
                self._cambiar_cantidad(idx, -1)
                return

    def _fijar_favorito(self, producto_id, producto, texto):
        """Se escribió un número directamente en el campo de cantidad de
        una tarjeta de favorito (para no tener que tocar '+' cien veces).
        Si el producto ya está en el carrito, ajusta su cantidad; si no,
        lo agrega directamente con esa cantidad."""
        for idx, item in enumerate(self.carrito):
            if item["id"] == producto_id and not item.get("es_kg"):
                self._fijar_cantidad(idx, texto)
                return
        try:
            nueva = float(texto.replace(",", "."))
        except ValueError:
            self._sync_cantidades_favoritos()
            return
        if nueva <= 0:
            self._sync_cantidades_favoritos()
            return
        stock_actual = producto.get("stock", 0)
        if not self._confirmar_stock(producto["nombre"], stock_actual, nueva):
            self._sync_cantidades_favoritos()
            return
        self.carrito.append({
            "id":            producto["id"],
            "codigo":        producto.get("codigo", ""),
            "nombre":        producto["nombre"],
            "cantidad":      nueva,
            "precio":        float(producto["precio"]),
            "precio_compra": float(producto.get("precio_compra") or 0),
            "subtotal":      nueva * float(producto["precio"]),
        })
        self.lbl_estado.configure(
            text=f"{producto['nombre']} x{nueva:g}", text_color=VERDE_OSC)
        self._actualizar_carrito()
        self._focus_scanner()

    def _sync_cantidades_favoritos(self):
        """Mantiene el número que se ve en cada tarjeta de favorito al día
        con lo que realmente hay en el carrito."""
        cantidades = {}
        for item in self.carrito:
            if not item.get("es_kg"):
                cantidades[item["id"]] = cantidades.get(item["id"], 0) + item["cantidad"]
        for pid, tarjeta in getattr(self, "_tarjetas_favoritos", {}).items():
            if tarjeta.winfo_exists():
                tarjeta.actualizar_cantidad(cantidades.get(pid, 0))

    def _ir_a_gestion_favoritos(self):
        widget = self.master
        while widget is not None:
            if hasattr(widget, "modulos") and hasattr(widget, "mostrar"):
                widget.mostrar("inventario")
                return
            widget = getattr(widget, "master", None)

    # ── Método de pago (segmentado) ──────────────────────────────────────────

    def _elegir_metodo(self, metodo):
        self.metodo_var.set(metodo)
        self._refrescar_metodo()
        self._on_metodo_cambio()

    def _refrescar_metodo(self):
        actual = self.metodo_var.get()
        for metodo, boton in self._botones_metodo.items():
            if metodo == actual:
                boton.configure(fg_color=VERDE, text_color="#ffffff", hover_color=VERDE_OSC)
            else:
                boton.configure(fg_color="transparent", text_color=TEXTO2, hover_color=PANEL_2)

    def _abrir_cajon(self):
        c = cfg.cargar_config()
        abrir_cajon_manual(c.get("metodo_cajon", "impresora"), c.get("puerto_serial", "COM1"))

    # ── Teclado numérico del monto recibido ──────────────────────────────────

    def _tecla_monto(self, valor):
        if valor == "C":
            self.monto_digitos = ""
        elif valor == "BS":
            self.monto_digitos = self.monto_digitos[:-1]
        elif valor.isdigit():
            if len(self.monto_digitos) < 9:
                self.monto_digitos += valor
        self._refrescar_monto()

    def _refrescar_monto(self):
        monto = int(self.monto_digitos) if self.monto_digitos else 0
        self.lbl_recibido.configure(text=f"${monto:,.0f}")
        self._calcular_vuelto()

    def _monto_recibido(self):
        return float(int(self.monto_digitos)) if self.monto_digitos else 0.0

    # ── Scanner ──────────────────────────────────────────────────────────────

    def _focus_scanner(self):
        self.after(150, lambda: self.entry_scan.focus())

    def _detectar_lector(self, *args):
        codigo = self.codigo_var.get().strip()
        # Si había un atajo armado y el usuario sigue escribiendo/escaneando
        # otra cosa, se cancela: claramente no venía a confirmar el atajo.
        if self._atajo_armado and codigo:
            self._cancelar_atajo()
        if self._timer_lector:
            self.after_cancel(self._timer_lector)
            self._timer_lector = None
        if len(codigo) >= 4:
            self._timer_lector = self.after(120, self._escanear_auto)

    def _escanear_auto(self):
        if len(self.codigo_var.get().strip()) >= 4:
            self._escanear()

    def _escanear(self, event=None):
        codigo = self.codigo_var.get().strip()
        if not codigo:
            return
        self.codigo_var.set("")
        if self._timer_lector:
            self.after_cancel(self._timer_lector)
            self._timer_lector = None

        producto = db.buscar_por_codigo(codigo)
        if not producto:
            self.lbl_estado.configure(
                text=f"Código no encontrado. Use 'Buscar nombre'.",
                text_color=ROJO)
            return
        self._agregar_al_carrito(dict(producto))

    def _abrir_busqueda(self):
        VentanaBusqueda(self, on_seleccionar=self._agregar_al_carrito)

    def _confirmar_stock(self, nombre, stock_disponible, cantidad_pedida):
        """
        Si se pide más de lo que hay en el sistema, avisa y pide
        confirmación antes de dejar que la venta deje el stock en
        negativo (útil para no perder de vista diferencias de inventario,
        pero sin bloquear una venta real si el negocio lo permite).
        """
        if cantidad_pedida <= stock_disponible:
            return True
        return messagebox.askyesno(
            "Stock insuficiente",
            f"'{nombre}' tiene {stock_disponible} en el sistema y se están "
            f"pidiendo {cantidad_pedida}.\n\n¿Agregar igual? (el stock quedará "
            "en negativo hasta que se corrija en Inventario)")

    def _agregar_al_carrito(self, producto):
        """Agrega producto al carrito. Soporta unidades y kg."""
        # Producto por kg que viene de VentanaPeso (ya trae peso y subtotal)
        if producto.get("es_kg"):
            stock_actual = producto.get("stock", 0)
            if not self._confirmar_stock(producto["nombre"], stock_actual, producto["cantidad"]):
                self._focus_scanner()
                return
            nombre_kg = f"{producto['nombre']} ({producto['cantidad']} Kg)"
            self.carrito.append({
                "id":            producto["id"],
                "codigo":        producto.get("codigo", ""),
                "nombre":        nombre_kg,
                "cantidad":      producto["cantidad"],
                "precio":        float(producto["precio"]),
                "precio_compra": float(producto.get("precio_compra") or 0),
                "subtotal":      float(producto["subtotal"]),
                "es_kg":         True,
            })
            self.lbl_estado.configure(
                text=f"{producto['nombre']} — {producto['cantidad']} Kg agregado",
                text_color=VERDE_OSC)
            self._actualizar_carrito()
            self._focus_scanner()
            return

        # Producto por kg desde busqueda por nombre o favoritos
        if producto.get("por_kg", 0):
            VentanaPeso(self, producto, on_confirmar=self._agregar_al_carrito)
            return

        # Producto normal por unidad
        stock_actual = producto.get("stock", 0)
        for item in self.carrito:
            if item["id"] == producto["id"] and not item.get("es_kg"):
                nueva_cantidad = item["cantidad"] + 1
                if not self._confirmar_stock(producto["nombre"], stock_actual, nueva_cantidad):
                    self._focus_scanner()
                    return
                item["cantidad"] = nueva_cantidad
                item["subtotal"] = item["cantidad"] * item["precio"]
                self.lbl_estado.configure(
                    text=f"{producto['nombre']} x{item['cantidad']}",
                    text_color=VERDE_OSC)
                self._actualizar_carrito()
                self._focus_scanner()
                return

        if not self._confirmar_stock(producto["nombre"], stock_actual, 1):
            self._focus_scanner()
            return

        self.carrito.append({
            "id":            producto["id"],
            "codigo":        producto.get("codigo", ""),
            "nombre":        producto["nombre"],
            "cantidad":      1,
            "precio":        float(producto["precio"]),
            "precio_compra": float(producto.get("precio_compra") or 0),
            "subtotal":      float(producto["precio"]),
        })
        self.lbl_estado.configure(
            text=f"{producto['nombre']} agregado al carrito",
            text_color=VERDE_OSC)
        self._actualizar_carrito()
        self._focus_scanner()

    def _cambiar_cantidad(self, idx, delta):
        if not (0 <= idx < len(self.carrito)):
            return
        item = self.carrito[idx]
        nueva = item["cantidad"] + delta
        if nueva <= 0:
            self._quitar_item(idx)
            return
        if delta > 0:
            producto = db.buscar_por_codigo(item.get("codigo", "")) if item.get("codigo") else None
            stock_actual = producto["stock"] if producto else 0
            if not self._confirmar_stock(item["nombre"], stock_actual, nueva):
                return
        item["cantidad"] = nueva
        item["subtotal"] = nueva * item["precio"]
        self._actualizar_carrito()

    def _fijar_cantidad(self, idx, texto):
        """Se escribió un número directamente en el campo de cantidad de
        una fila del carrito (para no tener que tocar '+' cien veces)."""
        if not (0 <= idx < len(self.carrito)):
            return
        item = self.carrito[idx]
        try:
            nueva = float(texto.replace(",", "."))
        except ValueError:
            self._actualizar_carrito()  # deja el texto invalido, se restaura
            return
        if nueva <= 0:
            self._quitar_item(idx)
            return
        if nueva > item["cantidad"]:
            producto = db.buscar_por_codigo(item.get("codigo", "")) if item.get("codigo") else None
            stock_actual = producto["stock"] if producto else 0
            if not self._confirmar_stock(item["nombre"], stock_actual, nueva):
                self._actualizar_carrito()
                return
        item["cantidad"] = nueva
        item["subtotal"] = nueva * item["precio"]
        self._actualizar_carrito()

    def _actualizar_carrito(self):
        for w in self.scroll_carrito.winfo_children():
            w.destroy()
        for i, item in enumerate(self.carrito):
            def make_remove(i=i):
                return lambda: self._quitar_item(i)
            def make_cambiar(i=i):
                return lambda delta: self._cambiar_cantidad(i, delta)
            def make_fijar(i=i):
                return lambda texto: self._fijar_cantidad(i, texto)
            fila = FilaCarrito(self.scroll_carrito, item,
                                on_remove=make_remove(), on_cambiar=make_cambiar(),
                                on_fijar=make_fijar())
            fila.pack(fill="x", pady=3)

        total = sum(i["subtotal"] for i in self.carrito)
        self.lbl_total.configure(text=f"${total:,.0f}")
        unidades = sum(i["cantidad"] for i in self.carrito)
        self.lbl_items.configure(
            text=f"{unidades:g} unidades · {len(self.carrito)} producto(s)")
        self._calcular_vuelto()
        self._sync_cantidades_favoritos()

    def _quitar_item(self, idx):
        if 0 <= idx < len(self.carrito):
            self.carrito.pop(idx)
            self._actualizar_carrito()

    def _limpiar(self):
        if self.carrito and not messagebox.askyesno("Limpiar", "¿Vaciar el carrito?"):
            return
        self.carrito.clear()
        self.lbl_estado.configure(text="")
        self._actualizar_carrito()

    def _toggle_efectivo(self):
        if self.metodo_var.get() == "Efectivo":
            self.frame_efectivo.pack(fill="x", padx=PAD, pady=(2, 4))
        else:
            self.frame_efectivo.pack_forget()

    def _on_metodo_cambio(self):
        """Al cambiar método: muestra/oculta efectivo y si es débito/crédito cobra directo con Enter."""
        self._toggle_efectivo()
        metodo = self.metodo_var.get()
        if metodo in ("Debito", "Credito"):
            self.after(100, lambda: self.btn_cobrar.focus())

    def _calcular_vuelto(self):
        try:
            monto  = self._monto_recibido()
            total  = sum(i["subtotal"] for i in self.carrito)
            vuelto = max(0, monto - total)
            if monto >= total and total > 0:
                bg, fg = BUENO_BG, BUENO_FG
            elif monto < total and self.monto_digitos:
                bg, fg = PELIGRO_BG, PELIGRO_FG
            else:
                bg, fg = CAMPO, TEXTO2
            self.lbl_vuelto.configure(text=f"${vuelto:,.0f}", text_color=fg)
            self.lbl_vuelto.master.configure(fg_color=bg)
        except Exception:
            self.lbl_vuelto.configure(text="$0")

    # ── Atajos de teclado configurables ──────────────────────────────────────

    def _on_tecla_global(self, event):
        """Respaldo application-wide: mientras la pantalla de Ventas esté
        visible y el foco NO esté sobre un campo de texto real, el teclado
        físico maneja el cobro directamente (números → monto recibido,
        Enter → cobrar/confirmar atajo, Escape → cancelar, + ' { } ¿ →
        armar atajo). Si el foco SÍ está en un campo de texto (código de
        barra, buscador, peso, etc.) no se toca nada para no interferir
        con lo que la persona está escribiendo ahí."""
        if not self.winfo_ismapped():
            return None
        # Si hay una ventana modal abierta (buscar producto, ingresar peso,
        # un mensaje de confirmación), que ella maneje su propio teclado.
        grab = self.grab_current()
        if grab is not None and grab != self.winfo_toplevel():
            return None
        if isinstance(event.widget, (tkinter.Entry, ttk.Entry)):
            return None

        keysym = event.keysym
        if keysym == "Return":
            return self._on_enter_scan()
        if keysym == "Escape":
            self._cancelar_atajo()
            return None
        if keysym == "BackSpace":
            self._tecla_monto("BS")
            return "break"

        char = event.char
        if char and char.isdigit():
            self._tecla_monto(char)
            return "break"

        return self._on_tecla_scan(event)

    def _on_tecla_scan(self, event):
        """Si el carácter presionado tiene un atajo asignado en Configuración,
        lo 'arma' (resalta el control) y consume la tecla — se confirma con
        Enter, así nunca se dispara una acción por escribir un producto que
        de casualidad tenga ese símbolo en el nombre."""
        char = event.char
        if not char:
            return None
        atajos = cfg.cargar_config().get("atajos", {})
        accion = atajos.get(char)
        if not accion or accion == "ninguno":
            return None
        self._atajo_armado = accion
        self.lbl_estado.configure(
            text=f"Atajo '{char}' listo — presiona Enter para confirmar, Esc para cancelar.",
            text_color=AMARILLO_OSC)
        return "break"

    def _on_enter_scan(self, event=None):
        if self._atajo_armado:
            accion = self._atajo_armado
            self._atajo_armado = None
            self._ejecutar_atajo(accion)
            return "break"
        self._escanear()

    def _cancelar_atajo(self):
        if self._atajo_armado:
            self._atajo_armado = None
            self.lbl_estado.configure(text="")

    def _ejecutar_atajo(self, accion):
        if accion == "cobrar_efectivo":
            if self.metodo_var.get() == "Efectivo":
                self._cobrar()
            else:
                self.lbl_estado.configure(
                    text="Ese atajo cobra solo si el método es Efectivo.",
                    text_color=ROJO)
        elif accion == "cobrar":
            self._cobrar()
        elif accion == "metodo_efectivo":
            self._elegir_metodo("Efectivo")
        elif accion == "metodo_debito":
            self._elegir_metodo("Debito")
        elif accion == "metodo_credito":
            self._elegir_metodo("Credito")
        elif accion == "abrir_cajon":
            self._abrir_cajon()
        elif accion == "enfocar_buscar":
            self._focus_scanner()
        elif accion == "vaciar_carrito":
            self._limpiar()

    # ── Cobro ─────────────────────────────────────────────────────────────────

    def _cobrar(self):
        if not self.carrito:
            messagebox.showwarning("Carrito vacío", "Agrega productos antes de cobrar.")
            return

        total   = sum(i["subtotal"] for i in self.carrito)
        metodo  = self.metodo_var.get()
        monto_r = 0.0
        vuelto  = 0.0

        if metodo == "Efectivo":
            monto_r = self._monto_recibido()
            if monto_r < total:
                messagebox.showerror("Monto insuficiente",
                    f"Recibido: ${monto_r:,.0f} — Total: ${total:,.0f}")
                return
            vuelto = monto_r - total

        ahora    = datetime.now()
        fecha    = ahora.strftime("%Y-%m-%d")
        hora     = ahora.strftime("%H:%M:%S")

        # Deshabilitar botón para evitar doble cobro
        self.btn_cobrar.configure(state="disabled", text="Procesando...")
        self.update()

        try:
            # 1. Registrar venta en BD
            venta_id = db.registrar_venta(fecha, hora, total, metodo, monto_r, vuelto, self.carrito)

            # 2. Imprimir en hilo separado (no bloquea la UI)
            items_copia = [dict(i) for i in self.carrito]
            def imprimir_en_hilo():
                try:
                    imprimir_boleta(venta_id, fecha, hora, items_copia,
                                    total, metodo, monto_r, vuelto)
                except Exception as e:
                    print(f"[Impresion] Error: {e}")

            threading.Thread(target=imprimir_en_hilo, daemon=True).start()

            # 3. Mostrar resumen
            msg = f"Venta N.{venta_id:06d} registrada\n\nTotal: ${total:,.0f}\nMétodo: {metodo}"
            if metodo == "Efectivo":
                msg += f"\nVuelto: ${vuelto:,.0f}"
            messagebox.showinfo("Venta completada", msg)

            # 4. Limpiar
            self.carrito.clear()
            self.monto_digitos = ""
            self.lbl_estado.configure(text="")
            self._actualizar_carrito()
            self._refrescar_monto()
            self._render_favoritos()  # los más vendidos pueden haber cambiado

        except Exception as e:
            messagebox.showerror("Error al registrar", f"No se pudo registrar la venta:\n{e}")
        finally:
            self.btn_cobrar.configure(state="normal", text="✓  COBRAR")
            self._focus_scanner()

import customtkinter as ctk
from tkinter import ttk, messagebox
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from modules import database as db
from modules.estilos import (AZUL, AZUL_OSC, VERDE, VERDE_OSC, ROJO, ROJO_OSC,
                              AMARILLO, AMARILLO_OSC, FONDO, PANEL, PANEL_2,
                              CAMPO, BORDE, SELECCION, ADVERTENCIA_BG, ADVERTENCIA_FG,
                              PELIGRO_BG, PELIGRO_FG, TEXTO, GRIS)


class TablaProductos(ctk.CTkFrame):
    COLS = ("Fav.", "ID", "Código", "Nombre", "Categoría", "Stock", "Mín.", "P.Compra", "P.Venta", "Margen", "Tipo")

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.configure(fg_color=PANEL, corner_radius=10,
                        border_width=1, border_color=BORDE)
        self._build()

    def _build(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Inv.Treeview",
            background=CAMPO, foreground=TEXTO,
            rowheight=28, fieldbackground=CAMPO,
            borderwidth=0, font=("Consolas", 11))
        style.configure("Inv.Treeview.Heading",
            background=PANEL, foreground=AZUL,
            font=("Segoe UI", 10, "bold"), relief="flat")
        style.map("Inv.Treeview", background=[("selected", SELECCION)])

        self.tree = ttk.Treeview(self, columns=self.COLS, show="headings",
                                  style="Inv.Treeview", selectmode="browse")
        widths = [36, 40, 100, 165, 90, 52, 45, 80, 80, 68, 55]
        for col, w in zip(self.COLS, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w,
                             anchor="w" if col in ("Nombre", "Categoría") else "center")

        self.tree.tag_configure("alerta", background=ADVERTENCIA_BG, foreground=ADVERTENCIA_FG)
        self.tree.tag_configure("normal", background=CAMPO)
        self.tree.tag_configure("margen_bajo", background=PELIGRO_BG, foreground=PELIGRO_FG)

        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        sb.pack(side="right", fill="y", padx=(0, 6), pady=6)

    def cargar(self, productos):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for p in productos:
            compra = p["precio_compra"] if p["precio_compra"] else 0
            venta  = p["precio"]
            if compra > 0:
                margen_pct = ((venta - compra) / compra) * 100
                margen_txt = f"{margen_pct:.0f}%"
            else:
                margen_pct = None
                margen_txt = "—"

            # Tag: alerta stock tiene prioridad, luego margen bajo
            if p["stock"] <= p["stock_minimo"]:
                tag = "alerta"
            elif margen_pct is not None and margen_pct < 10:
                tag = "margen_bajo"
            else:
                tag = "normal"

            d = dict(p) if hasattr(p, "keys") else p
            tipo = "Kg" if d.get("por_kg", 0) else "Unid."
            fav  = "★" if d.get("favorito", 0) else ""
            self.tree.insert("", "end",
                values=(fav, p["id"], p["codigo"], p["nombre"], p["categoria"],
                        p["stock"], p["stock_minimo"],
                        f"${compra:,.0f}", f"${venta:,.0f}", margen_txt, tipo),
                tags=(tag,), iid=str(p["id"]))

    def seleccionado_id(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None


class FormProducto(ctk.CTkToplevel):
    def __init__(self, master, titulo, datos=None, callback=None):
        super().__init__(master)
        self.title(titulo)
        self.geometry("440x720")
        self.resizable(False, False)
        self.configure(fg_color=FONDO)
        self.callback = callback
        self.datos = datos or {}
        self._build()
        self.grab_set()
        self.focus()
        # Centrar ventana
        self.update_idletasks()
        x = (self.winfo_screenwidth()  // 2) - 220
        y = (self.winfo_screenheight() // 2) - 360
        self.geometry(f"440x660+{x}+{y}")

    def _field(self, label, row, value=""):
        ctk.CTkLabel(self, text=label, text_color=GRIS,
                     font=("Segoe UI", 11)).grid(row=row, column=0, sticky="w", padx=24, pady=(10,0))
        entry = ctk.CTkEntry(self, width=300, height=34,
                             fg_color=CAMPO, border_color=AZUL,
                             text_color=TEXTO, font=("Consolas", 12))
        entry.insert(0, str(value))
        entry.grid(row=row+1, column=0, padx=24, pady=(2,0), sticky="w")
        return entry

    def _build(self):
        d = dict(self.datos) if hasattr(self.datos, "keys") else self.datos
        self.e_codigo    = self._field("Código de barras",      0,  d.get("codigo", ""))
        self.e_nombre    = self._field("Nombre del producto",   2,  d.get("nombre", ""))
        self.e_categoria = self._field("Categoría",             4,  d.get("categoria", "General"))
        self.e_stock     = self._field("Stock actual",          6,  d.get("stock", "0"))
        self.e_minimo    = self._field("Stock mínimo (alerta)", 8,  d.get("stock_minimo", "5"))
        self.e_compra    = self._field("Precio de compra ($)",  10, d.get("precio_compra", "0"))
        self.e_venta     = self._field("Precio de venta ($)",   12, d.get("precio", ""))

        # Panel de margen en tiempo real
        self.panel_margen = ctk.CTkFrame(self, fg_color=PANEL_2, corner_radius=8)
        self.panel_margen.grid(row=15, column=0, padx=24, pady=(12,0), sticky="ew")

        self.lbl_margen = ctk.CTkLabel(self.panel_margen,
                                        text="  Margen: ingresa precios para calcular",
                                        text_color=GRIS, font=("Segoe UI", 11),
                                        anchor="w")
        self.lbl_margen.pack(fill="x", padx=10, pady=8)

        # Vincular cálculo automático
        self.e_compra.bind("<KeyRelease>", lambda e: self._calc_margen())
        self.e_venta.bind("<KeyRelease>",  lambda e: self._calc_margen())

        # Enter en cualquier campo guarda el formulario
        for entry in [self.e_codigo, self.e_nombre, self.e_categoria,
                      self.e_stock, self.e_minimo, self.e_compra, self.e_venta]:
            entry.bind("<Return>", lambda e: self._guardar())

        # Checkbox vender por Kg
        self.por_kg_var = ctk.IntVar(value=d.get("por_kg", 0))
        ctk.CTkCheckBox(self, text="Vender por Kg (fruta, verdura, etc.)",
                        variable=self.por_kg_var,
                        font=("Segoe UI", 12), text_color=TEXTO,
                        fg_color=AZUL, hover_color=AZUL_OSC
                        ).grid(row=14, column=0, padx=24, pady=(8,0), sticky="w")

        ctk.CTkButton(self, text="Guardar", command=self._guardar,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=("Segoe UI", 12, "bold"), height=42, width=300
                      ).grid(row=16, column=0, padx=24, pady=20, sticky="w")

        # Si hay datos, calcular margen inicial
        if d.get("precio") and d.get("precio_compra"):
            self._calc_margen()

    def _calc_margen(self):
        try:
            compra = float(self.e_compra.get().replace(",", ".") or 0)
            venta  = float(self.e_venta.get().replace(",", ".") or 0)
            if compra > 0 and venta > 0:
                margen  = ((venta - compra) / compra) * 100
                ganancia = venta - compra
                if margen >= 20:
                    color = VERDE
                    icono = "✅"
                elif margen >= 5:
                    color = AMARILLO
                    icono = "⚠"
                else:
                    color = ROJO
                    icono = "❌"
                self.lbl_margen.configure(
                    text=f"  {icono}  Margen: {margen:.1f}%  —  Ganancia por unidad: ${ganancia:,.0f}",
                    text_color=color)
            else:
                self.lbl_margen.configure(
                    text="  Margen: ingresa precios para calcular",
                    text_color=GRIS)
        except ValueError:
            pass

    def _guardar(self):
        try:
            codigo    = self.e_codigo.get().strip()
            nombre    = self.e_nombre.get().strip()
            categoria = self.e_categoria.get().strip() or "General"
            stock     = int(self.e_stock.get())
            minimo    = int(self.e_minimo.get())
            compra    = float(self.e_compra.get().replace(",", ".") or 0)
            precio    = float(self.e_venta.get().replace(",", "."))

            if not codigo or not nombre:
                messagebox.showerror("Error", "Código y nombre son obligatorios.")
                return
            if precio <= 0:
                messagebox.showerror("Error", "El precio de venta debe ser mayor a 0.")
                return

            por_kg = self.por_kg_var.get()
            if self.callback:
                self.callback(codigo, nombre, stock, precio, compra, minimo, categoria, por_kg)
            self.destroy()
        except ValueError:
            messagebox.showerror("Error", "Stock, mínimo y precios deben ser numéricos.")


class ModuloInventario(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._build()
        self.cargar_productos()

    def _build(self):
        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=10, height=52,
                                border_width=1, border_color=BORDE)
        toolbar.pack(fill="x", padx=0, pady=(0, 10))
        toolbar.pack_propagate(False)

        ctk.CTkLabel(toolbar, text="📦  Inventario de Productos",
                     font=("Segoe UI", 15, "bold"), text_color=TEXTO
                     ).pack(side="left", padx=16)

        self.busqueda_var = ctk.StringVar()
        self.busqueda_var.trace_add("write", lambda *_: self._buscar())
        busq = ctk.CTkEntry(toolbar, textvariable=self.busqueda_var,
                            placeholder_text="🔍  Buscar producto...",
                            width=220, height=34, fg_color=CAMPO,
                            border_color=AZUL, text_color=TEXTO)
        busq.pack(side="left", padx=12)

        for txt, cmd, color, hover in [
            ("＋  Nuevo",       self.nuevo_producto,       AZUL,     AZUL_OSC),
            ("✏  Editar",      self.editar_producto,      AMARILLO, AMARILLO_OSC),
            ("★  Favorito",    self.toggle_favorito,      VERDE,    VERDE_OSC),
            ("✕  Eliminar",    self.eliminar_producto,    ROJO,     ROJO_OSC),
        ]:
            ctk.CTkButton(toolbar, text=txt, command=cmd,
                          fg_color=color, hover_color=hover,
                          font=("Segoe UI", 11, "bold"),
                          height=34, width=110
                          ).pack(side="right", padx=6)

        # Alerta de stock y leyenda: se reservan su espacio ABAJO antes de
        # empaquetar la tabla (que usa fill+expand y si se empaqueta primero
        # se queda con todo el espacio, dejando estos textos superpuestos).
        self.lbl_alerta = ctk.CTkLabel(self, text="", text_color=AMARILLO,
                                        font=("Segoe UI", 11))
        self.lbl_alerta.pack(side="bottom", pady=(2, 0))

        leyenda = ctk.CTkFrame(self, fg_color="transparent")
        leyenda.pack(side="bottom", fill="x", pady=(4, 0))
        ctk.CTkLabel(leyenda, text="🟠 Stock bajo   🔴 Margen < 10%   ★ Favorito (aparece en Ventas)",
                     text_color=GRIS, font=("Segoe UI", 10)
                     ).pack(side="left", padx=8)

        # Tabla (ocupa el espacio restante)
        self.tabla = TablaProductos(self)
        self.tabla.pack(fill="both", expand=True)

    def cargar_productos(self, texto=""):
        if texto:
            productos = db.buscar_productos(texto)
        else:
            productos = db.obtener_productos()
        self.tabla.cargar(productos)
        alertas = db.obtener_alertas_stock()
        if alertas:
            nombres = ", ".join(a["nombre"] for a in alertas[:4])
            resto = f" y {len(alertas)-4} más" if len(alertas) > 4 else ""
            self.lbl_alerta.configure(
                text=f"⚠  Stock bajo: {nombres}{resto}")
        else:
            self.lbl_alerta.configure(
                text="✓  Todos los productos tienen stock suficiente.")

    def _buscar(self):
        self.cargar_productos(self.busqueda_var.get())

    def nuevo_producto(self):
        def guardar(codigo, nombre, stock, precio, precio_compra, minimo, categoria, por_kg=0):
            ok, msg = db.agregar_producto(codigo, nombre, stock, precio, precio_compra, minimo, categoria, por_kg)
            if ok:
                messagebox.showinfo("Éxito", msg)
                self.cargar_productos()
            else:
                messagebox.showerror("Error", msg)
        FormProducto(self, "Nuevo Producto", callback=guardar)

    def editar_producto(self):
        pid = self.tabla.seleccionado_id()
        if not pid:
            messagebox.showwarning("Aviso", "Selecciona un producto de la tabla.")
            return
        productos = db.obtener_productos()
        datos = next((dict(p) for p in productos if p["id"] == pid), None)
        if not datos:
            return

        def guardar(codigo, nombre, stock, precio, precio_compra, minimo, categoria, por_kg=0):
            ok, msg = db.editar_producto(pid, codigo, nombre, stock, precio, precio_compra, minimo, categoria, por_kg)
            if ok:
                messagebox.showinfo("Éxito", msg)
                self.cargar_productos()
            else:
                messagebox.showerror("Error", msg)
        FormProducto(self, "Editar Producto", datos=datos, callback=guardar)

    def toggle_favorito(self):
        pid = self.tabla.seleccionado_id()
        if not pid:
            messagebox.showwarning("Aviso", "Selecciona un producto de la tabla.")
            return
        productos = db.obtener_productos()
        actual = next((dict(p) for p in productos if p["id"] == pid), None)
        if not actual:
            return
        nuevo_valor = 0 if actual.get("favorito", 0) else 1
        db.marcar_favorito(pid, nuevo_valor)
        self.cargar_productos(self.busqueda_var.get())
        if nuevo_valor:
            messagebox.showinfo("Favorito",
                f"'{actual['nombre']}' se agregó a Favoritos en Ventas.")

    def eliminar_producto(self):
        pid = self.tabla.seleccionado_id()
        if not pid:
            messagebox.showwarning("Aviso", "Selecciona un producto.")
            return
        if messagebox.askyesno("Confirmar", "¿Eliminar este producto?"):
            db.eliminar_producto(pid)
            self.cargar_productos()

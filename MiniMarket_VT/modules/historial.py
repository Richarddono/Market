import customtkinter as ctk
from tkinter import ttk, messagebox, simpledialog
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from modules import database as db
from modules.estilos import (AZUL, AZUL_OSC, VERDE, ROJO, ROJO_OSC, AMARILLO,
                              FONDO, PANEL, CAMPO, TEXTO, GRIS, SELECCION, BORDE)


class ModuloHistorial(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._build()
        self.cargar()

    def _build(self):
        # Header
        header = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=10, height=52,
                               border_width=1, border_color=BORDE)
        header.pack(fill="x", pady=(0,10))
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="Historial de Ventas",
                     font=("Segoe UI", 15, "bold"), text_color=TEXTO
                     ).pack(side="left", padx=16)
        ctk.CTkButton(header, text="Actualizar", command=self.cargar,
                      fg_color=AZUL, font=("Segoe UI", 11, "bold"),
                      height=34, width=100).pack(side="right", padx=6)
        ctk.CTkButton(header, text="Anular venta seleccionada",
                      command=self._anular,
                      fg_color=ROJO, hover_color=ROJO_OSC,
                      font=("Segoe UI", 11, "bold"),
                      height=34, width=190).pack(side="right", padx=6)

        # Tabla
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Hist.Treeview",
            background=CAMPO, foreground=TEXTO,
            rowheight=28, fieldbackground=CAMPO,
            borderwidth=0, font=("Consolas", 10))
        style.configure("Hist.Treeview.Heading",
            background=PANEL, foreground=AZUL,
            font=("Segoe UI", 10, "bold"), relief="flat")
        style.map("Hist.Treeview", background=[("selected", SELECCION)])

        # Nota aclaratoria: se reserva su espacio abajo ANTES de empaquetar
        # el contenedor de la tabla (con fill+expand), para que no quede
        # superpuesta ni cortada por la tabla.
        ctk.CTkLabel(self,
                     text="Las ventas anuladas restauran el stock automaticamente y no se cuentan en los graficos.",
                     text_color=GRIS, font=("Segoe UI", 10)
                     ).pack(side="bottom", pady=(6,0))

        contenedor = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=10,
                                   border_width=1, border_color=BORDE)
        contenedor.pack(fill="both", expand=True)

        cols = ("N.Boleta", "Fecha", "Hora", "Total", "Metodo", "Estado", "Productos")
        self.tree = ttk.Treeview(contenedor, columns=cols, show="headings",
                                  style="Hist.Treeview")
        widths = [80, 90, 70, 90, 80, 80, 320]
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w,
                             anchor="w" if col == "Productos" else "center")

        self.tree.tag_configure("anulada", background="#f2ebea", foreground=GRIS)
        self.tree.tag_configure("normal",  background=CAMPO, foreground=TEXTO)

        sb = ttk.Scrollbar(contenedor, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        sb.pack(side="right", fill="y", padx=(0, 6), pady=6)

    def cargar(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        ventas = db.historial_ventas(200)
        for v in ventas:
            estado = "ANULADA" if v["anulada"] == 1 else "OK"
            tag    = "anulada" if v["anulada"] == 1 else "normal"
            prods  = v["productos"] or ""
            self.tree.insert("", "end",
                values=(f"N.{str(v['id']).zfill(6)}", v["fecha"], v["hora"],
                        f"${v['total']:,.0f}", v["metodo_pago"], estado, prods),
                tags=(tag,), iid=str(v["id"]))

    def _anular(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecciona una venta de la tabla.")
            return
        venta_id = int(sel[0])

        # Verificar si ya está anulada
        vals = self.tree.item(sel[0])["values"]
        if vals[5] == "ANULADA":
            messagebox.showwarning("Aviso", "Esta venta ya fue anulada.")
            return

        # Pedir confirmación y motivo
        motivo = simpledialog.askstring(
            "Motivo de anulacion",
            f"Ingresa el motivo para anular la venta N.{str(venta_id).zfill(6)}:\n"
            "(el stock de los productos sera restaurado)",
            parent=self)

        if motivo is None:
            return  # canceló

        if not motivo.strip():
            motivo = "Sin motivo especificado"

        ok, msg = db.anular_venta(venta_id, motivo.strip())
        if ok:
            messagebox.showinfo("Anulacion exitosa", msg)
            self.cargar()
            # Actualizar graficos de analisis si estan cargados
            self._refrescar_analisis()
        else:
            messagebox.showerror("Error", msg)

    def _refrescar_analisis(self):
        """Actualiza el modulo de analisis si ya esta cargado en la ventana principal."""
        try:
            # Subir por la jerarquía de widgets hasta encontrar el App principal
            widget = self.master
            while widget is not None:
                if hasattr(widget, 'modulos') and 'analisis' in widget.modulos:
                    widget.modulos['analisis'].actualizar_todo()
                    break
                widget = getattr(widget, 'master', None)
        except Exception:
            pass

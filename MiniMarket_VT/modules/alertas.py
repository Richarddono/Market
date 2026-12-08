import customtkinter as ctk
from tkinter import ttk
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from modules import database as db
from modules.exportar import exportar_excel
import subprocess, os
from modules.estilos import (AZUL, ROJO, AMARILLO, VERDE, VERDE_OSC,
                              FONDO, PANEL, PANEL_2, TEXTO, GRIS, SELECCION, BORDE,
                              PELIGRO_BG, PELIGRO_FG, ADVERTENCIA_BG, ADVERTENCIA_FG)


class ModuloAlertas(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._build()
        self.cargar()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=10, height=52,
                               border_width=1, border_color=BORDE)
        header.pack(fill="x", pady=(0,10))
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="⚠  Alertas de Stock Bajo",
                     font=("Segoe UI", 15, "bold"), text_color=AMARILLO
                     ).pack(side="left", padx=16)
        ctk.CTkButton(header, text="Actualizar", command=self.cargar,
                      fg_color=AZUL, font=("Segoe UI", 11, "bold"),
                      height=34, width=110
                      ).pack(side="right", padx=12)
        ctk.CTkButton(header, text="Exportar Excel",
                      command=self._exportar,
                      fg_color=VERDE, hover_color=VERDE_OSC,
                      font=("Segoe UI", 11, "bold"),
                      height=34, width=130
                      ).pack(side="right", padx=6)

        self.lbl_resumen = ctk.CTkLabel(self, text="",
                                         font=("Segoe UI", 13), text_color=TEXTO)
        self.lbl_resumen.pack(pady=(0,8))

        # Tabla
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Alert.Treeview",
            background=PANEL_2, foreground=TEXTO,
            rowheight=30, fieldbackground=PANEL_2,
            borderwidth=0, font=("Consolas", 11))
        style.configure("Alert.Treeview.Heading",
            background=PANEL, foreground=AMARILLO,
            font=("Segoe UI", 10, "bold"), relief="flat")
        style.map("Alert.Treeview", background=[("selected", SELECCION)])

        # Descripción: se empaqueta abajo ANTES del contenedor de la tabla,
        # para que le quede su espacio reservado y la tabla ocupe el resto
        # (si se empaqueta despues, la tabla con fill+expand ya se quedo
        # con todo el espacio y el texto termina superpuesto/cortado).
        ctk.CTkLabel(self, text="🔴 Crítico: stock = 0   🟠 Advertencia: stock ≤ mínimo",
                     text_color=GRIS, font=("Segoe UI", 10)
                     ).pack(side="bottom", pady=(8,0))

        contenedor = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=10,
                                   border_width=1, border_color=BORDE)
        contenedor.pack(fill="both", expand=True)

        cols = ("Código", "Nombre", "Categoría", "Stock actual", "Stock mínimo", "Diferencia")
        self.tree = ttk.Treeview(contenedor, columns=cols, show="headings",
                                  style="Alert.Treeview")
        widths = [110, 220, 110, 110, 110, 100]
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w,
                             anchor="w" if col in ("Nombre","Categoría") else "center")

        self.tree.tag_configure("critico",  background=PELIGRO_BG, foreground=PELIGRO_FG)
        self.tree.tag_configure("advertencia", background=ADVERTENCIA_BG, foreground=ADVERTENCIA_FG)

        sb = ttk.Scrollbar(contenedor, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        sb.pack(side="right", fill="y", padx=(0, 6), pady=6)

    def cargar(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        alertas = db.obtener_alertas_stock()
        if not alertas:
            self.lbl_resumen.configure(
                text="✅  Todos los productos tienen stock suficiente.", text_color=VERDE)
            return

        criticos = [a for a in alertas if a["stock"] == 0]
        self.lbl_resumen.configure(
            text=f"⚠  {len(alertas)} producto(s) con stock bajo"
                 + (f"  —  {len(criticos)} agotado(s)" if criticos else ""),
            text_color=AMARILLO)

        for a in alertas:
            diff = a["stock"] - a["stock_minimo"]
            tag = "critico" if a["stock"] == 0 else "advertencia"
            self.tree.insert("", "end",
                values=(a["codigo"], a["nombre"], a["categoria"],
                        a["stock"], a["stock_minimo"], diff),
                tags=(tag,))

    def _exportar(self):
        from tkinter import messagebox
        ruta, error = exportar_excel(db)
        if error:
            messagebox.showerror("Error", error)
        else:
            messagebox.showinfo("Exportado", f"Archivo generado:\n{ruta}")
            try:
                os.startfile(ruta)
            except Exception:
                subprocess.Popen(["explorer", "/select,", ruta])

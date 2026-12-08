"""
Exportacion a Excel para MiniMarket V&T.
Genera un archivo .xlsx con:
  - Hoja 1: Alertas de stock bajo
  - Hoja 2: Ventas de hoy
  - Hoja 3: Ventas de esta semana
  - Hoja 4: Ventas de este mes
"""

import os
from datetime import datetime

from modules import config as cfg

def exportar_excel(db):
    """
    Genera el archivo Excel con todos los reportes.
    Retorna la ruta del archivo generado.
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import (Font, PatternFill, Alignment,
                                      Border, Side)
        from openpyxl.utils import get_column_letter
    except ImportError:
        return None, "openpyxl no instalado. Ejecuta: pip install openpyxl"

    wb  = Workbook()
    now = datetime.now()
    nombre_negocio = cfg.cargar_config().get("nombre_negocio", "MINIMARKET V&T")

    # Estilos reutilizables
    def estilo_header(cell, color="1a6fb5"):
        cell.font      = Font(bold=True, color="FFFFFF", size=11, name="Arial")
        cell.fill      = PatternFill("solid", fgColor=color)
        cell.alignment = Alignment(horizontal="center", vertical="center")

    def estilo_titulo(cell):
        cell.font      = Font(bold=True, size=13, name="Arial", color="0f1923")
        cell.alignment = Alignment(horizontal="left", vertical="center")

    def estilo_total(cell):
        cell.font      = Font(bold=True, size=11, name="Arial")
        cell.fill      = PatternFill("solid", fgColor="e8f5e9")
        cell.alignment = Alignment(horizontal="right")

    def borde_fino():
        lado = Side(style="thin", color="cccccc")
        return Border(left=lado, right=lado, top=lado, bottom=lado)

    def ancho_col(ws, col, ancho):
        ws.column_dimensions[get_column_letter(col)].width = ancho

    def pesos(valor):
        return f"${valor:,.0f}" if valor else "$0"

    # ── HOJA 1: Alertas de stock ──────────────────────────────────────────────
    ws1 = wb.active
    ws1.title = "Alertas Stock"
    ws1.row_dimensions[1].height = 30

    ws1["A1"] = f"{nombre_negocio} — Alertas de Stock Bajo"
    ws1["A2"] = f"Generado: {now.strftime('%d/%m/%Y %H:%M')}"
    ws1["A1"].font = Font(bold=True, size=14, name="Arial", color="c0392b")
    ws1["A2"].font = Font(size=10, name="Arial", color="888888")

    headers = ["Codigo", "Nombre", "Categoria", "Stock actual", "Stock minimo", "Diferencia", "P.Venta", "Estado"]
    for col, h in enumerate(headers, 1):
        c = ws1.cell(row=4, column=col, value=h)
        estilo_header(c, "c0392b")
        c.border = borde_fino()

    anchos1 = [14, 30, 16, 14, 14, 12, 12, 12]
    for i, a in enumerate(anchos1, 1):
        ancho_col(ws1, i, a)

    alertas = db.obtener_alertas_stock()
    for fila, p in enumerate(alertas, 5):
        diff   = p["stock"] - p["stock_minimo"]
        estado = "AGOTADO" if p["stock"] == 0 else "BAJO"
        datos  = [p["codigo"], p["nombre"], p["categoria"],
                  p["stock"], p["stock_minimo"], diff,
                  pesos(p["precio"]), estado]
        for col, val in enumerate(datos, 1):
            c = ws1.cell(row=fila, column=col, value=val)
            c.font      = Font(name="Arial", size=10)
            c.border    = borde_fino()
            c.alignment = Alignment(horizontal="center" if col != 2 else "left",
                                     vertical="center")
            # Color rojo si agotado, naranja si bajo
            if estado == "AGOTADO":
                c.fill = PatternFill("solid", fgColor="fde8e8")
            else:
                c.fill = PatternFill("solid", fgColor="fff3e0")

    # ── HOJA 2, 3, 4: Ventas por periodo ─────────────────────────────────────
    periodos = [
        ("Hoy",          "dia",    "1a6fb5"),
        ("Esta Semana",  "semana", "1a8c4e"),
        ("Este Mes",     "mes",    "8e44ad"),
    ]

    for nombre_hoja, periodo, color in periodos:
        ws = wb.create_sheet(title=nombre_hoja)
        ws.row_dimensions[1].height = 30

        # Título
        ws["A1"] = f"{nombre_negocio} — Ventas {nombre_hoja}"
        ws["A2"] = f"Generado: {now.strftime('%d/%m/%Y %H:%M')}"
        ws["A1"].font = Font(bold=True, size=14, name="Arial", color=color)
        ws["A2"].font = Font(size=10, name="Arial", color="888888")

        # KPIs de ganancias
        gan   = db.ganancias_por_periodo(periodo)
        ing   = gan["ingresos"]  or 0
        cos   = gan["costos"]    or 0
        ganan = gan["ganancia"]  or 0
        margen = f"{(ganan/ing*100):.1f}%" if ing > 0 else "0%"

        ws["A3"] = "Ingresos:"
        ws["B3"] = pesos(ing)
        ws["C3"] = "Costos:"
        ws["D3"] = pesos(cos)
        ws["E3"] = "Ganancia:"
        ws["F3"] = pesos(ganan)
        ws["G3"] = "Margen:"
        ws["H3"] = margen

        for col in ["A","C","E","G"]:
            ws[f"{col}3"].font = Font(bold=True, size=10, name="Arial", color="555555")
        for col in ["B","D","F","H"]:
            ws[f"{col}3"].font = Font(bold=True, size=11, name="Arial", color=color)

        # Sección Top productos
        ws["A5"] = "TOP PRODUCTOS MAS VENDIDOS"
        ws["A5"].font = Font(bold=True, size=12, name="Arial", color=color)

        headers_top = ["Producto", "Unidades vendidas", "Ingresos", "Ganancia"]
        for col, h in enumerate(headers_top, 1):
            c = ws.cell(row=6, column=col, value=h)
            estilo_header(c, color)
            c.border = borde_fino()

        top = db.productos_mas_vendidos(periodo)
        for fila, r in enumerate(top, 7):
            datos_top = [r["nombre_producto"], r["total_vendido"],
                         pesos(r["ingreso"]), pesos(r["ganancia"] or 0)]
            for col, val in enumerate(datos_top, 1):
                c = ws.cell(row=fila, column=col, value=val)
                c.font      = Font(name="Arial", size=10)
                c.border    = borde_fino()
                c.alignment = Alignment(
                    horizontal="left" if col == 1 else "center",
                    vertical="center")
                if fila % 2 == 0:
                    c.fill = PatternFill("solid", fgColor="f5f5f5")

        # Totales top
        fila_tot = 7 + len(top)
        ws.cell(row=fila_tot, column=1, value="TOTAL").font = Font(bold=True, name="Arial")
        ws.cell(row=fila_tot, column=2,
                value=sum(r["total_vendido"] for r in top)).font = Font(bold=True, name="Arial")
        estilo_total(ws.cell(row=fila_tot, column=3, value=pesos(ing)))
        estilo_total(ws.cell(row=fila_tot, column=4, value=pesos(ganan)))

        # Sección ventas por día (solo semana y mes)
        if periodo != "dia":
            fila_dias = fila_tot + 2
            ws.cell(row=fila_dias, column=1, value="VENTAS POR DIA").font = Font(
                bold=True, size=12, name="Arial", color=color)
            fila_dias += 1
            for col, h in enumerate(["Dia", "Ingresos", "Costos", "Ganancia"], 1):
                c = ws.cell(row=fila_dias, column=col, value=h)
                estilo_header(c, color)
                c.border = borde_fino()

            dias_map = {0:"Domingo",1:"Lunes",2:"Martes",3:"Miercoles",
                        4:"Jueves",5:"Viernes",6:"Sabado"}
            dias_data = db.ganancias_por_dia_semana()
            for fila_d, d in enumerate(dias_data, fila_dias+1):
                row_d = [dias_map.get(int(d["dia"]), d["dia"]),
                         pesos(d["ingresos"]), pesos(d["costos"]), pesos(d["ganancia"])]
                for col, val in enumerate(row_d, 1):
                    c = ws.cell(row=fila_d, column=col, value=val)
                    c.font   = Font(name="Arial", size=10)
                    c.border = borde_fino()
                    c.alignment = Alignment(horizontal="center", vertical="center")

        # Anchos columnas
        for i, a in enumerate([30, 18, 16, 16, 16, 16, 16, 10], 1):
            ancho_col(ws, i, a)

    # Guardar
    carpeta = cfg.ruta_reportes()
    nombre  = f"Reporte_VT_{now.strftime('%Y%m%d_%H%M')}.xlsx"
    ruta    = os.path.join(carpeta, nombre)
    wb.save(ruta)
    return ruta, None

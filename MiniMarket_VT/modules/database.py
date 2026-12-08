import sqlite3
import os

from modules import config as cfg


def _db_path():
    # Se resuelve en cada llamada (no una sola vez al importar) para
    # evitar depender del orden en que se importan los módulos.
    return cfg.ruta_db()


def get_connection():
    conn = sqlite3.connect(_db_path(), timeout=10)
    conn.row_factory = sqlite3.Row
    # WAL: si la app se cierra de golpe (corte de luz, cuelgue, etc.) es
    # mucho más difícil que la base de datos quede corrupta que con el
    # modo por defecto. busy_timeout evita errores de "database is locked".
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn

def inicializar_db():
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE NOT NULL,
            nombre TEXT NOT NULL,
            stock INTEGER DEFAULT 0,
            stock_minimo INTEGER DEFAULT 5,
            precio_compra REAL DEFAULT 0,
            precio REAL NOT NULL,
            categoria TEXT DEFAULT 'General',
            activo INTEGER DEFAULT 1
        )
    """)
    try:
        c.execute("ALTER TABLE productos ADD COLUMN precio_compra REAL DEFAULT 0")
        conn.commit()
    except Exception:
        pass
    try:
        c.execute("ALTER TABLE productos ADD COLUMN por_kg INTEGER DEFAULT 0")
        conn.commit()
    except Exception:
        pass
    try:
        c.execute("ALTER TABLE productos ADD COLUMN favorito INTEGER DEFAULT 0")
        conn.commit()
    except Exception:
        pass

    c.execute("""
        CREATE TABLE IF NOT EXISTS ventas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            total REAL NOT NULL,
            metodo_pago TEXT NOT NULL,
            monto_recibido REAL,
            vuelto REAL,
            anulada INTEGER DEFAULT 0,
            motivo_anulacion TEXT
        )
    """)
    try:
        c.execute("ALTER TABLE ventas ADD COLUMN anulada INTEGER DEFAULT 0")
        conn.commit()
    except Exception:
        pass
    try:
        c.execute("ALTER TABLE ventas ADD COLUMN motivo_anulacion TEXT")
        conn.commit()
    except Exception:
        pass

    c.execute("""
        CREATE TABLE IF NOT EXISTS detalle_venta (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venta_id INTEGER NOT NULL,
            producto_id INTEGER NOT NULL,
            nombre_producto TEXT NOT NULL,
            cantidad INTEGER NOT NULL,
            precio_unitario REAL NOT NULL,
            precio_compra_unitario REAL DEFAULT 0,
            subtotal REAL NOT NULL,
            FOREIGN KEY (venta_id) REFERENCES ventas(id),
            FOREIGN KEY (producto_id) REFERENCES productos(id)
        )
    """)
    try:
        c.execute("ALTER TABLE detalle_venta ADD COLUMN precio_compra_unitario REAL DEFAULT 0")
        conn.commit()
    except Exception:
        pass

    conn.commit()
    conn.close()

# ─── PRODUCTOS ───────────────────────────────────────────────────────────────

def agregar_producto(codigo, nombre, stock, precio, precio_compra=0, stock_minimo=5, categoria="General", por_kg=0):
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO productos (codigo, nombre, stock, precio, precio_compra, stock_minimo, categoria, por_kg)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (codigo, nombre, stock, precio, precio_compra, stock_minimo, categoria, por_kg))
        conn.commit()
        return True, "Producto agregado correctamente."
    except sqlite3.IntegrityError:
        return False, f"El codigo '{codigo}' ya existe."
    finally:
        conn.close()

def editar_producto(producto_id, codigo, nombre, stock, precio, precio_compra, stock_minimo, categoria, por_kg=0):
    conn = get_connection()
    try:
        conn.execute("""
            UPDATE productos SET codigo=?, nombre=?, stock=?, precio=?, precio_compra=?,
            stock_minimo=?, categoria=?, por_kg=? WHERE id=?
        """, (codigo, nombre, stock, precio, precio_compra, stock_minimo, categoria, por_kg, producto_id))
        conn.commit()
        return True, "Producto actualizado."
    except sqlite3.IntegrityError:
        return False, f"El codigo '{codigo}' ya existe en otro producto."
    finally:
        conn.close()

def eliminar_producto(producto_id):
    conn = get_connection()
    conn.execute("UPDATE productos SET activo=0 WHERE id=?", (producto_id,))
    conn.commit()
    conn.close()

def obtener_productos(solo_activos=True):
    conn = get_connection()
    if solo_activos:
        rows = conn.execute("SELECT * FROM productos WHERE activo=1 ORDER BY nombre").fetchall()
    else:
        rows = conn.execute("SELECT * FROM productos ORDER BY nombre").fetchall()
    conn.close()
    return rows

def buscar_por_codigo(codigo):
    conn = get_connection()
    row = conn.execute("SELECT * FROM productos WHERE codigo=? AND activo=1", (codigo,)).fetchone()
    conn.close()
    return row

def buscar_productos(texto):
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM productos WHERE activo=1 AND (nombre LIKE ? OR codigo LIKE ?)
        ORDER BY nombre
    """, (f"%{texto}%", f"%{texto}%")).fetchall()
    conn.close()
    return rows

def obtener_alertas_stock():
    conn = get_connection()
    rows = conn.execute("""
        SELECT * FROM productos WHERE activo=1 AND stock <= stock_minimo ORDER BY stock ASC
    """).fetchall()
    conn.close()
    return rows

def marcar_favorito(producto_id, valor):
    """valor: 1 para marcar como favorito manual, 0 para desmarcar."""
    conn = get_connection()
    conn.execute("UPDATE productos SET favorito=? WHERE id=?", (1 if valor else 0, producto_id))
    conn.commit()
    conn.close()

def obtener_favoritos(limite=8, dias_tendencia=30):
    """Devuelve hasta `limite` productos para la fila de Favoritos de Ventas:
    primero los marcados a mano (favorito=1), y si sobran cupos se completan
    con los más vendidos de los últimos `dias_tendencia` días que no estén
    ya marcados. Cada fila trae origen='manual' u origen='tendencia' para
    poder mostrar el ícono correcto (estrella vs. más vendido)."""
    conn = get_connection()
    manuales = conn.execute("""
        SELECT * FROM productos WHERE activo=1 AND favorito=1 ORDER BY nombre
    """).fetchall()

    resultado = [dict(p, origen="manual") for p in manuales[:limite]]
    ids_usados = {p["id"] for p in resultado}

    if len(resultado) < limite:
        faltan = limite - len(resultado)
        placeholders = ",".join("?" * len(ids_usados)) if ids_usados else None
        filtro_excluir = f"AND p.id NOT IN ({placeholders})" if placeholders else ""
        params = [dias_tendencia] + list(ids_usados) + [faltan]
        tendencia = conn.execute(f"""
            SELECT p.*, SUM(d.cantidad) as total_vendido
            FROM detalle_venta d
            JOIN ventas v ON d.venta_id = v.id
            JOIN productos p ON p.id = d.producto_id
            WHERE v.anulada = 0 AND p.activo = 1
              AND v.fecha >= date('now', '-' || ? || ' days')
              {filtro_excluir}
            GROUP BY p.id
            ORDER BY total_vendido DESC
            LIMIT ?
        """, params).fetchall()
        resultado += [dict(p, origen="tendencia") for p in tendencia]

    conn.close()
    return resultado

def actualizar_stock(producto_id, cantidad_vendida):
    conn = get_connection()
    conn.execute("UPDATE productos SET stock = stock - ? WHERE id=?", (cantidad_vendida, producto_id))
    conn.commit()
    conn.close()

# ─── VENTAS ──────────────────────────────────────────────────────────────────

def registrar_venta(fecha, hora, total, metodo_pago, monto_recibido, vuelto, items):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO ventas (fecha, hora, total, metodo_pago, monto_recibido, vuelto, anulada)
        VALUES (?, ?, ?, ?, ?, ?, 0)
    """, (fecha, hora, total, metodo_pago, monto_recibido, vuelto))
    venta_id = cur.lastrowid

    for item in items:
        cur.execute("""
            INSERT INTO detalle_venta (venta_id, producto_id, nombre_producto, cantidad,
            precio_unitario, precio_compra_unitario, subtotal)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (venta_id, item["id"], item["nombre"], item["cantidad"],
              item["precio"], item.get("precio_compra", 0), item["subtotal"]))
        # Descontar stock
        cur.execute("UPDATE productos SET stock = stock - ? WHERE id=?",
                    (item["cantidad"], item["id"]))

    conn.commit()
    conn.close()
    return venta_id

def anular_venta(venta_id, motivo="Sin motivo"):
    """
    Anula una venta y restaura el stock de todos los productos involucrados.
    No se borra el registro, queda marcado como anulado para el historial.
    """
    conn = get_connection()
    cur  = conn.cursor()

    # Verificar que existe y no está ya anulada
    venta = cur.execute("SELECT * FROM ventas WHERE id=?", (venta_id,)).fetchone()
    if not venta:
        conn.close()
        return False, "Venta no encontrada."
    if venta["anulada"] == 1:
        conn.close()
        return False, "Esta venta ya fue anulada."

    # Restaurar stock de cada producto
    detalles = cur.execute(
        "SELECT * FROM detalle_venta WHERE venta_id=?", (venta_id,)).fetchall()
    for d in detalles:
        cur.execute("UPDATE productos SET stock = stock + ? WHERE id=?",
                    (d["cantidad"], d["producto_id"]))

    # Marcar venta como anulada
    cur.execute("UPDATE ventas SET anulada=1, motivo_anulacion=? WHERE id=?",
                (motivo, venta_id))
    conn.commit()
    conn.close()
    return True, f"Venta N.{str(venta_id).zfill(6)} anulada. Stock restaurado."

# ─── ANÁLISIS ────────────────────────────────────────────────────────────────

def ventas_por_dia_semana():
    conn = get_connection()
    rows = conn.execute("""
        SELECT strftime('%w', fecha) as dia, SUM(total) as total
        FROM ventas
        WHERE fecha >= date('now', '-6 days') AND anulada = 0
        GROUP BY dia ORDER BY dia
    """).fetchall()
    conn.close()
    return rows

def productos_mas_vendidos(periodo="dia"):
    conn = get_connection()
    if periodo == "dia":
        filtro = "WHERE v.fecha = date('now') AND v.anulada = 0"
    elif periodo == "semana":
        filtro = "WHERE v.fecha >= date('now', '-6 days') AND v.anulada = 0"
    elif periodo == "mes":
        filtro = "WHERE strftime('%Y-%m', v.fecha) = strftime('%Y-%m', 'now') AND v.anulada = 0"
    else:
        filtro = "WHERE v.anulada = 0"

    rows = conn.execute(f"""
        SELECT d.nombre_producto, SUM(d.cantidad) as total_vendido,
               SUM(d.subtotal) as ingreso,
               SUM(d.subtotal - d.precio_compra_unitario * d.cantidad) as ganancia
        FROM detalle_venta d
        JOIN ventas v ON d.venta_id = v.id
        {filtro}
        GROUP BY d.nombre_producto
        ORDER BY total_vendido DESC
        LIMIT 10
    """).fetchall()
    conn.close()
    return rows

def resumen_ventas_hoy():
    conn = get_connection()
    row = conn.execute("""
        SELECT COUNT(*) as num_ventas, SUM(total) as total_dia
        FROM ventas WHERE fecha = date('now') AND anulada = 0
    """).fetchone()
    conn.close()
    return row

def ganancias_por_periodo(periodo="dia"):
    conn = get_connection()
    if periodo == "dia":
        filtro = "WHERE v.fecha = date('now') AND v.anulada = 0"
    elif periodo == "semana":
        filtro = "WHERE v.fecha >= date('now', '-6 days') AND v.anulada = 0"
    elif periodo == "mes":
        filtro = "WHERE strftime('%Y-%m', v.fecha) = strftime('%Y-%m', 'now') AND v.anulada = 0"
    else:
        filtro = "WHERE v.anulada = 0"

    row = conn.execute(f"""
        SELECT
            COALESCE(SUM(d.subtotal), 0) as ingresos,
            COALESCE(SUM(d.precio_compra_unitario * d.cantidad), 0) as costos,
            COALESCE(SUM(d.subtotal - d.precio_compra_unitario * d.cantidad), 0) as ganancia
        FROM detalle_venta d
        JOIN ventas v ON d.venta_id = v.id
        {filtro}
    """).fetchone()
    conn.close()
    return row

def ganancias_por_dia_semana():
    conn = get_connection()
    rows = conn.execute("""
        SELECT strftime('%w', v.fecha) as dia,
               SUM(d.subtotal) as ingresos,
               SUM(d.precio_compra_unitario * d.cantidad) as costos,
               SUM(d.subtotal - d.precio_compra_unitario * d.cantidad) as ganancia
        FROM detalle_venta d
        JOIN ventas v ON d.venta_id = v.id
        WHERE v.fecha >= date('now', '-6 days') AND v.anulada = 0
        GROUP BY dia ORDER BY dia
    """).fetchall()
    conn.close()
    return rows

def historial_ventas(limite=100):
    conn = get_connection()
    rows = conn.execute("""
        SELECT v.*, GROUP_CONCAT(d.nombre_producto || ' x' || d.cantidad, ' | ') as productos
        FROM ventas v
        LEFT JOIN detalle_venta d ON v.id = d.venta_id
        GROUP BY v.id ORDER BY v.fecha DESC, v.hora DESC LIMIT ?
    """, (limite,)).fetchall()
    conn.close()
    return rows

def detalle_venta_por_id(venta_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM detalle_venta WHERE venta_id=?", (venta_id,)).fetchall()
    conn.close()
    return rows

# ─── ANÁLISIS POR RANGO DE FECHAS ────────────────────────────────────────────
# A diferencia de las funciones de arriba (que solo entendían "dia", "semana"
# o "mes" relativos a hoy), estas reciben un rango explícito fecha_inicio /
# fecha_fin (strings 'YYYY-MM-DD', ambos inclusive) para poder mirar
# cualquier mes, año o rango elegido desde la pantalla de Análisis.

def resumen_periodo(fecha_inicio, fecha_fin):
    """Totales de un rango: ingresos, costos, ganancia, N° de ventas,
    unidades vendidas y ticket promedio (ingreso / N° de ventas)."""
    conn = get_connection()
    row = conn.execute("""
        SELECT
            COALESCE(SUM(d.subtotal), 0) as ingresos,
            COALESCE(SUM(d.precio_compra_unitario * d.cantidad), 0) as costos,
            COALESCE(SUM(d.subtotal - d.precio_compra_unitario * d.cantidad), 0) as ganancia,
            COALESCE(SUM(d.cantidad), 0) as unidades,
            (SELECT COUNT(*) FROM ventas v2
                WHERE v2.fecha BETWEEN ? AND ? AND v2.anulada = 0) as num_ventas
        FROM detalle_venta d
        JOIN ventas v ON d.venta_id = v.id
        WHERE v.fecha BETWEEN ? AND ? AND v.anulada = 0
    """, (fecha_inicio, fecha_fin, fecha_inicio, fecha_fin)).fetchone()
    conn.close()
    return row

def ventas_por_dia_rango(fecha_inicio, fecha_fin):
    """Serie diaria (una fila por día con ventas) para graficar una tendencia."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT v.fecha as fecha,
               COALESCE(SUM(d.subtotal), 0) as ingresos,
               COALESCE(SUM(d.subtotal - d.precio_compra_unitario * d.cantidad), 0) as ganancia,
               COUNT(DISTINCT v.id) as num_ventas
        FROM ventas v
        JOIN detalle_venta d ON d.venta_id = v.id
        WHERE v.fecha BETWEEN ? AND ? AND v.anulada = 0
        GROUP BY v.fecha ORDER BY v.fecha ASC
    """, (fecha_inicio, fecha_fin)).fetchall()
    conn.close()
    return rows

def ventas_por_dia_semana_rango(fecha_inicio, fecha_fin):
    """Ventas agrupadas por día de la semana (0=domingo..6=sábado) dentro
    del rango — útil para ver qué día de la semana vende más en general,
    no solo en los últimos 7 días."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT strftime('%w', v.fecha) as dia,
               COALESCE(SUM(d.subtotal), 0) as ingresos,
               COALESCE(SUM(d.subtotal - d.precio_compra_unitario * d.cantidad), 0) as ganancia,
               COUNT(DISTINCT v.id) as num_ventas
        FROM ventas v
        JOIN detalle_venta d ON d.venta_id = v.id
        WHERE v.fecha BETWEEN ? AND ? AND v.anulada = 0
        GROUP BY dia ORDER BY dia
    """, (fecha_inicio, fecha_fin)).fetchall()
    conn.close()
    return rows

def ventas_por_hora_rango(fecha_inicio, fecha_fin):
    """Ventas agrupadas por hora del día (0-23) — para saber cuáles son
    las horas de mayor movimiento (dotación de personal, horario de
    reposición, etc.). Asume que 'hora' se guarda como 'HH:MM:SS'."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT CAST(substr(v.hora, 1, 2) AS INTEGER) as hora,
               COALESCE(SUM(d.subtotal), 0) as ingresos,
               COUNT(DISTINCT v.id) as num_ventas
        FROM ventas v
        JOIN detalle_venta d ON d.venta_id = v.id
        WHERE v.fecha BETWEEN ? AND ? AND v.anulada = 0
        GROUP BY hora ORDER BY hora
    """, (fecha_inicio, fecha_fin)).fetchall()
    conn.close()
    return rows

def productos_mas_vendidos_rango(fecha_inicio, fecha_fin, orden="cantidad", limite=10):
    """Top productos dentro de un rango. orden: 'cantidad' (unidades) o
    'ganancia' (rentabilidad) o 'ingreso'."""
    columna = {"cantidad": "total_vendido", "ganancia": "ganancia", "ingreso": "ingreso"}.get(orden, "total_vendido")
    conn = get_connection()
    rows = conn.execute(f"""
        SELECT d.nombre_producto,
               SUM(d.cantidad) as total_vendido,
               SUM(d.subtotal) as ingreso,
               SUM(d.subtotal - d.precio_compra_unitario * d.cantidad) as ganancia
        FROM detalle_venta d
        JOIN ventas v ON d.venta_id = v.id
        WHERE v.fecha BETWEEN ? AND ? AND v.anulada = 0
        GROUP BY d.nombre_producto
        ORDER BY {columna} DESC
        LIMIT ?
    """, (fecha_inicio, fecha_fin, limite)).fetchall()
    conn.close()
    return rows

def productos_sin_movimiento(fecha_inicio, fecha_fin):
    """Productos activos que NO se vendieron ni una vez dentro del rango
    (candidatos a stock muerto / lento). Se listan con su stock actual
    para que el dueño decida si rematarlos o dejar de reponerlos."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT p.id, p.codigo, p.nombre, p.stock, p.precio, p.categoria
        FROM productos p
        WHERE p.activo = 1
          AND p.id NOT IN (
              SELECT d.producto_id
              FROM detalle_venta d
              JOIN ventas v ON d.venta_id = v.id
              WHERE v.fecha BETWEEN ? AND ? AND v.anulada = 0
          )
        ORDER BY p.stock DESC
    """, (fecha_inicio, fecha_fin)).fetchall()
    conn.close()
    return rows

def metodos_pago_rango(fecha_inicio, fecha_fin):
    """Mezcla de medios de pago (efectivo / débito / crédito) dentro del
    rango: cuántas ventas y cuánto dinero por cada uno."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT metodo_pago, COUNT(*) as num_ventas, COALESCE(SUM(total), 0) as total
        FROM ventas
        WHERE fecha BETWEEN ? AND ? AND anulada = 0
        GROUP BY metodo_pago ORDER BY total DESC
    """, (fecha_inicio, fecha_fin)).fetchall()
    conn.close()
    return rows

def ventas_por_categoria_rango(fecha_inicio, fecha_fin):
    """Ingresos y ganancia por categoría de producto dentro del rango."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT COALESCE(p.categoria, 'General') as categoria,
               SUM(d.cantidad) as unidades,
               SUM(d.subtotal) as ingresos,
               SUM(d.subtotal - d.precio_compra_unitario * d.cantidad) as ganancia
        FROM detalle_venta d
        JOIN ventas v ON d.venta_id = v.id
        LEFT JOIN productos p ON p.id = d.producto_id
        WHERE v.fecha BETWEEN ? AND ? AND v.anulada = 0
        GROUP BY categoria ORDER BY ingresos DESC
    """, (fecha_inicio, fecha_fin)).fetchall()
    conn.close()
    return rows

def rango_fechas_disponible():
    """Fecha de la primera y última venta registrada (no anulada), para
    saber qué tan atrás se puede filtrar."""
    conn = get_connection()
    row = conn.execute("""
        SELECT MIN(fecha) as desde, MAX(fecha) as hasta
        FROM ventas WHERE anulada = 0
    """).fetchone()
    conn.close()
    return row

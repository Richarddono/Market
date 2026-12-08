"""
Respaldos automáticos de la base de datos de MiniMarket V&T.

Objetivo: que un fallo de la app, un corte de luz, un disco que falla
o un cierre inesperado nunca signifique perder el inventario o el
historial de ventas. La app hace un respaldo al abrir, cada cierto
tiempo mientras está en uso, y al cerrarse; además se puede pedir uno
manual desde la pantalla de Configuración.
"""

import os
import sqlite3
import shutil
from datetime import datetime

from modules import config as cfg


def _nombre_backup(motivo):
    ahora = datetime.now().strftime("%Y%m%d_%H%M%S")
    motivo = "".join(c for c in motivo if c.isalnum() or c == "_") or "auto"
    return f"minimarket_{ahora}_{motivo}.db"


def crear_backup(motivo="auto"):
    """
    Copia la base de datos activa a la carpeta de respaldos.

    Usa la API de respaldo de SQLite (con .backup()) en vez de copiar
    el archivo directamente, para que el respaldo quede íntegro aunque
    la app esté escribiendo en la base de datos en ese momento.

    Retorna (ruta_del_respaldo, None) si funcionó, o (None, mensaje_de_error).
    """
    origen = cfg.ruta_db()
    if not os.path.exists(origen):
        return None, "Todavía no hay una base de datos para respaldar."

    destino = os.path.join(cfg.ruta_backups(), _nombre_backup(motivo))
    con_origen = None
    con_destino = None
    try:
        con_origen = sqlite3.connect(origen)
        con_destino = sqlite3.connect(destino)
        con_origen.backup(con_destino)
        con_destino.close()
        con_origen.close()
        _rotar_backups()
        return destino, None
    except Exception as e:
        try:
            if con_origen:
                con_origen.close()
            if con_destino:
                con_destino.close()
        except Exception:
            pass
        # Si algo falló a mitad de camino, no dejar un respaldo corrupto.
        if os.path.exists(destino):
            try:
                os.remove(destino)
            except Exception:
                pass
        return None, str(e)


def _rotar_backups(maximo=None):
    """Elimina los respaldos más antiguos, conservando solo los últimos `maximo`."""
    if maximo is None:
        maximo = cfg.cargar_config().get("respaldos_a_conservar", 30)
    archivos = listar_backups()
    for viejo in archivos[maximo:]:
        try:
            os.remove(viejo["ruta"])
        except Exception:
            pass


def listar_backups():
    """Lista los respaldos existentes, del más reciente al más antiguo."""
    carpeta = cfg.ruta_backups()
    items = []
    for nombre in os.listdir(carpeta):
        if nombre.endswith(".db"):
            ruta = os.path.join(carpeta, nombre)
            try:
                stat = os.stat(ruta)
            except OSError:
                continue
            items.append({
                "nombre": nombre,
                "ruta": ruta,
                "fecha": datetime.fromtimestamp(stat.st_mtime),
                "tamano_kb": round(stat.st_size / 1024, 1),
            })
    items.sort(key=lambda x: x["fecha"], reverse=True)
    return items


def verificar_integridad():
    """
    Revisa que el archivo de la base de datos no esté dañado.
    Retorna (True, None) si está sana, o (False, detalle) si no.
    """
    origen = cfg.ruta_db()
    if not os.path.exists(origen):
        return True, None
    try:
        con = sqlite3.connect(origen)
        resultado = con.execute("PRAGMA integrity_check").fetchone()
        con.close()
        if resultado and resultado[0] == "ok":
            return True, None
        return False, str(resultado)
    except Exception as e:
        return False, str(e)


def restaurar_backup(ruta_backup):
    """
    Reemplaza la base de datos activa por un respaldo.
    Antes, guarda la base de datos actual (aunque esté dañada) como un
    respaldo más, para poder deshacer la restauración si fue un error.
    """
    crear_backup(motivo="antes_de_restaurar")
    shutil.copy2(ruta_backup, cfg.ruta_db())


def recuperacion_automatica():
    """
    Se llama al iniciar la app. Si la base de datos está dañada,
    intenta restaurarla automáticamente desde el respaldo más reciente
    sano. Retorna un mensaje para mostrarle al usuario, o None si todo
    estaba bien y no fue necesario hacer nada.
    """
    ok, detalle = verificar_integridad()
    if ok:
        return None

    respaldos = listar_backups()
    for r in respaldos:
        con = None
        try:
            con = sqlite3.connect(r["ruta"])
            chequeo = con.execute("PRAGMA integrity_check").fetchone()
            con.close()
        except Exception:
            if con:
                try:
                    con.close()
                except Exception:
                    pass
            continue
        if chequeo and chequeo[0] == "ok":
            # Guarda la base dañada aparte (no como "backup" normal, para
            # que un administrador pueda revisarla después si quiere).
            danada = cfg.ruta_db() + ".danada_" + datetime.now().strftime("%Y%m%d_%H%M%S")
            try:
                shutil.move(cfg.ruta_db(), danada)
            except Exception:
                pass
            shutil.copy2(r["ruta"], cfg.ruta_db())
            return (
                "Se detectó un problema en la base de datos al abrir la app.\n"
                f"Se restauró automáticamente el respaldo del {r['fecha'].strftime('%d/%m/%Y %H:%M')}.\n"
                "La base de datos dañada se guardó aparte, por si se necesita revisarla."
            )

    return (
        "Se detectó un problema en la base de datos y no se encontró "
        "ningún respaldo sano para restaurar automáticamente.\n"
        "Revisa la carpeta de respaldos en Configuración antes de seguir usando la app."
    )

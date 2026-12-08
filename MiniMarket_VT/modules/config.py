"""
Configuración y rutas de datos de MiniMarket V&T.

Antes, la base de datos y las boletas vivían siempre en la carpeta del
proyecto, y los datos del negocio (nombre, dirección, mensaje de la
boleta) estaban escritos directamente en el código de impresion.py.
Este módulo centraliza ambas cosas:

  1. Dónde viven los datos (base de datos, respaldos, boletas, reportes),
     de forma que funcione tanto corriendo "python main.py" (modo
     desarrollo, como hasta ahora) como empaquetado en un instalador
     que no requiere tener Python instalado.
  2. Los datos configurables del negocio, guardados en config.json,
     editables desde la pantalla de Configuración sin tocar código.
"""

import os
import sys
import json
import shutil

APP_NOMBRE = "MiniMarketVT"

DEFAULTS = {
    "nombre_negocio":   "MINIMARKET V&T",
    "direccion":        "Villa Parque San Martin, Rosa Marin Salas #2168, Rengo",
    "telefono":         "",
    "rut":              "",
    "mensaje_pie":      "Gracias por su compra!\nVuelva pronto!",
    "metodo_cajon":     "impresora",   # impresora | serial | ninguno
    "puerto_serial":    "COM1",
    "respaldo_auto_minutos":   20,
    "respaldos_a_conservar":   30,
    # Atajos de teclado rápido en Ventas: tecla símbolo -> acción (ver
    # ACCIONES_ATAJO más abajo). Se presiona la tecla y LUEGO Enter para
    # confirmar, así nunca se dispara una acción por accidente.
    "atajos": {
        "+": "cobrar_efectivo",
        "'": "abrir_cajon",
        "{": "metodo_debito",
        "}": "metodo_credito",
        "¿": "vaciar_carrito",
    },
}

# Acciones disponibles para asignar a un atajo, y su texto para mostrar en
# el combo de Configuración. "ninguno" deja la tecla sin usar.
ACCIONES_ATAJO = {
    "ninguno":         "(sin asignar)",
    "cobrar_efectivo": "Cobrar (solo si el método es Efectivo)",
    "cobrar":          "Cobrar con el método de pago actual",
    "metodo_efectivo": "Cambiar método de pago a Efectivo",
    "metodo_debito":   "Cambiar método de pago a Débito",
    "metodo_credito":  "Cambiar método de pago a Crédito",
    "abrir_cajon":     "Abrir el cajón de dinero",
    "enfocar_buscar":  "Enfocar el buscador de productos",
    "vaciar_carrito":  "Vaciar el carrito",
}


def _es_ejecutable_empaquetado():
    """True cuando la app corre como .exe generado por PyInstaller."""
    return getattr(sys, "frozen", False)


def carpeta_base():
    """
    Carpeta donde se guardan datos, respaldos, boletas y configuración.

    - Empaquetada (instalada con el instalador): se usa la carpeta de
      datos del usuario (por ejemplo %APPDATA%\\MiniMarketVT en Windows).
      Así funciona sin permisos de administrador y los datos no se
      pierden si se reinstala o actualiza el programa desde Archivos
      de Programa.
    - Como script de Python (modo desarrollo, el uso actual): se
      mantiene la carpeta del proyecto, tal como funcionaba hasta
      ahora, para no mover ni arriesgar los datos que ya existen.
    """
    if _es_ejecutable_empaquetado():
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        carpeta = os.path.join(base, APP_NOMBRE)
    else:
        carpeta = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(carpeta, exist_ok=True)
    return carpeta


def _subcarpeta(nombre):
    p = os.path.join(carpeta_base(), nombre)
    os.makedirs(p, exist_ok=True)
    return p


def ruta_datos():
    return _subcarpeta("data")


def ruta_db():
    return os.path.join(ruta_datos(), "minimarket.db")


def ruta_backups():
    return _subcarpeta("backups")


def ruta_boletas():
    return _subcarpeta("boletas")


def ruta_reportes():
    return _subcarpeta("reportes")


def ruta_config():
    return os.path.join(carpeta_base(), "config.json")


def ruta_recurso(nombre_archivo):
    """
    Ruta a un archivo que viene incluido con la app (por ejemplo el
    logo de la boleta o el ícono), no a datos del usuario. Funciona
    tanto en modo desarrollo como empaquetado con PyInstaller (que
    extrae esos archivos a una carpeta temporal en sys._MEIPASS).
    """
    if _es_ejecutable_empaquetado():
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nombre_archivo)


def cargar_config():
    ruta = ruta_config()
    datos = dict(DEFAULTS)
    if os.path.exists(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                guardado = json.load(f)
            datos.update({k: v for k, v in guardado.items() if k in DEFAULTS})
        except Exception:
            pass
    return datos


def guardar_config(nuevos):
    datos = cargar_config()
    datos.update(nuevos)
    with open(ruta_config(), "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    return datos


def migrar_datos_legados():
    """
    Solo aplica cuando la app corre empaquetada. Si todavía no existe
    una base de datos en la carpeta de datos del usuario, busca una
    carpeta "data/minimarket.db" junto al ejecutable (por ejemplo si
    el usuario copió ahí su base de datos anterior antes de instalar
    la nueva versión) y la copia, para no partir de cero.
    """
    if not _es_ejecutable_empaquetado():
        return None
    if os.path.exists(ruta_db()):
        return None

    candidatos = [
        os.path.join(os.path.dirname(sys.executable), "data", "minimarket.db"),
        os.path.join(os.getcwd(), "data", "minimarket.db"),
    ]
    for candidato in candidatos:
        if os.path.exists(candidato):
            shutil.copy2(candidato, ruta_db())
            return candidato
    return None


def importar_base_datos(ruta_origen):
    """
    Reemplaza la base de datos activa por otra (por ejemplo, una copia
    guardada antes de reinstalar la app, o un respaldo manual).
    Antes de reemplazarla, respalda la que está activa, para poder
    deshacer la importación si fue un error.
    """
    from modules import backup as bk
    bk.crear_backup(motivo="antes_de_importar")
    shutil.copy2(ruta_origen, ruta_db())

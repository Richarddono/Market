"""
Impresion para MiniMarket V&T
Impresora: Bixolon SRP-350III (USB)
Papel: 80mm — 48 caracteres de ancho
El cajon de dinero va conectado a la impresora por RJ11.
"""

import os
import platform
import tempfile
import subprocess
from datetime import datetime

from modules import config as cfg

def _generar_cmd_logo():
    """
    Convierte el logo PNG a comando ESC/POS para impresora termica.
    Retorna bytes del comando o b'' si falla.
    """
    try:
        from PIL import Image
        ruta_logo = cfg.ruta_recurso("logo_boleta.png")
        if not os.path.exists(ruta_logo):
            return b''

        img = Image.open(ruta_logo).convert("1")
        width_px, height_px = img.size
        width_bytes = (width_px + 7) // 8
        pixels = img.load()

        img_data = bytearray()
        for y in range(height_px):
            for x_byte in range(width_bytes):
                byte_val = 0
                for bit in range(8):
                    x = x_byte * 8 + bit
                    if x < width_px and pixels[x, y] == 0:
                        byte_val |= (0x80 >> bit)
                img_data.append(byte_val)

        xL = width_bytes & 0xFF
        xH = (width_bytes >> 8) & 0xFF
        yL = height_px & 0xFF
        yH = (height_px >> 8) & 0xFF

        # Centrar imagen: ESC a 1 = centrar
        cmd_centrar = bytes([0x1B, 0x61, 0x01])
        cmd_imagen  = bytes([0x1D, 0x76, 0x30, 0x00, xL, xH, yL, yH]) + bytes(img_data)
        cmd_reset   = bytes([0x1B, 0x61, 0x00])  # volver a izquierda
        cmd_feed    = bytes([0x0A])               # salto de linea

        return cmd_centrar + cmd_imagen + cmd_feed + cmd_reset
    except Exception as e:
        print(f"[Logo] No se pudo cargar logo: {e}")
        return b''

ANCHO     = 42
CMD_CAJON = bytes([0x1B, 0x70, 0x00, 0x19, 0xFA])   # ESC p — abrir cajon pin 2
CMD_CORTE = bytes([0x1D, 0x56, 0x42, 0x00])           # GS V B 0 — corte parcial Bixolon
CMD_FEED  = bytes([0x1B, 0x64, 0x05])                 # ESC d 5 — avanzar 5 lineas


# ─── GENERADOR DE BOLETA ─────────────────────────────────────────────────────

def generar_boleta(venta_id, fecha, hora, items, total, metodo_pago,
                   monto_recibido, vuelto):

    datos_negocio = cfg.cargar_config()

    sep  = "-" * ANCHO
    sep2 = "=" * ANCHO

    def c(txt):
        return txt.center(ANCHO)

    def fila(nombre, cantidad, subtotal):
        precio_str = f"${subtotal:,.0f}"
        cant_str   = f"x{cantidad} "
        max_nombre = ANCHO - len(cant_str) - len(precio_str) - 1
        nom = nombre[:max_nombre].ljust(max_nombre)
        return f"{nom}{cant_str}{precio_str}"

    lineas = [sep2]
    lineas.append(c(datos_negocio["nombre_negocio"]))
    if datos_negocio.get("rut"):
        lineas.append(c(f"RUT: {datos_negocio['rut']}"))
    lineas.append(c("Boleta de Venta"))
    lineas.append(sep)
    lineas.append(f"N Boleta : {str(venta_id).zfill(6)}")
    lineas.append(f"Fecha    : {fecha}")
    lineas.append(f"Hora     : {hora}")
    lineas.append(sep)
    cab_d = "TOTAL"
    lineas.append(f"{'PRODUCTO':<{ANCHO-len(cab_d)}}{cab_d}")
    lineas.append(sep)

    for item in items:
        lineas.append(fila(item["nombre"], item["cantidad"], item["subtotal"]))

    lineas.append(sep)
    tot_str = f"${total:,.0f}"
    lineas.append(f"{'TOTAL':>{ANCHO - len(tot_str) - 1}} {tot_str}")
    lineas.append(sep)
    lineas.append(f"Forma de pago : {metodo_pago}")
    if metodo_pago.lower() == "efectivo":
        lineas.append(f"Recibido      : ${monto_recibido:,.0f}")
        lineas.append(f"Vuelto        : ${vuelto:,.0f}")
    lineas.append(sep2)
    for linea_pie in datos_negocio.get("mensaje_pie", "").splitlines():
        lineas.append(c(linea_pie))
    if datos_negocio.get("direccion"):
        lineas.append(sep)
        lineas.append(c(datos_negocio["direccion"]))
    if datos_negocio.get("telefono"):
        lineas.append(c(datos_negocio["telefono"]))
    lineas.append(sep2)
    lineas += [""]

    return "\n".join(lineas)


def _guardar_copia(venta_id, fecha, texto):
    carpeta = cfg.ruta_boletas()
    ruta = os.path.join(carpeta, f"boleta_{str(venta_id).zfill(6)}_{fecha}.txt")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)
    return ruta


# ─── FUNCION PRINCIPAL ────────────────────────────────────────────────────────

def imprimir_boleta(venta_id, fecha, hora, items, total, metodo_pago,
                    monto_recibido, vuelto):
    """
    Llama desde un hilo separado. Genera la boleta y la envía a la Bixolon.
    Intenta 3 métodos en orden hasta que uno funcione.
    """
    texto = generar_boleta(venta_id, fecha, hora, items, total,
                           metodo_pago, monto_recibido, vuelto)
    _guardar_copia(venta_id, fecha, texto)

    metodo_cajon = cfg.cargar_config().get("metodo_cajon", "impresora")
    # Solo se incrusta el comando de apertura en la impresora si el
    # cajón está conectado a ella. Si está en "serial" se abre aparte
    # después de imprimir; si está en "ninguno" no se manda ninguna señal.
    cmd_cajon = CMD_CAJON if metodo_cajon == "impresora" else b""
    datos = cmd_cajon + texto.encode("cp850", errors="replace") + CMD_FEED + CMD_CORTE

    if platform.system() == "Windows":
        # Método 1: win32print RAW (mejor para Bixolon con driver instalado)
        impreso = _intentar_win32print(datos)
        # Método 2: escribir directo al puerto USB
        if not impreso:
            impreso = _intentar_usb_directo(datos)
        # Método 3: archivo temporal impreso por Windows
        if not impreso:
            _imprimir_via_archivo(texto)
    else:
        _imprimir_unix(datos, texto)

    if metodo_cajon == "serial":
        abrir_cajon_manual(metodo="serial", puerto=cfg.cargar_config().get("puerto_serial", "COM1"))


# ─── METODO 1: win32print RAW ─────────────────────────────────────────────────

def _intentar_win32print(datos):
    try:
        import win32print
        nombre = win32print.GetDefaultPrinter()
        if not nombre:
            print("[Impresion] No hay impresora predeterminada.")
            return False

        print(f"[Impresion] Enviando a: {nombre}")
        h = win32print.OpenPrinter(nombre)
        try:
            win32print.StartDocPrinter(h, 1, ("Boleta V&T", None, "RAW"))
            win32print.StartPagePrinter(h)
            # Enviar logo primero, luego la boleta
            cmd_logo = _generar_cmd_logo()
            win32print.WritePrinter(h, cmd_logo + datos)
            win32print.EndPagePrinter(h)
            win32print.EndDocPrinter(h)
        finally:
            win32print.ClosePrinter(h)
        print("[Impresion] OK via win32print")
        return True
    except ImportError:
        print("[Impresion] win32print no disponible. Instala: pip install pywin32")
        return False
    except Exception as e:
        print(f"[Impresion] win32print fallo: {e}")
        return False


# ─── METODO 2: USB directo ────────────────────────────────────────────────────

def _intentar_usb_directo(datos):
    """
    Intenta escribir directo al puerto USB de la impresora.
    La Bixolon SRP-350III suele aparecer como USB001 o USB002.
    """
    puertos = ["USB001", "USB002", "USB003", "LPT1", "LPT2"]
    for puerto in puertos:
        try:
            import win32file, win32con
            h = win32file.CreateFile(
                f"\\\\.\\{puerto}",
                win32con.GENERIC_WRITE,
                0, None,
                win32con.OPEN_EXISTING,
                0, None
            )
            win32file.WriteFile(h, _generar_cmd_logo() + datos)
            win32file.CloseHandle(h)
            print(f"[Impresion] OK via {puerto}")
            return True
        except Exception:
            continue
    print("[Impresion] No se encontro puerto USB disponible.")
    return False


# ─── METODO 3: Archivo temporal ───────────────────────────────────────────────

def _imprimir_via_archivo(texto):
    """
    Ultimo recurso: guarda en archivo .txt y lo imprime via notepad /p.
    Sin comando de cajon pero al menos imprime el papel.
    """
    try:
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt",
                                          delete=False, encoding="cp850",
                                          errors="replace")
        tmp.write(texto)
        tmp.close()
        # notepad /p imprime sin abrir ventana
        subprocess.Popen(["notepad", "/p", tmp.name],
                         creationflags=subprocess.CREATE_NO_WINDOW)
        print(f"[Impresion] Enviado via notepad: {tmp.name}")
        print("[Impresion] NOTA: El cajon no se abrira con este metodo.")
        print("[Impresion] Instala pywin32 para soporte completo: pip install pywin32")
    except Exception as e:
        print(f"[Impresion] Error metodo archivo: {e}")


# ─── LINUX / MAC ─────────────────────────────────────────────────────────────

def _imprimir_unix(datos, texto):
    for dev in ["/dev/usb/lp0", "/dev/usb/lp1", "/dev/lp0"]:
        if os.path.exists(dev):
            try:
                with open(dev, "wb") as f:
                    f.write(_generar_cmd_logo() + datos)
                print(f"[Impresion] OK via {dev}")
                return
            except Exception as e:
                print(f"[Impresion] Error en {dev}: {e}")
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8")
    tmp.write(texto)
    tmp.close()
    os.system(f"lp '{tmp.name}'")


# ─── ABRIR CAJON MANUAL ───────────────────────────────────────────────────────

def abrir_cajon_manual(metodo="impresora", puerto="COM1"):
    """Abre el cajon sin imprimir boleta."""
    if metodo == "ninguno":
        print("[Cajon] Configurado como 'ninguno': no se envia ninguna senal.")
        return
    if metodo == "serial":
        try:
            import serial
            with serial.Serial(puerto, baudrate=9600, timeout=1) as s:
                s.write(CMD_CAJON)
            print(f"[Cajon] Abierto por {puerto}")
        except Exception as e:
            print(f"[Cajon] Error via serial ({puerto}): {e}")
        return
    if _intentar_win32print(CMD_CAJON):
        return
    _intentar_usb_directo(CMD_CAJON)

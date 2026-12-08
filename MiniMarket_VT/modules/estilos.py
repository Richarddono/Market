# ─── Estilos compartidos de toda la app ─────────────────────────────────────
# Única fuente de verdad para colores, tipografía y medidas. Antes cada
# módulo definía sus propios colores (y varios los repetían escritos a mano
# como "#111a27" en vez de usar una variable), así que un cambio de paleta
# significaba editar archivo por archivo. Ahora todo se importa desde aquí:
# cambiar el tema de la app es cambiar los valores de este archivo.
#
# Desde la v1.3 el tema es CLARO (paleta "Opción C" que el dueño eligió sobre
# las otras ideas de diseño), pensado para verse amigable y con buen
# contraste en el mesón de venta.

# ── Colores de acento ────────────────────────────────────────────────────
AZUL         = "#2563eb"   # informativo (búsqueda, ítems neutros)
AZUL_OSC     = "#1d4ed8"   # hover de AZUL
VERDE        = "#16a34a"   # acción principal / positivo / marca V&T
VERDE_OSC    = "#128038"   # hover de VERDE
ROJO         = "#dc2626"   # eliminar / crítico / anular
ROJO_OSC     = "#b91c1c"   # hover de ROJO
AMARILLO     = "#d97706"   # advertencia / costos / stock bajo
AMARILLO_OSC = "#b45309"   # hover de AMARILLO

# ── Superficies ───────────────────────────────────────────────────────────
FONDO      = "#f4f1ea"   # fondo general de la ventana (crema)
PANEL      = "#ffffff"   # tarjetas y paneles principales
PANEL_2    = "#f6f3ec"   # paneles anidados: filas, chips, campos de texto
CAMPO      = "#f6f3ec"   # fondo de CTkEntry / CTkComboBox (alias de PANEL_2)
BORDE      = "#c7bda8"   # líneas divisoras / bordes de tarjetas, cuadros y botones
                          # (antes "#e7e2d8": casi invisible; se oscureció para
                          # que las cajas y separadores se noten bien)
SECUNDARIO       = "#f0ece1"   # fondo de botón secundario ("Buscar nombre", etc.)
SECUNDARIO_HOVER = "#e2ddd0"   # hover de SECUNDARIO

# ── Texto ─────────────────────────────────────────────────────────────────
TEXTO   = "#1c2128"   # texto principal, alto contraste sobre superficies claras
TEXTO2  = "#4b5259"   # subtítulos y texto secundario
GRIS    = "#75808f"   # etiquetas terciarias / placeholders

# ── Estados (fondo suave + texto a juego, para filas y chips) ───────────
BUENO_BG        = "#e9f7ee"
BUENO_FG        = VERDE_OSC
ADVERTENCIA_BG  = "#fdf1de"
ADVERTENCIA_FG  = AMARILLO_OSC
PELIGRO_BG      = "#fdeeee"
PELIGRO_FG      = ROJO_OSC
SELECCION       = "#dceee2"   # fondo de fila/elemento seleccionado en tablas

# ── Tipografía ───────────────────────────────────────────────────────────
FUENTE      = "Segoe UI"
FUENTE_MONO = "Consolas"   # para montos y códigos: números siempre alineados

FS_TITULO    = 15   # título de encabezado de módulo
FS_SUBTITULO = 13   # subtítulos de sección
FS_TEXTO     = 12   # texto de cuerpo / filas de tabla
FS_PEQUENO   = 11   # etiquetas, botones secundarios
FS_MINUSCULO = 10   # notas al pie, contadores

# ── Medidas ──────────────────────────────────────────────────────────────
ALTO_HEADER   = 52   # alto estándar de la barra de título de cada módulo
ALTO_BOTON    = 34   # alto estándar de botón de acción
ALTO_BOTON_LG = 40   # alto de botón principal (ej. cobrar, guardar)
RADIO         = 10   # corner_radius estándar de tarjetas/paneles
RADIO_CHICO   = 8    # corner_radius de elementos pequeños (chips, inputs)
PAD           = 16   # padding estándar horizontal dentro de tarjetas
PAD_SEC       = 8    # espacio estándar entre secciones apiladas verticalmente


def encabezado_modulo(master, titulo, ctk):
    """Crea la barra de encabezado estándar (icono/título a la izquierda,
    alto y estilos fijos) que usan todos los módulos. Devuelve el frame para
    que el módulo llamante agregue sus propios botones a la derecha con
    .pack(side="right", ...) sobre el mismo frame."""
    header = ctk.CTkFrame(master, fg_color=PANEL, corner_radius=RADIO, height=ALTO_HEADER,
                           border_width=1, border_color=BORDE)
    header.pack(fill="x", pady=(0, PAD_SEC))
    header.pack_propagate(False)
    ctk.CTkLabel(header, text=titulo, font=(FUENTE, FS_TITULO, "bold"),
                 text_color=TEXTO).pack(side="left", padx=PAD)
    return header

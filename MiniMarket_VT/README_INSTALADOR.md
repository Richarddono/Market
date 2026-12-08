# Cómo generar un instalador que no necesita Python

Hoy, para usar MiniMarket V&T en un computador hay que instalar Python
y las librerías a mano (`instalar.bat`). Esta carpeta trae todo lo
necesario para convertir la app en un instalador normal de Windows
(`MiniMarketVT_Setup.exe`, tipo "siguiente, siguiente, instalar") que
cualquier computador puede usar sin tener Python.

**Importante:** generar ese instalador requiere una máquina Windows
en algún momento (para compilar el .exe de Windows) — no se puede
producir un .exe de Windows desde Linux/Mac de forma confiable. Hay
dos caminos, elige el que te acomode:

## Opción A: generarlo en un Windows que tengas a mano

Solo se hace una vez (o cada vez que se actualice la app), no cada vez
que alguien quiera usarla.

1. En un computador con Windows, instala Python 3.10 o superior desde
   [python.org](https://www.python.org/downloads/) (marca la casilla
   "Add Python to PATH" durante la instalación).
2. Instala [Inno Setup](https://jrsoftware.org/isdl.php) (gratis) —
   es lo que arma el instalador final.
3. Copia toda esta carpeta (`MiniMarket_VT`) a ese computador.
4. Haz doble clic en **`build_installer.bat`**.
5. Cuando termine, el instalador queda en `salida\MiniMarketVT_Setup.exe`.

Ese archivo `MiniMarketVT_Setup.exe` es el que se copia (pendrive,
WhatsApp, lo que sea) y se instala en cualquier otro computador con
Windows — ese computador **no** necesita tener Python.

## Opción B: generarlo en la nube, sin usar un Windows propio

Este proyecto incluye `.github/workflows/build-installer.yml`, que le
pide a GitHub que compile el instalador por ti:

1. Sube esta carpeta a un repositorio de GitHub (puede ser privado).
2. Ve a la pestaña **Actions** del repositorio y corre el workflow
   "Generar instalador de Windows" (o crea una etiqueta de versión,
   por ejemplo `v1.1.0`, y se dispara solo).
3. Cuando termine (unos 3-5 minutos), descarga `MiniMarketVT_Setup.exe`
   desde la sección **Artifacts** de esa ejecución.

Esto no cuesta nada para repositorios normales de GitHub y no
necesitas tener Windows en ningún computador propio.

## Si ya tienes datos cargados (inventario, ventas)

La primera vez que instales la nueva versión empaquetada en un
computador que ya venía usando la versión anterior (la que corría con
`python main.py`), los datos **no se copian solos** de una carpeta a
otra distinta — hay que llevarlos a mano una sola vez:

1. Abre la pantalla **Configuración → Base de datos** en la versión
   nueva y anota la carpeta de datos que muestra (algo como
   `C:\Users\TuUsuario\AppData\Roaming\MiniMarketVT\data`).
2. En Configuración, usa el botón **"Importar base de datos..."** y
   selecciona el archivo `data\minimarket.db` de tu instalación
   anterior.
3. Listo — la app queda con tu inventario y tu historial de ventas de
   siempre. La versión anterior de la base de datos queda respaldada
   automáticamente antes de importar, por si algo sale mal.

## Qué pasa con los datos después de instalado

A partir de esta versión, la base de datos, las boletas y los
respaldos **no** viven dentro de la carpeta del programa (eso evita
problemas de permisos de "Archivos de programa" y que se pierdan al
reinstalar o actualizar). Viven en la carpeta de datos del usuario de
Windows, algo como:

```
C:\Users\<usuario>\AppData\Roaming\MiniMarketVT\
├── data\minimarket.db
├── backups\        (respaldos automáticos y manuales)
├── boletas\        (copia de cada boleta impresa)
├── reportes\       (los Excel que genera "Exportar Excel")
└── config.json     (nombre del negocio, dirección, cajón, etc.)
```

Todo esto también se ve y se administra desde la pantalla
**Configuración** dentro de la propia app.

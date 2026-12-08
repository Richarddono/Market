# MiniMarket V&T — Sistema de Gestión

Sistema completo de punto de venta para minimarket, desarrollado en Python.

## Novedades de la versión 1.2

- **Análisis rediseñado por completo**, ahora en pestañas: Resumen,
  Tendencia y horarios, Productos, Categorías y pagos, y Stock sin
  movimiento. Incluye un **filtro de fechas real**: hoy, ayer, esta
  semana, semana pasada, este/el mes pasado, este año, un mes y año
  específicos (ej. "enero 2026"), o un rango de fechas a mano. Cada
  pestaña se recalcula al vuelo para el rango elegido, y el Resumen
  se compara automáticamente contra el período anterior equivalente.
- **Paleta de colores unificada** en toda la app (antes el menú
  principal, Alertas y Análisis usaban un gris oscuro distinto al
  azul-marino de Ventas/Inventario/Historial/Config — ahora todos
  los módulos comparten los mismos colores y tamaños desde
  `modules/estilos.py`, un solo lugar para todo el estilo visual).

## Novedades de la versión 1.1

- **Respaldos automáticos** de la base de datos (al abrir, cada rato
  mientras se usa, y al cerrar), con recuperación automática si algo
  se corrompe. Todo administrable desde la pantalla **Configuración**.
- **Pantalla de Configuración**: datos del negocio para la boleta
  (antes estaban escritos directamente en el código), método del
  cajón de dinero, respaldar/restaurar/importar/exportar la base de
  datos.
- **Validación de stock** al agregar productos al carrito: avisa y
  pide confirmación antes de dejar el stock en negativo.
- **Instalador para Windows** que no requiere tener Python instalado
  en el computador que use la app — ver `README_INSTALADOR.md`.
- Dependencias corregidas en `instalar.bat` / `requirements.txt`
  (antes faltaban `openpyxl` y `Pillow`, y sobraba `pandas`, que no
  se usa en ningún módulo).

---

## Estructura del proyecto

```
MiniMarket_VT/
├── main.py                  ← Archivo principal (ejecutar este)
├── LEEME.md                 ← Este archivo
├── README_INSTALADOR.md     ← Cómo generar el instalador de Windows
├── requirements.txt         ← Dependencias reales del proyecto
├── instalar.bat             ← Instalador de dependencias (Windows)
├── main.spec                ← Receta de PyInstaller
├── installer.iss            ← Receta de Inno Setup (instalador final)
├── build_installer.bat      ← Genera el instalador con un doble clic
├── modules/
│   ├── config.py            ← Rutas de datos y configuración del negocio
│   ├── backup.py            ← Respaldos automáticos y recuperación
│   ├── configuracion.py     ← Pantalla de Configuración
│   ├── database.py          ← Toda la lógica de base de datos
│   ├── estilos.py           ← Colores, fuentes y medidas compartidas
│   ├── inventario.py        ← Módulo de inventario
│   ├── ventas.py             ← Módulo de ventas y cobro
│   ├── analisis.py          ← Análisis por pestañas, con filtro de fechas
│   ├── alertas.py           ← Alertas de stock bajo
│   ├── historial.py         ← Historial de ventas y anulaciones
│   ├── exportar.py          ← Exportación a Excel
│   └── impresion.py         ← Impresión de boletas y cajón
```

Dónde viven los datos (base de datos, boletas, respaldos, reportes,
config.json) depende de si la app corre como script de Python (la
carpeta del proyecto, igual que antes) o instalada con el instalador
(la carpeta de datos del usuario de Windows) — el detalle está en
`README_INSTALADOR.md` y se puede ver en cualquier momento desde
**Configuración → Base de datos** dentro de la app.

---

## Requisitos

- Python 3.10 o superior (solo si se corre como script; el
  instalador de Windows no lo necesita)
- Windows 10/11 recomendado

---

## Instalación rápida (Windows, modo desarrollo)

1. Haz doble clic en **instalar.bat** para instalar las dependencias.
2. Luego corre la aplicación con:

```
python main.py
```

O abre la carpeta en VS Code y presiona **F5**.

Para generar un instalador que no requiere Python en el computador
final, ver **README_INSTALADOR.md**.

---

## Instalación manual

```bash
pip install -r requirements.txt
```

---

## Funcionalidades

### 🛒 Gestor de Ventas
- Lector de código de barras (funciona como teclado)
- Carrito con múltiples productos
- Aviso y confirmación si se vende más de lo que hay en stock
- Pago en Efectivo (calcula vuelto), Débito o Crédito
- Impresión de boleta en impresora predeterminada
- Señal de apertura al cajón de dinero, según lo configurado

### 📦 Inventario
- Agregar, editar y eliminar productos
- Búsqueda en tiempo real
- Alertas visuales de stock bajo

### ⚠ Alertas de Stock
- Lista de productos bajo el mínimo configurado
- Distinción entre "crítico" (stock = 0) y "advertencia"

### 📊 Análisis de Ventas (rediseñado en 1.2)
- Filtro de fechas real: hoy, ayer, esta semana, semana pasada, este
  mes, mes pasado, este año, un mes/año específico o un rango a mano
- **Resumen**: ingresos, costos, ganancia, margen, N° de ventas,
  unidades, ticket promedio, producto más vendido — y comparación
  automática contra el período anterior equivalente
- **Tendencia y horarios**: evolución diaria de ingresos/ganancia,
  qué día de la semana vende más, y a qué hora hay más movimiento
- **Productos**: top 10 por unidades, ganancia o ingreso
- **Categorías y pagos**: ingresos por categoría y mezcla de medios
  de pago (efectivo/débito/crédito)
- **Stock sin movimiento**: productos activos que no se vendieron
  ni una vez en el período elegido (candidatos a stock muerto)

### ⚙ Configuración (nuevo en 1.1)
- Datos del negocio que aparecen en la boleta (nombre, dirección,
  teléfono, RUT, mensaje al pie)
- Método del cajón de dinero: impresora, serial o ninguno
- Respaldar ahora, ver respaldos existentes, restaurar uno
- Importar o exportar la base de datos completa

---

## Configuración del cajón de dinero

Se configura desde la pantalla **Configuración** dentro de la app (ya
no hace falta editar código):
- **impresora**: cajón conectado a la impresora (RJ11), se abre solo al imprimir la boleta
- **serial**: cajón por puerto serial (COM1, COM2, etc.)
- **ninguno**: sin cajón conectado

---

## Datos de prueba

Al iniciar por primera vez puedes agregar productos manualmente desde
la sección Inventario, o ejecutar en una terminal Python:

```python
from modules.database import agregar_producto, inicializar_db
inicializar_db()
agregar_producto("7891234560001", "Coca Cola 1.5L",  24, 1490, stock_minimo=6, categoria="Bebestibles")
agregar_producto("7891234560002", "Pan de molde",    15, 1890, stock_minimo=5, categoria="Panadería")
agregar_producto("7891234560003", "Leche Entera 1L", 30, 990,  stock_minimo=10, categoria="Lácteos")
agregar_producto("7891234560004", "Aceite Vegetal",   8, 2490, stock_minimo=4, categoria="Despensa")
agregar_producto("7891234560005", "Arroz 1kg",        3, 990,  stock_minimo=8, categoria="Despensa")
print("Productos cargados.")
```

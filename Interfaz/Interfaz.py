from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout,
    QFrame, QTextEdit
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon, QPixmap
import sys

from math import sqrt, ceil
from typing import Tuple, Union

from graficos import MplCanvas

import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QFrame, QPushButton, QLabel, QSizePolicy
)
from PyQt6.QtCore import Qt
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg as FigureCanvas,
    NavigationToolbar2QT as NavigationToolbar
)

import pandas as pd

#Parametros
#CONMSUMO_HOGAR = 10 #kWh/día ref: https://energia.gob.cl/noticias/arica-y-parinacota/nuevo-ajuste-en-los-precios-de-la-electricidad-domiciliaria
# # COSTE_KWp_SOLAR_sobre_50k = 980 #USD/kWp   https://www.solarreviews.com/blog/what-is-a-solar-farm-do-i-need-one
# # COSTE_KWp_SOLAR_sub_50k = 700 #USD/Kwp https://avisodato.cl/energia-solar-chile-2025-instalacion-costos-y-beneficios/

# COSTE_KWp_SOLAR_sobre_50k = 1900 #USD/kWp   https://www.pretapower.com/photovoltaic-panels-price-guide-2025-residential-and-commercial-costs/
# COSTE_KWp_SOLAR_sub_50k = 2400 #USD/Kwp 

# KW_M2_SOLAR = 0.22 #kW/m2 https://www.solaryled.cl/producto/panel-solar-osda-585w-bifacial-certificado-sec/ 
# #considerando irradiacion de 1000W/m2

# COSTE_KW_PEMFC = 3200 #USD/kW  https://pdf.sciencedirectassets.com/282793/1-s2.0-S2213138825X00035/1-s2.0-S2213138825000608/main.pd
# #https://www.hitachienergy.com/news-and-events/features/2025/07/hitachi-and-air-products-pioneer-zero-emission-construction-site-in-the-netherlands

 
# COSTE_BESS_sub_50k = 430 #USD/kWh https://www.gslenergybattery.com/es/the-real-cost-of-commercial-battery-energy-storage-in-2025-what-you-need-to-know
# COSTE_BESS_sobre_50k = 270 #USD/kWh

# RELACION_PROMEDIO_PEAK = 0.5

Percent_Computing = 0.4
Percent_Mec = 0.4
Percent_cooling = 0.2 



# --- Constantes / supuestos ---
CONSUMO_HOGAR = 10.0  # kWh/día por hogar 
COSTE_KWp_SOLAR_sobre_50k = 1900.0  # USD/kWp
COSTE_KWp_SOLAR_sub_50k   = 2400.0  # USD/kWp
KW_M2_SOLAR = 0.2265  # kW por m2 (a 1000 W/m2)
COSTE_KW_PEMFC = 3200.0  # USD/kW 
COSTE_BESS_sub_50k = 430.0  # USD/kWh
COSTE_BESS_sobre_50k = 270.0  # USD/kWh

# Supuesto panel típico (para contar unidades): panel ~585 W (0.585 kW)
SUN_HOURS_BASE = 5.0     
PANEL_POWER_KW = 0.585  # kW por panel 
PANEL_AREA_M2 = 2.58               
MODULE_EFFICIENCY = 0.2265           
KW_M2_SOLAR = MODULE_EFFICIENCY     # kW/m2 a 1000 W/m2 -> ~0.17 kW/m2

# BESS/PEMFC parámetros por defecto
DEFAULT_AUTONOMIA_DIAS = 0.7        # días de autonomía para BESS
DEFAULT_DoD = 0.8                   # profundidad de descarga usable
DEFAULT_BESS_EFF = 0.9              # eficiencia round-trip
RELACION_PROMEDIO_PEAK = 0.4        # fracción típica pico/medio (solo referencia)



def determinar_consumo(n: int, D: float, cryo: Union[int, bool]) -> float:
    """
    Calcula el consumo (kW) según número de antenas n, diámetro D (m) y cryo (1/0 o True/False).
    - Si n > 1: usa la regresión de array sobre diámetro equivalente D_eq = sqrt(n) * D.
    - Si n = 1: usa la regresión de antena única sobre D.

    Regresiones:
      Antena única:
        with cryo:    y = 3.179 * D - 20.55
        without cryo: y = 1.605 * D  - 3.912
      Array:
        with cryo:    y = 12.8  * D_eq + 621.6
        without cryo: y = 0.1917 * D_eq ** 1.748

    Devuelve un float >= 0.0 (kW).
    """

    # Normalizar cryo a bool
    is_cryo = bool(int(cryo)) if not isinstance(cryo, bool) else cryo

    # Parámetros de regresión
    # Antena única:
    A_CRYO = 3.179
    B_CRYO = -20.55
    A_NO_CRYO = 1.605
    B_NO_CRYO = -3.912

    # Array:
    A_LIN_CRYO = 12.8
    B_LIN_CRYO = 621.6
    K_NO_CRYO = 0.1917
    N_NO_CRYO = 1.748

    # Validaciones simples
    if D <= 0 or n <= 0:
        raise ValueError("D debe ser > 0 y n debe ser >= 0")

    if n > 1:
        # diámetro equivalente: área total = n * área_single => D_eq = sqrt(n) * D
        D_eq = sqrt(n) * D

        if is_cryo:
            consumo = A_LIN_CRYO * D_eq + B_LIN_CRYO
        else:
            consumo = K_NO_CRYO * (D_eq ** N_NO_CRYO)
    else:
        # antena única
        if is_cryo:
            consumo = A_CRYO * D + B_CRYO
        else:
            consumo = A_NO_CRYO * D + B_NO_CRYO

    
    return float(max(consumo, 0.0))






def determinar_presupuesto(
    potencia_kW: float,
    factor_generacion: float = 3.0,
    eficiencia_sistema: float = 0.90,   # pérdidas inversor/cables (0..1)
    PR: float = 0.78,                   # performance ratio (soiling, temp, mismatch)
    location: int = 1,
    radiation: float = 1000.0,
    autonomia_bess_dias: float = DEFAULT_AUTONOMIA_DIAS,
    DoD: float = DEFAULT_DoD,
    bess_eff: float = DEFAULT_BESS_EFF
) -> Tuple[float, float, float, int, float, float, float, float, float, float, float]:
    """
    Devuelve:
    (consumo_diario_kWh, required_daily_gen_kWh, required_kWp_req,
     cantidad_paneles, m2_paneles, coste_paneles_USD,
     Kwh_solar_producidos_efectivos, coste_bess_USD,
     Kwh_BESS, KW_PEMFC, coste_pemfc_USD)
    """
    if potencia_kW <= 0:
        raise ValueError("potencia_kW debe ser > 0")
    if location not in (1, 2):
        raise ValueError("location debe ser 1 o 2")
    if radiation <= 0:
        raise ValueError("radiation debe ser > 0")

    consumo_diario_kWh = potencia_kW * 24.0
    required_daily_gen_kWh = factor_generacion * consumo_diario_kWh

    # horas sol pico escaladas
    sun_hours = SUN_HOURS_BASE * (radiation / 1000.0)
    sun_hours = max(sun_hours, 0.1)

    # capacidad PV requerida (antes de redondear)
    energia_por_kWp_diaria = sun_hours * PR * eficiencia_sistema  # kWh/kWp/día
    if energia_por_kWp_diaria <= 0:
        raise ValueError("parámetros sun_hours/PR/eficiencia producen energía por kWp <= 0")
    required_kWp_req = required_daily_gen_kWh / energia_por_kWp_diaria

    # número de paneles y capacidad real instalada (después de ceil)
    cantidad_paneles = int(ceil(required_kWp_req / PANEL_POWER_KW))
    actual_kWp = cantidad_paneles * PANEL_POWER_KW
    m2_paneles = cantidad_paneles * PANEL_AREA_M2

    # generación efectiva con la capacidad real instalada
    Kwh_solar_producidos_efectivos = actual_kWp * energia_por_kWp_diaria

    # costes PV sobre capacidad real
    coste_unitario_pv = COSTE_KWp_SOLAR_sobre_50k if actual_kWp > 50 else COSTE_KWp_SOLAR_sub_50k
    coste_paneles = actual_kWp * coste_unitario_pv

    # BESS dimensionamiento (autonomía explícita)
    Kwh_BESS_required = consumo_diario_kWh * autonomia_bess_dias
    # energía útil por kWh instalada = DoD * bess_eff
    if DoD * bess_eff <= 0:
        raise ValueError("DoD * bess_eff debe ser > 0")
    Kwh_BESS = Kwh_BESS_required / (DoD * bess_eff)
    cost_rate_bess = COSTE_BESS_sobre_50k if Kwh_BESS > 50 else COSTE_BESS_sub_50k
    coste_bess = Kwh_BESS * cost_rate_bess


    KW_PEMFC = potencia_kW * 1.5  if location == 1 else 0.0
    coste_pemfc = KW_PEMFC * COSTE_KW_PEMFC

    return (
        consumo_diario_kWh,
        required_daily_gen_kWh,
        required_kWp_req,
        cantidad_paneles,
        m2_paneles,
        coste_paneles,
        Kwh_solar_producidos_efectivos,
        coste_bess,
        Kwh_BESS,
        KW_PEMFC,
        coste_pemfc
    )



def fila_icono(layout, ruta_icono, texto):
    hbox = QHBoxLayout()

    icono = QLabel()
    pix = QPixmap(ruta_icono).scaled(48, 48)
    icono.setPixmap(pix)

    lbl = QLabel(texto)
    lbl.setStyleSheet("font-size: 13px;")

    hbox.addWidget(icono)
    hbox.addWidget(lbl)
    hbox.addStretch()

    layout.addLayout(hbox)






class MainWindow(QWidget):
    def __init__(self, n: int, D: float, cryo: Union[int, bool], eficiency: float = 0.93, location:int = 1, radiation = 1000):
        super().__init__()

        potencia_kW = determinar_consumo(n, D, cryo)
        res = determinar_presupuesto(potencia_kW,
                             factor_generacion = 3,
                             eficiencia_sistema = eficiency,
                             location = location,
                             radiation = radiation)
        
        (        consumo_diario_kWh,
        required_daily_gen_kWh,
        required_kWp_req,
        cantidad_paneles,
        m2_paneles,
        coste_paneles,
        Kwh_solar_producidos_efectivos,
        coste_bess,
        Kwh_BESS,
        KW_PEMFC,
        coste_pemfc) = res



        self.setWindowTitle("Reporte Consumo Antena/Array")
        self.resize(1200, 900)
        self.setWindowIcon(QIcon("Iconos/antena.png"))
        self.setStyleSheet("""
            QWidget {
                background-color: white;
                color: #000000;
                font-size: 18px;
            }

            QFrame {
                border: none;                  
                background-color: transparent;
            }

            QFrame#bigbox {
                border: 2px solid #444444;         
                background-color: white;        
                border-radius: 4px;               
            }

            QLabel {
                background-color: transparent;
                color: #000000;
            }
        """)
        

        # ----------------------------
        # Layout principal vertical
        # ----------------------------
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # -------------------------------------------------------
        # 1) Encabezado superior
        # -------------------------------------------------------
        header_frame = QFrame()
        header_frame.setObjectName("bigbox")
        header_frame.setFrameShape(QFrame.Shape.Box)
        header_frame.setFixedHeight(50)   # ALTO FIJO


        header_layout = QVBoxLayout(header_frame)
        header_layout.setContentsMargins(10, 10, 10, 10)

        if n > 1:
            if cryo:
                titulo = f"Reporte de consumo y generación para array de {n} elementos de diámetro {D}m con cryo cooling"
            else:
                titulo = f"Reporte de consumo y generación para array de {n} elementos de diámetro {D}m sin cryo cooling"
        else:
            if cryo:
                titulo = f"Reporte de consumo y generación para una antena  de diámetro {D}m con cryo cooling"
            else:
                titulo = f"Reporte de consumo y generación para una antena de diámetro {D}m sin cryo cooling"



        # Titulo
        header_label = QLabel(titulo)
        header_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_label.setWordWrap(True)
        header_label.setMaximumHeight(50)  

        header_layout.addWidget(header_label)

        main_layout.addWidget(header_frame)
        # -------------------------------------------------------
        # 2) Zona central con dos columnas (izquierda + derecha)
        # -------------------------------------------------------
        center_layout = QHBoxLayout()
        center_layout.setSpacing(5)

        # --------------------------
        # 2A) Columna izquierda
        # --------------------------
        left_col = QVBoxLayout()
        left_col.setSpacing(5)

        # Caja superior izquierda (gráfico 1)
        grafico1_frame = QFrame()
        grafico1_frame.setObjectName("bigbox")
        grafico1_frame.setFrameShape(QFrame.Shape.Box)
        grafico1_frame.setMinimumHeight(260)

        grafico1_layout = QVBoxLayout()
        grafico1_layout.setContentsMargins(0, 0, 0, 0)   # quitar margenes
        grafico1_layout.setSpacing(0)
        grafico1_frame.setLayout(grafico1_layout)

        # Crear canvas (después de instanciar MplCanvas)
        self.grafico_pot = MplCanvas(parent=grafico1_frame, width=8, height=6, dpi=100)

        # Forzar política expansiva para que tome el espacio disponible
        self.grafico_pot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.grafico_pot.updateGeometry()

        # Añadir al layout con stretch (el stretch hace que el canvas "estire")
        grafico1_layout.addWidget(self.grafico_pot, stretch=1)

        # Después de generar el plot, aplicar tight_layout y dibujar
        self.grafico_pot.plot_consumo(P=potencia_kW, Percent_Computing=0.4, Percent_Mec=0.4, Percent_cooling=0.2)
        try:
            self.grafico_pot.figure.tight_layout()
        except Exception:
            pass
        self.grafico_pot.draw_idle()


        # Caja inferior izquierda (gráfico 2)
        grafico2_frame = QFrame()
        grafico2_frame.setObjectName("bigbox")
        grafico2_frame.setFrameShape(QFrame.Shape.Box)
        grafico2_frame.setMinimumHeight(260)

        grafico2_layout = QVBoxLayout()
        grafico2_layout.setContentsMargins(0, 0, 0, 0)
        grafico2_layout.setSpacing(0)
        grafico2_frame.setLayout(grafico2_layout)

        self.grafico_predicion = MplCanvas(parent=grafico2_frame, width=8, height=6, dpi=100)
        self.grafico_predicion.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.grafico_predicion.updateGeometry()
        grafico2_layout.addWidget(self.grafico_predicion, stretch=1)

        diametro_estimado = sqrt(n) * D

        # Plot
        if n == 1:
            self.grafico_predicion.plot_consumption_vs_diameter(Diametro_estimado = D, Refrigeracion_estimado = cryo)
        else:
            self.grafico_predicion.plot_array_consumption_vs_equivalent_diameter(Diametro_estimado = diametro_estimado, Refrigeracion_estimado = cryo)

        try:
            self.grafico_predicion.figure.tight_layout()
        except Exception:
            pass
        self.grafico_predicion.draw_idle()
        left_col.addWidget(grafico1_frame)
        left_col.addWidget(grafico2_frame)

        # --------------------------
        # 2B) Columna derecha
        # --------------------------
        right_col = QVBoxLayout()
        right_col.setSpacing(5)

        # Caja superior derecha (símbolos + textos)
        alternativas_frame = QFrame()
        alternativas_frame.setObjectName("bigbox")
        alternativas_frame.setFrameShape(QFrame.Shape.Box)
        alternativas_frame.setMinimumHeight(260)

        alternativas_label = QLabel("Alternativas de generación y equivalencias a consumos normales domiciliarios")
        alternativas_label.setWordWrap(True)
        alternativas_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        r1 = QVBoxLayout(alternativas_frame)
        r1.addWidget(alternativas_label)
        
        hogares = ceil(consumo_diario_kWh/CONSUMO_HOGAR)

        if location == 1:

            fila_icono(r1, "Iconos/paner_solar.jpg", f"x {cantidad_paneles} paneles fotovoltaicos")
            fila_icono(r1, "Iconos/paner_solar.jpg", f"x {required_kWp_req:.2f} kWp ")
            fila_icono(r1, "Iconos/bateria.png", f"{Kwh_BESS:.2f} kWh almacenamiento")
            fila_icono(r1, "Iconos/hydrogen.jpg", f"{KW_PEMFC:.2f} kW como alternativa de generación")
            fila_icono(r1, "Iconos/casa.png", f"Consumo equivalente a {hogares} hogares")
        
        else:

            fila_icono(r1, "Iconos/paner_solar.jpg", f"x {cantidad_paneles} paneles fotovoltaicos")
            fila_icono(r1, "Iconos/paner_solar.jpg", f"x {required_kWp_req:.2f} kWp ")
            fila_icono(r1, "Iconos/bateria.png", f"{Kwh_BESS:.2f} kWh almacenamiento")
            fila_icono(r1, "Iconos/casa.png", f"Consumo equivalente a {hogares} hogares")
        
        
        # Caja inferior derecha (datos adicionales)
        datos_frame = QFrame()
        datos_frame.setObjectName("bigbox")
        datos_frame.setFrameShape(QFrame.Shape.Box)
        datos_frame.setMinimumHeight(260)


        if location == 1:

            datos_label = QLabel(
                "Datos adicionales:\n"
                f"• Coste aproximado del sistema PV: USD$ {coste_paneles:.2f} \n"
                f"• Coste aproximado del sistema BESS: USD$ {coste_bess:.2f} \n"
                f"• Coste aproximado del sistema FC: USD$ {coste_pemfc:.2f} \n"
                f"• Área del sistema PV: {m2_paneles:.2f} m2\n"
            )
        else:
            datos_label = QLabel(
                "Datos adicionales:\n"
                f"• Coste aproximado del sistema PV: USD$ {coste_paneles:.2f} \n"
                f"• Coste aproximado del sistema BESS: USD$ {coste_bess:.2f} \n"
                f"• Área del sistema PV: {m2_paneles:.2f} m2\n"
            )

        datos_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        datos_label.setWordWrap(True)

        r2 = QVBoxLayout(datos_frame)
        r2.addWidget(datos_label)

        right_col.addWidget(alternativas_frame)
        right_col.addWidget(datos_frame)

        # Agregar columnas al layout central
        center_layout.addLayout(left_col, stretch=2)
        center_layout.addLayout(right_col, stretch=1)

        main_layout.addLayout(center_layout)

    def resizeEvent(self, event):
        # redibujar canvases para que se adapten al nuevo tamaño
        try:
            self.grafico_pot.figure.tight_layout()
            self.grafico_pot.draw_idle()
        except Exception:
            pass
        try:
            self.grafico_predicion.figure.tight_layout()
            self.grafico_predicion.draw_idle()
        except Exception:
            pass
        super().resizeEvent(event)




if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow(n=1, D=3, cryo=0)
    win.show()
    sys.exit(app.exec())

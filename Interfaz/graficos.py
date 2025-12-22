# app_pyqt_matplotlib_separate_canvases.py
"""
Aplicación PyQt6 + Matplotlib que muestra dos gráficos (barras y scatter/regresión)
con la capacidad de abrir cada gráfico en una ventana/canvas separada.

Características principales:
- MplCanvas: canvas reutilizable para dibujar ambos gráficos.
- MainWindow: interfaz con botones para mostrar los gráficos en el canvas principal
  y botones para abrir cada uno en su propia ventana independiente (DetachedPlotWindow).
- DetachedPlotWindow: ventana que contiene su propio MplCanvas (útil para imprimir,
  capturar pantalla o comparar múltiples instancias al mismo tiempo).
- Fallbacks mínimos para funciones externas (separar_w_n_cro, r2_desde_regresion)
  para que el script funcione aunque no exista el módulo "ajustes".

Modo de uso:
- Ejecutar el script: python app_pyqt_matplotlib_separate_canvases.py
- Usar "Mostrar: ..." para renderizar en el canvas principal.
- Usar "Abrir en ventana separada" para crear una nueva ventana solo con ese gráfico.

Requisitos: PyQt6, matplotlib, pandas, numpy.
"""

import sys
from pathlib import Path
import numpy as np
import pandas as pd

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QSizePolicy, QFileDialog, QLabel
)
from PyQt6.QtCore import Qt

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas


from ajustes import r2_desde_regresion, separar_w_n_cro_array, d_eq_chime, d_eq_parabolica, separar_w_n_cro

# -----------------------------------------------------------------------------
# Canvas reutilizable para Matplotlib
# -----------------------------------------------------------------------------
class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=7, height=5, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.updateGeometry()

    # --- Gráfico de barras (distribución de potencia) ---
    def plot_consumo(self, P=1200,
                     Percent_Computing=0.4,
                     Percent_Mec=0.4,
                     Percent_cooling=0.2):
        Consumo_Computing = P * Percent_Computing
        Consumo_Mec = P * Percent_Mec
        Consumo_Cooling = P * Percent_cooling

        data = {
            'Categoría': ['Cómputo', 'Mecánico', 'Enfriamiento'],
            'Consumo': [Consumo_Computing, Consumo_Mec, Consumo_Cooling]
        }
        df = pd.DataFrame(data)
        total_consumo = P

        self.ax.clear()
        bars = self.ax.bar(
            df['Categoría'],
            df['Consumo'],
            color=['#1f77b4', '#ff7f0e', '#2ca02c']
        )

        self.ax.set_title(
            f'Distribución de Potencia Consumida \n(Potencia Total: {total_consumo:.2f} kW)',
            fontsize=14, fontweight='bold'
        )
        self.ax.set_xlabel('Categoría de Consumo', fontsize=12)
        self.ax.set_ylabel('Potencia Consumida (kW)', fontsize=12)

        ymax = max(df['Consumo'])
        for i, v in enumerate(df['Consumo']):
            self.ax.text(i, v + (ymax * 0.01), f'{v:.2f}', ha='center', va='bottom', fontsize=11, fontweight='bold')

        self.ax.set_ylim(0, ymax * 1.2)
        self.ax.grid(axis='y', linestyle='--', alpha=0.7)
        self.fig.tight_layout()
        self.draw()

    # --- Scatter: Consumption vs Diameter (dataset CSV) ---
    def plot_consumption_vs_diameter(
        self,
        Diametro_estimado,
        Refrigeracion_estimado,
        csv_path="Consumo_radio_telescopios.csv",
        sep=",",
        percent_computing=0.4,
        percent_mec=0.4,
        percent_cooling=0.2,
        installed_capacity_relation=3,
        a_cryo=3.179, b_cryo=-20.55,
        a_no_cryo=1.605, b_no_cryo=-3.912,
        save_png=False, plot_folder="Unitary Antena",
        y_log=False
    ):
        p = Path(csv_path)
        if not p.exists():
            self.ax.clear()
            self.ax.text(0.5, 0.5, f"CSV no encontrado: {csv_path}", ha='center', va='center', transform=self.ax.transAxes)
            self.draw()
            return

        df = pd.read_csv(csv_path, sep=sep)
        df.columns = [c.strip().lower() for c in df.columns]
        df = df.rename(columns={
            'capacidad instalada': 'capacidad_instalada',
            'consumo procesamiento': 'consumo_procesamiento',
            'consumo peak': 'consumo_peak',
            'consumo promedio': 'consumo_promedio',
            'consumo unitario promedio': 'consumo_unitario_promedio',
            'cantidad antenas': 'cantidad_antenas',
        })

        num_cols = [
            'capacidad_instalada', 'consumo_procesamiento', 'consumo_peak',
            'consumo_promedio', 'consumo_unitario_promedio',
            'cantidad_antenas', 'diametro', 'crio'
        ]

        for col in num_cols:
            if col in df.columns:
                df[col] = (
                    df[col].astype(str)
                    .str.replace(r'\s+', '', regex=True)
                    .str.replace(r'(?<=\d)[,](?=\d{3}\b)', '', regex=True)
                )
                df[col] = pd.to_numeric(df[col], errors='coerce')

        def pick_consumo(row):
            if not np.isnan(row.get('consumo_unitario_promedio', np.nan)):
                return row['consumo_unitario_promedio'], 'Consumo Unitario Promedio'
            if not np.isnan(row.get('consumo_peak', np.nan)):
                if row.get('cantidad_antenas', np.nan) and row['cantidad_antenas'] > 0:
                    return row['consumo_peak'] / row['cantidad_antenas'] * 0.5, 'Consumo peak'
            if not np.isnan(row.get('consumo_procesamiento', np.nan)):
                if row.get('cantidad_antenas', np.nan) and row['cantidad_antenas'] > 0:
                    return (row['consumo_procesamiento'] / (percent_computing * row['cantidad_antenas'])), 'Consumo procesamiento'
            if not np.isnan(row.get('capacidad_instalada', np.nan)):
                if row.get('cantidad_antenas', np.nan) and row['cantidad_antenas'] > 0:
                    return row['capacidad_instalada'] / (row['cantidad_antenas'] * installed_capacity_relation), 'Capacidad instalada'
            return 1, 'Sin dato'

        chosen, source = zip(*df.apply(pick_consumo, axis=1))
        df['consumo_usado'] = chosen
        df['fuente'] = source

        if 'proyecto' in df.columns:
            df['proyecto_norm'] = df['proyecto'].astype(str).str.strip().str.lower()
        else:
            df['proyecto_norm'] = np.nan

        plot_df = df[(~df['diametro'].isna()) & (~df['consumo_usado'].isna())].copy()

        color_map = {
            'Consumo Unitario Promedio': 'green',
            'Consumo peak': 'orange',
            'Consumo procesamiento': 'yellow',
            'Capacidad instalada': 'limegreen',
            'Sin dato': 'gray',
        }
        plot_df['color'] = plot_df['fuente'].map(color_map).fillna('gray')

        def marker_for_crio(v):
            try:
                return 'x' if int(v) == 1 else 'o'
            except Exception:
                return 'o'

        plot_df['marker'] = plot_df.get('crio', 0).apply(marker_for_crio) if 'crio' in plot_df.columns else ['o'] * len(plot_df)
        plot_df = plot_df[plot_df["consumo_usado"] != 1]

        self.ax.clear()

        for (src, mk), g in plot_df.groupby(['fuente', 'marker']):
            label_map = {
                'Consumo promedio': 'Average consumption',
                'Consumo peak': 'Peak consumption',
                'Consumo procesamiento': 'Processing consumption',
                'Capacidad instalada': 'Installed capacity',
                'Sin dato': 'No data'
            }
            cryo_label = 'with cryocooling' if mk == 'x' else 'without cryocooling'
            label = f"{label_map.get(src, src)} | {cryo_label}"

            self.ax.scatter(
                g['diametro'], g['consumo_usado'],
                label=label, c=g['color'], marker=mk, s=85, edgecolors='black', linewidths=0.6
            )

            if 'proyecto' in g.columns:
                for _, row in g.iterrows():
                    y = row['consumo_usado']
                    self.ax.text(row['diametro'], y * (1.02 if y >= 0 else 0.98), str(row['proyecto']), fontsize=8, ha='center', va='bottom')

        x_min = np.nanmin(df["diametro"].to_numpy(dtype=float))
        x_line = np.linspace(x_min, 110, 400)

        df_cryo, df_not_cryo = separar_w_n_cro(plot_df)

        y_line_cryo = a_cryo * x_line + b_cryo
        y_line_no_cryo = a_no_cryo * x_line + b_no_cryo

        self.ax.plot(x_line, y_line_cryo, linewidth=2, label='with cryo (fit)', color='red')
        self.ax.plot(x_line, y_line_no_cryo, linewidth=2, label='without cryo (fit)', color='blue')

        x_c = df_cryo["diametro"].to_numpy(dtype=float) if not df_cryo.empty else np.array([])
        y_c = df_cryo["consumo_usado"].to_numpy(dtype=float) if not df_cryo.empty else np.array([])
        x_nc = df_not_cryo["diametro"].to_numpy(dtype=float) if not df_not_cryo.empty else np.array([])
        y_nc = df_not_cryo["consumo_usado"].to_numpy(dtype=float) if not df_not_cryo.empty else np.array([])

        f_cryo = lambda x: a_cryo * x + b_cryo
        f_no_cryo = lambda x: a_no_cryo * x + b_no_cryo

        r2_lin_cryo = r2_desde_regresion(x_c, y_c, f_cryo) if x_c.size else np.nan
        r2_lin_no_cryo = r2_desde_regresion(x_nc, y_nc, f_no_cryo) if x_nc.size else np.nan
        
        # ================== GRAFICAR PUNTO ESPECIFICO ==================
        if Diametro_estimado is not None:
            # Coordenada X del punto específico
            x_point = Diametro_estimado

            # Determinar qué regresión usar y calcular el consumo esperado
            if Refrigeracion_estimado:
                y_point = f_cryo(x_point)
                point_label = f"Estimated Point ({x_point:.2f}m) | with cryo"
                point_color = 'red' # Coincide con la línea de regresión cryo
                regression_label = "Regression: with cryo"
            else:
                y_point = f_no_cryo(x_point)
                point_label = f"Estimated Point ({x_point:.2f}m) | without cryo"
                point_color = 'blue' # Coincide con la línea de regresión no-cryo
                regression_label = "Regression: without cryo"

            # Graficar el punto
            self.ax.scatter(
                x_point, y_point,
                label=point_label,
                marker='*', s=300,  # Estrella grande y negra
                c='black', edgecolors='white', linewidths=1.5, zorder=5
            )

            # Añadir una etiqueta de texto para el valor de consumo esperado
            self.ax.text(
                x_point, y_point * (1.05 if y_point >= 0 else 0.95), # Ligeramente arriba del punto
                f"Expected: {y_point:.2f} kW\n({regression_label})",
                fontsize=9, ha='center', va='bottom', color='black',
                bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', boxstyle='round,pad=0.3')
            )
        # ===============================================================


        textstr = (f"R² (with cryo): {r2_lin_cryo:.3f}\n" f"R² (without cryo): {r2_lin_no_cryo:.3f}")

        self.ax.text(0.98, 0.02, textstr, transform=self.ax.transAxes, fontsize=9, ha='right', va='bottom',
                     bbox=dict(facecolor='white', edgecolor='black', boxstyle='round,pad=0.4', alpha=0.8))

        self.ax.set_xlabel("Diameter")
        self.ax.set_ylabel("Consumption (kW)")
        self.ax.set_title("Consumption vs. Diameter")
        self.ax.grid(True, linestyle='--', alpha=0.4)
        self.ax.legend(title="Data source | cryocooling", fontsize=8, loc='upper left')

        if y_log:
            self.ax.set_yscale('log')

        self.fig.tight_layout()

        folder = Path(plot_folder)
        #folder.mkdir(parents=True, exist_ok=True)
        filename = "logY.png" if y_log else "linearY.png"
        save_path = folder / filename
        if save_png:
            self.fig.savefig(save_path, dpi=300)

        self.draw()

    def plot_array_consumption_vs_equivalent_diameter(
        self,
        Diametro_estimado,
        Refrigeracion_estimado
    ):
        import numpy as np
        import pandas as pd
        import matplotlib.pyplot as plt
        import math
        from os import path, mkdir



        # ---------- Config ----------
        CSV_PATH = "Consumo_radio_telescopios.csv"
        SEP = ","
        SAVE_PNG = False
        PLOT_FOLDER = "Antena Array"
        Y_LOG = False

        Percent_Computing = 0.4
        Percent_Mec = 0.4
        Percent_cooling = 0.2 

        # ----- Ajustes regresiones -----
        # with cryo: y = 12.8·x + 621.6
        A_LIN_CRYO = 12.8
        B_LIN_CRYO = 621.6

        # without cryo: y = 0.1917·x^1.748
        K_NO_CRYO = 0.1917
        N_NO_CRYO = 1.748




        # if not path.isdir(PLOT_FOLDER):
        #     mkdir(PLOT_FOLDER)

        df = pd.read_csv(CSV_PATH, sep=SEP)

        df.columns = [c.strip().lower() for c in df.columns]
        df = df.rename(columns={
            'capacidad instalada': 'capacidad_instalada',
            'consumo procesamiento': 'consumo_procesamiento',
            'consumo peak': 'consumo_peak',
            'consumo promedio': 'consumo_promedio',
            'consumo unitario promedio': 'consumo_unitario_promedio',
            'cantidad antenas': 'cantidad_antenas',
        })

        num_cols = [
            'capacidad_instalada', 'consumo_procesamiento', 'consumo_peak',
            'consumo_promedio', 'consumo_unitario_promedio',
            'cantidad_antenas', 'diametro', 'crio'
        ]

        for col in num_cols:
            if col in df.columns:
                df[col] = (
                    df[col]
                    .astype(str)
                    .str.replace(r'\s+', '', regex=True)
                    .str.replace(r'(?<=\d)[,](?=\d{3}\b)', '', regex=True)  # quita comas de miles
                )
                df[col] = pd.to_numeric(df[col], errors='coerce')


        def pick_consumo_array(row):
            if not np.isnan(row.get('consumo_unitario_promedio', np.nan)):
                return row['consumo_unitario_promedio']*row['cantidad_antenas']/Percent_Mec, 'Consumo Unitario Promedio'
            if not np.isnan(row.get('consumo_promedio', np.nan)):
                return row['consumo_promedio'], 'Consumo Promedio'
            if not np.isnan(row.get('consumo_procesamiento', np.nan)):
                return (row['consumo_procesamiento']/(Percent_Computing)), 'Consumo procesamiento'
            if not np.isnan(row.get('capacidad_instalada', np.nan)):
                return row['capacidad_instalada']/row['cantidad_antenas'], 'Capacidad instalada'
            return 1, 'Sin dato'

        def equivalent_diamneter(row):
            if row["proyecto"] == 'CHIME*':
                return d_eq_chime(row)
            else:
                return d_eq_parabolica(row)

        chosen, source = zip(*df.apply(pick_consumo_array, axis=1))
        df['consumo_usado'] = chosen
        df['fuente'] = source

        equivalent = df.apply(equivalent_diamneter, axis=1)
        df['eqiuivalent_diameter'] = equivalent

        if 'proyecto' in df.columns:
            df['proyecto_norm'] = (
                df['proyecto'].astype(str).str.strip().str.lower()
            )
        else:
            df['proyecto_norm'] = np.nan 

        plot_df = df[(~df['diametro'].isna()) & (~df['consumo_usado'].isna())].copy()



        color_map = {
            'Consumo Unitario Promedio': 'green',
            'Consumo Promedio': 'orange',
            'Consumo procesamiento': 'yellow',
            'Capacidad instalada': 'limegreen',
            'Sin dato': 'gray',
        }

        plot_df['color'] = plot_df['fuente'].map(color_map).fillna('gray')

        def marker_for_crio(v):
            try:
                return 'x' if int(v) == 1 else 'o'
            except Exception:
                return 'o'


        plot_df['marker'] = plot_df['crio'].apply(marker_for_crio)
        plot_df = plot_df[plot_df["consumo_usado"] != 1]

        self.ax.clear()

        for (src, mk), g in plot_df.groupby(['fuente', 'marker']):
            # traducir etiquetas de la leyenda
            label_map = {
                'Consumo Unitario Promedio': 'Unitary Average consumption',
                'Consumo Promedio': 'Peak consumption',
                'Consumo procesamiento': 'Processing consumption',
                'Capacidad instalada': 'Installed capacity',
                'Sin dato': 'No data'
            }
            cryo_label = 'with cryocooling' if mk == 'x' else 'without cryocooling'
            label = f"{label_map.get(src, src)} | {cryo_label}"

            self.ax.scatter(
                g['eqiuivalent_diameter'], g['consumo_usado'],
                label=label,
                c=g['color'], marker=mk, s=85, edgecolors='black', linewidths=0.6
            )

            # Etiquetas con nombre del proyecto
            pname_col = 'proyecto' if 'proyecto' in g.columns else None
            if pname_col:
                for _, row in g.iterrows():
                    y = row['consumo_usado']
                    self.ax.text(
                        row['eqiuivalent_diameter'], y * (1.02 if y >= 0 else 0.98),
                        str(row[pname_col]),
                        fontsize=8, ha='center', va='bottom'
                    )
        x_line = np.linspace(
            np.nanmin(df["eqiuivalent_diameter"].to_numpy(dtype=float)),
            300,
            400
        )

        df_cryo, df_not_cryo = separar_w_n_cro_array(plot_df)




        y_line_cryo = A_LIN_CRYO * x_line + B_LIN_CRYO
        y_line_no_cryo = K_NO_CRYO * (x_line ** N_NO_CRYO)

        self.ax.plot(
            x_line, y_line_cryo,
            linewidth=2, label='with cryo', color='red'
        )
        self.ax.plot(
            x_line, y_line_no_cryo,
            linewidth=2, label='without cryo', color='blue'
        )


        x_c = df_cryo["eqiuivalent_diameter"].to_numpy(dtype=float)
        y_c = df_cryo["consumo_usado"].to_numpy(dtype=float)


        x_nc = df_not_cryo["eqiuivalent_diameter"].to_numpy(dtype=float)
        y_nc = df_not_cryo["consumo_usado"].to_numpy(dtype=float)


        f_cryo = lambda x: A_LIN_CRYO * x + B_LIN_CRYO
        f_no_cryo = lambda x: K_NO_CRYO * (x ** N_NO_CRYO)

        r2_lin_cryo = r2_desde_regresion(x_c, y_c, f_cryo)
        r2_lin_no_cryo = r2_desde_regresion(x_nc, y_nc, f_no_cryo)

        # ================== GRAFICAR PUNTO ESPECIFICO ==================
        if Diametro_estimado is not None:
            # Coordenada X del punto específico
            x_point = Diametro_estimado

            # Determinar qué regresión usar y calcular el consumo esperado
            if Refrigeracion_estimado:
                y_point = f_cryo(x_point)
                point_label = f"Estimated Point ({x_point:.2f}m) | with cryo"
                point_color = 'red' 
                regression_label = "Regression: with cryo"
            else:
                y_point = f_no_cryo(x_point)
                point_label = f"Estimated Point ({x_point:.2f}m) | without cryo"
                point_color = 'blue' 
                regression_label = "Regression: without cryo"

            # Graficar el punto
            self.ax.scatter(
                x_point, y_point,
                label=point_label,
                marker='*', s=300,  # Estrella grande y negra
                c='black', edgecolors='white', linewidths=1.5, zorder=5
            )

            # Añadir una etiqueta de texto para el valor de consumo esperado
            self.ax.text(
                x_point, y_point * (1.05 if y_point >= 0 else 0.95), # Ligeramente arriba del punto
                f"Expected: {y_point:.2f} kW\n({regression_label})",
                fontsize=9, ha='center', va='bottom', color='black',
                bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', boxstyle='round,pad=0.3')
            )
        # ===============================================================

        textstr = (
            f"R² (with cryo): {r2_lin_cryo:.3f}\n"
            f"R² (without cryo): {r2_lin_no_cryo:.3f}"
        )

        self.ax.text(
            0.98, 0.02, textstr,
            transform=self.ax.transAxes,
            fontsize=9,
            ha='right',
            va='bottom',
            bbox=dict(
                facecolor='white',
                edgecolor='black',
                boxstyle='round,pad=0.4',
                alpha=0.8
            )
        )


        self.ax.set_xlabel("Equivalent Diameter (m)")
        self.ax.set_ylabel("Consumption (kW)")
        self.ax.set_title("Consumption vs. Equivalent Diameter")
        self.ax.grid(True, linestyle='--', alpha=0.4)
        self.ax.legend(title="Data source | cryocooling", fontsize=8, loc='upper left')

        if Y_LOG:
            self.ax.yscale('log')
            filename = "logY.png"
        else:
            filename = "linearY.png"


        self.fig.tight_layout()

        if SAVE_PNG:
                save_path = path.join(PLOT_FOLDER, filename)
                self.ax.savefig(save_path, dpi=300)

        self.draw()




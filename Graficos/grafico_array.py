import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import math
from os import path, mkdir

from ajustes import r2_desde_regresion, separar_w_n_cro_array, d_eq_chime, d_eq_parabolica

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




if not path.isdir(PLOT_FOLDER):
    mkdir(PLOT_FOLDER)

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

    plt.scatter(
        g['eqiuivalent_diameter'], g['consumo_usado'],
        label=label,
        c=g['color'], marker=mk, s=85, edgecolors='black', linewidths=0.6
    )

    # Etiquetas con nombre del proyecto
    pname_col = 'proyecto' if 'proyecto' in g.columns else None
    if pname_col:
        for _, row in g.iterrows():
            y = row['consumo_usado']
            plt.text(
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

print(df_not_cryo)



y_line_cryo = A_LIN_CRYO * x_line + B_LIN_CRYO
y_line_no_cryo = K_NO_CRYO * (x_line ** N_NO_CRYO)

plt.plot(
    x_line, y_line_cryo,
    linewidth=2, label='with cryo', color='red'
)
plt.plot(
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

textstr = (
    f"R² (with cryo): {r2_lin_cryo:.3f}\n"
    f"R² (without cryo): {r2_lin_no_cryo:.3f}"
)

plt.text(
    0.98, 0.02, textstr,
    transform=plt.gca().transAxes,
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


plt.xlabel("Equivalent Diameter (m)")
plt.ylabel("Consumption (kW)")
plt.title("Consumption vs. Equivalent Diameter")
plt.grid(True, linestyle='--', alpha=0.4)
plt.legend(title="Data source | cryocooling", fontsize=8, loc='upper left')

if Y_LOG:
    plt.yscale('log')
    filename = "logY.png"
else:
    filename = "linearY.png"


plt.tight_layout()

if SAVE_PNG:
        save_path = path.join(PLOT_FOLDER, filename)
        plt.savefig(save_path, dpi=300)
plt.show()

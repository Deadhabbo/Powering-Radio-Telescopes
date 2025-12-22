import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import math
from os import path, mkdir

def r2_score(y_true, y_pred):
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    ss_res = np.nansum((y_true - y_pred) ** 2)
    ss_tot = np.nansum((y_true - np.nanmean(y_true)) ** 2)
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan

def d_eq_chime(row):
    a = 14.94
    b = 13.17
    eta_cil = 0.7
    eta_parab = 0.5
    L = 100
    perim = 3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b))
    D_equiv = math.sqrt(L * (eta_cil / eta_parab) * perim) * 2
    return D_equiv

def d_eq_parabolica(row):
    D = row.get('diametro', np.nan)
    n = row.get('cantidad_antenas', np.nan)
    if pd.notna(D) and pd.notna(n):
        return D * np.sqrt(n)
    return np.nan



def ajuste_grado_1(df, col_1, col_2):

    x = df[col_1].to_numpy(dtype=float)
    y = df[col_2].to_numpy(dtype=float)
    x_line = np.linspace(np.nanmin(x), np.nanmax(x), 400)
    coeff_lin = np.polyfit(x, y, 1)
    a_lin, b_lin = coeff_lin[0], coeff_lin[1]
    yhat_lin = a_lin * x + b_lin
    r2_lin = r2_score(y, yhat_lin)
    # print("R2", r2_lin)
    # if (b_lin < 0):
    #     print("desplazamiento negativo")
    #     b_lin = 0
    
    print(a_lin, ' * x +', b_lin )

    return a_lin, b_lin, r2_lin, x_line

def separar_w_n_cro (df):
    df_cryo = df[(df['crio'] > 0) & (df['consumo_usado'] != 1) ] 
    df_not_cryo = df[(df['crio'] == 0) & (df['consumo_usado'] != 1)]
    return df_cryo, df_not_cryo

def separar_w_n_cro_array(df):
    df_cryo = df[(df['crio'] > 0) & (df['consumo_usado'] != 1)  & (df['cantidad_antenas'] > 1)] 
    df_not_cryo = df[(df['crio'] == 0) & (df['consumo_usado'] != 1) & (df['cantidad_antenas'] > 1)]
    return df_cryo, df_not_cryo



def r2_desde_regresion(x, y, y_model):
    # x, y: datos; y_model: función de x
    y_hat = y_model(x)
    ss_res = np.sum((y - y_hat) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    return 1 - ss_res / ss_tot if ss_tot != 0 else np.nan




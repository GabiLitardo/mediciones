# proc_sens.py
import numpy as np
import streamlit as st
from proc_evo import obtener_datos_crudos_tanda, obtener_datos_evolucion_vg, calcular_fit_polinomico

factores_normalizacion = {"PFGIW1": 4.0, "PFGIW2": 1.0, "PFGIW3": 56.0, "PFGIP2": 1.0, "FFC1": 1.0, "FFC2": 1.0, "FFC3": 1.0, "FFL": 1.0, "FFS": 1.0}
TASA_DOSIS = 0.18

def calcular_sensibilidad_ventana(tiempos, corrientes_proc, corrientes_norm, n_ventana):   
    eje_x, eje_y = [], []
    k = n_ventana // 2
    
    for i in range(len(corrientes_proc) - n_ventana + 1):
        sub_t = tiempos[i : i + n_ventana]
        sub_i_proc = corrientes_proc[i : i + n_ventana]
        sub_i_norm = corrientes_norm[i : i + n_ventana]
        
        tasas_pares = []
        for p in range(k):
            idx_izq = (k - 1) - p
            idx_der = k + p
            
            dt = sub_t[idx_der] - sub_t[idx_izq]
            if dt > 0:
                tasa_par = np.abs(sub_i_proc[idx_der] - sub_i_proc[idx_izq]) / dt
                tasas_pares.append(tasa_par)
                
        if tasas_pares:
            tasa_promedio_ventana = np.mean(tasas_pares)
            corriente_promedio_ventana = np.mean(sub_i_norm)
            
            eje_y.append(tasa_promedio_ventana)
            eje_x.append(corriente_promedio_ventana)
            
    return np.array(eje_x), np.array(eje_y) / TASA_DOSIS


def procesar_sensibilidad(
    lista_dispositivos,
    tipo_tanda,
    normalizado=True,
    I_interp=1e-5,
    n_ventana=6,
    tanda="tanda2",
    die="DIE4"
):
    if normalizado:
        datos_crudos = obtener_datos_evolucion_vg(
            lista_dispositivos,
            tipo_tanda,
            en_dosis=False
        )
    else:
        datos_crudos = obtener_datos_crudos_tanda(
            lista_dispositivos,
            tipo_tanda,
            I_interp=I_interp,
            tanda=tanda,
            die=die
        )
    resultado = {}

    for tag, datos in datos_crudos.items():
        if "(Fit" in tag:
            continue
        disp = tag.replace(" (Medido)", "")

        tiempos, corrientes = datos["x"], datos["y"]
        factor = factores_normalizacion.get(disp, 1.0)
        corrientes_norm = corrientes if normalizado else corrientes / factor
        
        # 1. Fit polinómico y derivada analítica
        deg = 3 if (tipo_tanda == "FOXFET" and tanda == "tanda2") else 4
        coefs_y = calcular_fit_polinomico(tiempos.tolist(), corrientes.tolist(), grado=deg)
        coefs_x = calcular_fit_polinomico(tiempos.tolist(), corrientes_norm.tolist(), grado=deg)
        t_cont = np.linspace(tiempos.min(), tiempos.max(), 200)
        
        coefs_dy = np.polyder(coefs_y)
        eje_y_fit = np.abs(np.polyval(coefs_dy, t_cont)) / TASA_DOSIS
        factor_aux = 1e3 if (normalizado or tipo_tanda=="FOXFET") else 1
        eje_x_fit = np.polyval(coefs_x, t_cont)
        
        # 2. Sensibilidad discreta por ventana
        ex_disc, ey_disc = calcular_sensibilidad_ventana(tiempos, corrientes, corrientes_norm, n_ventana)

        # Diccionario plano unificado
        resultado[f"{disp} (Fit)"] = {"x": eje_x_fit, "y": eje_y_fit * factor_aux}
        resultado[disp] = {"x": ex_disc, "y": ey_disc * factor_aux}
        
    return resultado
# proc_temp.py
import numpy as np
import streamlit as st
from lector_archivos import cargar_medicion_temperatura


def obtener_analisis_temperatura(lista_dispositivos, corrientes_normalizadas, lista_temperaturas, vd=-4.5):
    """
    Procesa las mediciones de temperatura y retorna dos diccionarios planos unificados:
    - 'i_vs_t': {"disp @ corr uA": {"x": array_temp, "y": array_corriente}}
    - 'alpha_vs_i': {"disp": {"x": array_corrientes, "y": array_alphas}}
    """
    i_vs_t = {}
    alpha_vs_i = {}

    for disp in lista_dispositivos:
        x_alpha = []
        y_alpha = []

        for corr in corrientes_normalizadas:
            temps_aux = []
            corrientes_aux = []

            for temp in lista_temperaturas:
                datos = cargar_medicion_temperatura(disp, corr, temp)

                if datos is not None:
                    v_drain = datos[:, 0]
                    i_drain = datos[:, 1]

                    idx_vd = np.argmin(np.abs(v_drain - (vd)))
                    i_en_v5 = np.abs(i_drain[idx_vd]) * 1e6

                    temps_aux.append(float(temp))
                    corrientes_aux.append(i_en_v5)

            if len(temps_aux) >= 2:
                indices_orden = np.argsort(temps_aux)
                x_ordenado = np.array(temps_aux)[indices_orden]
                y_ordenado = np.array(corrientes_aux)[indices_orden]

                coefs = np.polyfit(x_ordenado, y_ordenado, deg=1)

                tag = f"{disp} @ {corr} uA"
                i_vs_t[tag] = {
                    "x": x_ordenado,
                    "y": y_ordenado
                }

                x_alpha.append(float(corr))
                y_alpha.append(coefs[0])

        if x_alpha:
            idx = np.argsort(x_alpha)
            x_arr = np.array(x_alpha)[idx]
            y_arr = np.array(y_alpha)[idx]
            alpha_vs_i[disp] = {
                "x": x_arr,
                "y": y_arr
            }
            coefs_alpha = np.polyfit(x_arr, y_arr, deg=1)
            m, b = coefs_alpha[0], coefs_alpha[1]
            x_cont = np.linspace(0.0, x_arr.max(), 100)
            y_cont = np.polyval(coefs_alpha, x_cont)
            ztc = float(-b / m)
            
            alpha_vs_i[f"{disp} (Fit)"] = {
                "x": x_cont,
                "y": y_cont,
                "ztc": ztc
            }
            

    return {
        "i_vs_t": i_vs_t,
        "alpha_vs_i": alpha_vs_i
    }

@st.cache_data
def obtener_analisis_temperatura_v2(lista_dispositivos, lista_temperaturas, die="DIE4", es_std=False, fecha="**", medicion=None):
    """
    Procesa curvas de transferencia I-V a distintas temperaturas.
    - Si es_std=False (FOXFET): 
        Calcula alpha_V = d(V_GS)/dT [V/°C] vs I_D, y genera curvas V_GS vs T a corrientes fijas.
    - Si es_std=True (STD): 
        Calcula alpha_I = d(I_D)/dT [uA/°C] vs V_GS y vs I_D (ref a T amb).
    """
    iv_vs_t = {}
    alpha_vs_vgs = {}
    alpha_vs_i = {}
    vgs_vs_t_fijo = {}
    alpha_corrientes_fijas = {}
    intersecciones = {}

    CORRIENTES_TEST_UA = [0.1, 1.0, 10.0, 100.0]

    for disp in lista_dispositivos:
        curvas_por_temp = {}

        # 1. Carga de datos crudos
        for temp in lista_temperaturas:
            datos = cargar_medicion_temperatura(disp, corr=None, temp=temp, es_fox=True, die=die, es_std=es_std, fecha=fecha, medicion=medicion)
            if datos is not None:
                vgs = datos[:, 0]
                id_uA = np.abs(datos[:, 1]) * 1e6

                idx_vgs = np.argsort(vgs)
                curvas_por_temp[temp] = {
                    "vgs": vgs[idx_vgs],
                    "id": id_uA[idx_vgs]
                }
                iv_vs_t[f"{disp} @ {temp}°C"] = {
                    "x": vgs[idx_vgs],
                    "y": id_uA[idx_vgs]
                }

        if len(curvas_por_temp) >= 2:
            temps_disponibles = np.array(sorted(curvas_por_temp.keys()))

            if not es_std:
                intersecciones[disp] = calcular_intersecciones(
                    curvas_por_temp
                )        

            if es_std:
                # =========================================================
                # MODO STD: alpha_I = d(Id)/dT [uA/°C]
                # =========================================================
                vgs_base = list(curvas_por_temp.values())[0]["vgs"]

                matriz_id = []
                for t in temps_disponibles:
                    vgs_t = curvas_por_temp[t]["vgs"]
                    id_t = curvas_por_temp[t]["id"]
                    id_interp = np.interp(vgs_base, vgs_t, id_t)
                    matriz_id.append(id_interp)

                matriz_id = np.array(matriz_id)

                n_puntos = len(vgs_base)
                alphas_i = np.zeros(n_puntos)
                for col in range(n_puntos):
                    coef = np.polyfit(temps_disponibles, matriz_id[:, col], deg=1)
                    alphas_i[col] = coef[0]

                alpha_vs_vgs[disp] = {
                    "x": vgs_base,
                    "y": alphas_i
                }

                id_ref = matriz_id[0, :]
                idx_id_ord = np.argsort(id_ref)
                alpha_vs_i[disp] = {
                    "x": id_ref[idx_id_ord],
                    "y": alphas_i[idx_id_ord]
                }

            else:
                # =========================================================
                # MODO FOXFET: alpha_V = d(Vgs)/dT [V/°C] vs I_D
                # =========================================================
                i_min = max([np.min(curvas_por_temp[t]["id"]) for t in temps_disponibles])
                i_max = min([np.max(curvas_por_temp[t]["id"]) for t in temps_disponibles])

                if i_min < i_max and i_min > 0:
                    id_base = np.geomspace(i_min, i_max, 150)

                    matriz_vgs = []
                    for t in temps_disponibles:
                        vgs_t = curvas_por_temp[t]["vgs"]
                        id_t = curvas_por_temp[t]["id"]

                        idx_id = np.argsort(id_t)
                        vgs_interp = np.interp(id_base, id_t[idx_id], vgs_t[idx_id])
                        matriz_vgs.append(vgs_interp)

                    matriz_vgs = np.array(matriz_vgs)

                    n_puntos = len(id_base)
                    alphas_v = np.zeros(n_puntos)
                    for col in range(n_puntos):
                        coef = np.polyfit(temps_disponibles, matriz_vgs[:, col], deg=1)
                        alphas_v[col] = coef[0]

                    alpha_vs_i[disp] = {
                        "x": id_base,
                        "y": alphas_v * 1e3
                    }

                    # Extracción y ajuste lineal exacto para cada corriente objetivo
                    for i_target in CORRIENTES_TEST_UA:
                        if i_min <= i_target <= i_max:
                            vgs_a_target = []
                            for t in temps_disponibles:
                                vgs_t = curvas_por_temp[t]["vgs"]
                                id_t = curvas_por_temp[t]["id"]
                                idx_id = np.argsort(id_t)
                                vgs_val = np.interp(i_target, id_t[idx_id], vgs_t[idx_id])
                                vgs_a_target.append(vgs_val)

                            vgs_a_target = np.array(vgs_a_target)
                            
                            coef = np.polyfit(temps_disponibles, vgs_a_target, deg=1)
                            recta_ajuste = coef[0] * temps_disponibles + coef[1]

                            etiqueta_base = f"{disp} @ {i_target} µA"
                            alpha_corrientes_fijas[etiqueta_base] = coef[0] * 1e3

                            # 1. Puntos experimentales
                            vgs_vs_t_fijo[f"{etiqueta_base} (Medido)"] = {
                                "x": temps_disponibles,
                                "y": vgs_a_target
                            }

                            # 2. Recta ajustada
                            vgs_vs_t_fijo[f"{etiqueta_base} (Fit)"] = {
                                "x": temps_disponibles,
                                "y": recta_ajuste
                            }

    return {
        "iv_vs_t": iv_vs_t,
        "alpha_vs_vgs": alpha_vs_vgs,
        "alpha_vs_i": alpha_vs_i,
        "vgs_vs_t_fijo": vgs_vs_t_fijo,
        "alpha_corrientes_fijas": alpha_corrientes_fijas,
        "intersecciones": intersecciones
    }


def obtener_evolucion_coeficiente_termico(
    lista_dispositivos,
    lista_temperaturas,
    corrientes,
    postrad_por_fecha,
    die="DIE4",
    en_dosis=False,
    medicion=None
):
    from proc_evo import calcular_tiempo_acumulado, TASA_DOSIS

    resultado = {}
    factor_x = TASA_DOSIS if en_dosis else 1.0

    for fecha, nro_postrad in postrad_por_fecha.items():

        tiempo = calcular_tiempo_acumulado(
            nro_postrad,
            tipo_tanda="FOXFET",
            tanda="tanda2"
        )

        datos_temp = obtener_analisis_temperatura_v2(
            lista_dispositivos,
            lista_temperaturas,
            die=die,
            es_std=False,
            fecha=fecha
        )

        alphas = datos_temp["alpha_corrientes_fijas"]

        for disp in lista_dispositivos:
            for corr in corrientes:

                etiqueta = f"{disp} @ {float(corr)} µA"

                if etiqueta not in alphas:
                    continue

                if etiqueta not in resultado:
                    resultado[etiqueta] = {
                        "x": [],
                        "y": []
                    }

                resultado[etiqueta]["x"].append(
                    tiempo * factor_x
                )

                resultado[etiqueta]["y"].append(
                    alphas[etiqueta]
                )

    # Ordenar por tiempo de irradiación
    for etiqueta, serie in resultado.items():

        x = np.array(serie["x"])
        y = np.array(serie["y"])

        idx = np.argsort(x)

        resultado[etiqueta] = {
            "x": x[idx],
            "y": y[idx]
        }

    return resultado


def calcular_ztc(corrientes, alphas):

    corrientes = np.asarray(corrientes)
    alphas = np.asarray(alphas)

    cruces = []

    for i in range(len(alphas) - 1):

        i1 = corrientes[i]
        i2 = corrientes[i + 1]

        a1 = alphas[i]
        a2 = alphas[i + 1]

        if a1 == 0:
            cruces.append(i1)

        elif a1 * a2 < 0:

            i_ztc = i1 - a1 * (i2 - i1) / (a2 - a1)

            cruces.append(i_ztc)

    if len(alphas) > 0 and alphas[-1] == 0:
        cruces.append(corrientes[-1])

    if len(cruces) == 1:
        return float(cruces[0])

    return None


def obtener_evolucion_ztc(
    lista_dispositivos,
    lista_temperaturas,
    postrad_por_fecha,
    die="DIE4",
    en_dosis=False,
    medicion=None
):
    from proc_evo import calcular_tiempo_acumulado, TASA_DOSIS

    resultado = {}
    factor_x = TASA_DOSIS if en_dosis else 1.0

    for fecha, nro_postrad in postrad_por_fecha.items():

        tiempo = calcular_tiempo_acumulado(
            nro_postrad,
            tipo_tanda="FOXFET",
            tanda="tanda2"
        )

        datos_temp = obtener_analisis_temperatura_v2(
            lista_dispositivos,
            lista_temperaturas,
            die=die,
            es_std=False,
            fecha=fecha,
            medicion=medicion
        )

        curvas_alpha = datos_temp["alpha_vs_i"]

        for disp in lista_dispositivos:

            if disp not in curvas_alpha:
                continue

            corrientes = curvas_alpha[disp]["x"]
            alphas = curvas_alpha[disp]["y"]

            i_ztc = calcular_ztc(corrientes, alphas)

            if i_ztc is None:
                continue

            if disp not in resultado:
                resultado[disp] = {
                    "x": [],
                    "y": []
                }

            resultado[disp]["x"].append(
                tiempo * factor_x
            )

            resultado[disp]["y"].append(i_ztc)

    for disp, serie in resultado.items():

        x = np.array(serie["x"])
        y = np.array(serie["y"])

        idx = np.argsort(x)

        resultado[disp] = {
            "x": x[idx],
            "y": y[idx]
        }

    return resultado

def calcular_intersecciones(curvas_por_temp):
    from itertools import combinations

    resultados = []

    for t1, t2 in combinations(sorted(curvas_por_temp), 2):

        v1 = curvas_por_temp[t1]["vgs"]
        i1 = curvas_por_temp[t1]["id"]

        v2 = curvas_por_temp[t2]["vgs"]
        i2 = curvas_por_temp[t2]["id"]

        # Rango común de tensión
        v_min = max(v1.min(), v2.min())
        v_max = min(v1.max(), v2.max())

        cruces = []

        if v_min < v_max:

            # Grilla común con los puntos originales
            v_base = np.union1d(v1, v2)
            v_base = v_base[
                (v_base >= v_min) & (v_base <= v_max)
            ]

            # Interpolación de ambas curvas
            id1 = np.interp(v_base, v1, i1)
            id2 = np.interp(v_base, v2, i2)

            diferencia = id1 - id2

            for k in range(len(v_base) - 1):

                d1 = diferencia[k]
                d2 = diferencia[k + 1]

                if d1 == 0 and d2 != 0:
                    v_cruce = v_base[k]

                elif d1 * d2 < 0:
                    v_cruce = (
                        v_base[k]
                        - d1 * (v_base[k+1] - v_base[k])
                        / (d2 - d1)
                    )

                else:
                    continue

                i_cruce = np.interp(v_cruce, v1, i1)

                if abs(i_cruce) < 1:
                    continue                

                cruces.append({
                    "VGS [V]": float(v_cruce),
                    "ID [µA]": float(i_cruce)
                })

            if len(diferencia) > 1:
                if diferencia[-1] == 0 and diferencia[-2] != 0:
                    cruces.append({
                        "VGS [V]": float(v_base[-1]),
                        "ID [µA]": float(id1[-1])
                    })

        resultados.append({
            "T1": t1,
            "T2": t2,
            "cantidad_cruces": len(cruces),
            "cruces": cruces
        })

    return resultados
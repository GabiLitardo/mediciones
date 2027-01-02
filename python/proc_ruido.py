import numpy as np
import streamlit as st
from scipy.signal import welch

from lector_archivos import (
    cargar_medicion_ruido,
    cargar_medicion_ruido_tanda2,
    cargar_medicion_tanda
)

A_SH = 1.12924e-3
B_SH = 2.34108e-4
C_SH = 8.77550e-8


def convertir_r_a_temp_steinhart(resistencia):

    ln_R = np.log(resistencia)

    return (
        1.0 / (
            A_SH
            + B_SH * ln_R
            + C_SH * ln_R**3
        )
    ) - 273.15


def calcular_psd(tiempo_s, magnitud_ruido):

    dt = float(np.mean(np.diff(tiempo_s)))
    fs = 1.0 / dt

    n = len(magnitud_ruido)
    nperseg = min(n, 256)
    noverlap = nperseg // 2

    freqs, psd = welch(
        magnitud_ruido,
        fs=fs,
        window="hann",
        nperseg=nperseg,
        noverlap=noverlap,
        scaling="density"
    )

    return freqs[1:], psd[1:]


def obtener_analisis_ruido_completo(
    lista_dispositivos,
    corrientes_normalizadas,
    es_larga=False,
    restar_deriva=True,
    es_fox=False,
    die="DIE4",
    tanda="tanda1",
    postrad=None,
    medicion=1,
    solo_crudos=False 
):

    evos = {}
    evos_temp = {}
    i_vs_t = {}
    std_ruido = {}
    psd = {}
    evos_crudos = {}

    for disp in lista_dispositivos:

        std_list = []
        corrientes_validas = []

        # Curva IV de referencia del dispositivo
        if es_fox:

            if tanda == "tanda2":

                if postrad is None:
                    raise ValueError(
                        "Debe seleccionarse un postrad."
                    )

                postrad_iv = postrad

            else:
                postrad_iv = 59

            datos_iv = cargar_medicion_tanda(
                disp,
                "FOXFET",
                postrad_iv,
                tanda=tanda,
                die=die
            )

            if datos_iv is None:
                st.warning(
                    f"No se encontró curva IV para "
                    f"{disp}, {die}, {tanda}, "
                    f"postrad{postrad_iv}."
                )
                continue

            vgs_iv = datos_iv[:, 0]
            id_iv = np.abs(datos_iv[:, 1]) * 1e6

            validos_iv = (
                np.isfinite(vgs_iv)
                & np.isfinite(id_iv)
            )

            vgs_iv = vgs_iv[validos_iv]
            id_iv = id_iv[validos_iv]

            if len(id_iv) < 2:
                continue

            idx_sort = np.argsort(id_iv)

            id_iv = id_iv[idx_sort]
            vgs_iv = vgs_iv[idx_sort]

        for corr in corrientes_normalizadas:

            # Cargar archivo de ruido
            if es_fox and tanda == "tanda2":

                datos_matriz = cargar_medicion_ruido_tanda2(
                    disp,
                    corr,
                    die,
                    postrad,
                    medicion
                )

            else:

                datos_matriz = cargar_medicion_ruido(
                    disp,
                    corr,
                    es_larga,
                    es_fox,
                    die
                )

            if datos_matriz is None:
                continue

            datos_matriz = np.atleast_2d(datos_matriz)

            tiempo_s = datos_matriz[:, 0]
            corriente_uA = np.abs(datos_matriz[:, 1]) * 1e6
            resistencia = datos_matriz[:, 2]

            validos = (
                np.isfinite(tiempo_s)
                & np.isfinite(corriente_uA)
                & np.isfinite(resistencia)
                & (resistencia > 0)
            )

            tiempo_s = tiempo_s[validos]
            corriente_uA = corriente_uA[validos]
            resistencia = resistencia[validos]

            if len(tiempo_s) < 10:
                continue

            temperatura_C = convertir_r_a_temp_steinhart(
                resistencia
            )

            # Conversión de corriente a tensión
            if es_fox:

                # Evitar extrapolar fuera de la curva IV
                if (
                    corriente_uA.min() < id_iv.min()
                    or corriente_uA.max() > id_iv.max()
                ):
                    st.warning(
                        f"{disp} @ {corr} uA: "
                        "corriente fuera del rango de la IV."
                    )
                    continue

                tension_V = np.interp(
                    corriente_uA,
                    id_iv,
                    vgs_iv
                )

                # FOXFET: tensión en mV
                magnitud_y = tension_V * 1000.0

            else:

                # Floating gate: corriente en uA
                magnitud_y = corriente_uA

            # Datos crudos centrados respecto de su media
            tag = f"{disp} @ {corr} uA"

            evos_crudos[tag] = {
                "x": tiempo_s - tiempo_s[0],
                "y": magnitud_y - np.mean(magnitud_y)
            }

            if solo_crudos:
                continue

            # Ajuste polinómico de temperatura
            coefs_T = np.polyfit(
                tiempo_s,
                temperatura_C,
                deg=9
            )

            temperatura_fit_C = np.polyval(
                coefs_T,
                tiempo_s
            )

            # Ajuste lineal de la deriva térmica
            coefs_Y = np.polyfit(
                temperatura_fit_C,
                magnitud_y,
                deg=1
            )

            y_fit = np.polyval(
                coefs_Y,
                temperatura_fit_C
            )

            y_ruido_neto = magnitud_y - y_fit

            y_val = (
                y_ruido_neto
                if restar_deriva
                else magnitud_y
            )

            tag = f"{disp} @ {corr} uA"
            tag_fit = f"{tag} (Fit)"

            # 1. Evolución del ruido
            evos[tag] = {
                "x": tiempo_s,
                "y": y_val
            }

            # 2. Evolución de temperatura
            evos_temp[tag] = {
                "x": tiempo_s,
                "y": temperatura_C
            }

            evos_temp[tag_fit] = {
                "x": tiempo_s,
                "y": temperatura_fit_C
            }

            # 3. Variable vs temperatura
            i_vs_t[tag] = {
                "x": temperatura_C,
                "y": magnitud_y,
                "tiempo": tiempo_s
            }

            i_vs_t[tag_fit] = {
                "x": temperatura_fit_C,
                "y": y_fit,  
            }

            # 4. Densidad espectral de potencia
            if np.all(np.diff(tiempo_s) > 0):

                f_eje, psd_eje = calcular_psd(
                    tiempo_s,
                    y_val
                )

                psd[tag] = {
                    "x": f_eje,
                    "y": psd_eje
                }

            # FOXFET: mV -> uV
            # Floating gate: uA -> nA
            std_val = np.std(
                y_val * 1000.0,
                ddof=1
            )

            std_list.append(std_val)
            corrientes_validas.append(float(corr))

        if corrientes_validas:

            std_ruido[disp] = {
                "x": np.array(corrientes_validas),
                "y": np.array(std_list)
            }

    return {
        "evos": evos,
        "evos_temp": evos_temp,
        "i_vs_t": i_vs_t,
        "std_ruido": std_ruido,
        "psd": psd,
        "evos_crudos": evos_crudos
    }


def obtener_comparacion_ruido_crudo(die="DIE4"):

    comparacion = {
        10: {},
        100: {}
    }

    for postrad in [8, 16, 24, 32]:

        mediciones = (
            [1, 2]
            if die == "DIE19" and postrad == 8
            else [1]
        )

        for medicion in mediciones:

            datos = obtener_analisis_ruido_completo(
                lista_dispositivos=["FFC2"],
                corrientes_normalizadas=[10, 100],
                es_fox=True,
                die=die,
                tanda="tanda2",
                postrad=postrad,
                medicion=medicion,
                solo_crudos=True
            )

            for corr in [10, 100]:

                clave = f"FFC2 @ {corr} uA"

                if clave not in datos["evos_crudos"]:
                    continue

                etiqueta = f"Postrad {postrad} - M{medicion}"

                comparacion[corr][etiqueta] = (
                    datos["evos_crudos"][clave]
                )

    return comparacion

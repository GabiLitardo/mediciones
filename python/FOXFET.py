# FOXFET.py
import numpy as np
import streamlit as st
import graficos
import proc_evo
import proc_sens
import proc_ruido
import proc_temp
import proc_horneado

def render_FOXFET (template):
    st.title("Resumen mediciones Chaves-Litardo")

    opcion = st.sidebar.radio(
        "Seleccionar Análisis",
        ["Evolución temporal", "Sensibilidad", "Ruido", "Temperatura", "Horneado", "Resumen"]
    )
    DISPOS = ["FFC1", "FFC2", "FFC3", "FFL", "FFS"]
    CORRIENTES = [0.1, 1, 10, 100]
    TEMPERATURAS = [30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130]

    # =====================================================================
    # SECCIÓN 1: EVOLUCIÓN TEMPORAL
    # =====================================================================
    if opcion == "Evolución temporal":
        st.markdown("---")
        st.header("Evolución Temporal")
        en_dosis = st.checkbox("Graficar en función de dosis acumulada?", value=False)

        I_interps = st.multiselect(
            "Corrientes de interpolación:",
            options=CORRIENTES,
            default=[10]
        )      

        tanda = st.selectbox(
            "Seleccionar tanda de medición:",
            options=["tanda1", "tanda2"],
            index=1
        )

        die = st.selectbox(
        "Seleccionar DIE:",
        options=["DIE4", "DIE19"],
        index=0
        )

        datos_totales = {}
        for I_interp in I_interps:
            datos_foxfet = proc_evo.obtener_datos_crudos_tanda(
                lista_dispositivos=DISPOS,
                tipo_tanda="FOXFET",
                I_interp=I_interp * 1e-6,
                en_dosis=en_dosis, 
                tanda=tanda,
                die=die
            )
            # Prefijar la clave para distinguir dispositivo y corriente en el mismo grafico
            for key, val in datos_foxfet.items():
                datos_totales[f"{key} @ {I_interp :.1f} uA"] = val

        graficos.graficar_curvas(
            titulo=f"Evolución FOXFETs {tanda} - {die}",
            dict_datos=datos_totales,
            xlabel="Dosis Acumulada [Gy]" if en_dosis else "Tiempo de irradiación [min]",
            ylabel="Tensión [V]",
            modo='markers',
            template=template
        )

    # =====================================================================
    # SECCIÓN 2: SENSIBILIDAD
    # =====================================================================
 
    elif opcion == "Sensibilidad":
        st.markdown("---")
        st.header("Análisis de sensibilidad")

        tanda = st.selectbox(
            "Seleccionar tanda de medición:",
            options=["tanda1", "tanda2"],
            index=1
        )

        die = st.selectbox(
            "Seleccionar DIE:",
            options=["DIE4", "DIE19"],
            index=0
        )

        I_interps = st.multiselect(
            "Corrientes de interpolación:",
            options=CORRIENTES,
            default=[10]
        )

        sens_totales = {}

        for I_interp in I_interps:
            sens = proc_sens.procesar_sensibilidad(
                DISPOS,
                "FOXFET",
                normalizado=False,
                I_interp=I_interp * 1e-6,
                n_ventana=20 if tanda == "tanda1" else 6,
                tanda=tanda,
                die=die
            )

            for key, val in sens.items():
                sens_totales[f"{key} @ {I_interp:.1f} uA"] = val

        graficos.graficar_curvas(
            titulo=f"Sensibilidad FOXFETs {tanda} - {die}",
            dict_datos=sens_totales,
            xlabel=r"$\text{Tensión }V_{GS}\text{ [V]}$",
            ylabel=r"$\text{Sensibilidad [mV/Gy]}$",
            modo="markers+lines",
            template=template
        )
    # =====================================================================
    # SECCIÓN 3: RUIDO
    # =====================================================================
    elif opcion == "Ruido":
        st.markdown("---")
        st.header("Análisis de Ruido")

        tanda = st.selectbox(
            "Seleccionar tanda de medición",
            options=["tanda1", "tanda2"],
            index=1,
            key="tanda_ruido"
        )

        die = st.selectbox(
            "Seleccionar DIE",
            options=["DIE4", "DIE19"],
            key="die_ruido"
        )

        if tanda == "tanda2":

            postrad = st.selectbox(
                "Seleccionar postrad",
                options=[8, 16, 24, 32],
                key="postrad_ruido"
            )

            # Solo DIE19 postrad8 tiene dos repeticiones
            opciones_m = (
                [1, 2]
                if die == "DIE19" and postrad == 8
                else [1]
            )

            medicion = st.selectbox(
                "Seleccionar medición",
                options=opciones_m,
                format_func=lambda m: f"M{m}",
                key="medicion_ruido"
            )

            dispositivos = ["FFC2"]
            corrientes_disponibles = [10, 100]

        else:

            postrad = None
            medicion = 1
            dispositivos = DISPOS
            corrientes_disponibles = CORRIENTES

        corrientes_ruido = st.multiselect(
            "Corrientes de polarización [µA]",
            options=corrientes_disponibles,
            default=corrientes_disponibles,
            key=f"corrientes_ruido_{tanda}"
        )

        restar_deriva = st.checkbox(
            "Restar deriva térmica para visualizar el ruido?",
            value=True
        )

        logx = st.checkbox(
            "Escala logarítmica en eje x?",
            value=False
        )

        ruido_corto = proc_ruido.obtener_analisis_ruido_completo(
            lista_dispositivos=dispositivos,
            corrientes_normalizadas=corrientes_ruido,
            es_larga=False,
            restar_deriva=restar_deriva,
            es_fox=True,
            die=die,
            tanda=tanda,
            postrad=postrad,
            medicion=medicion
        )

        if not ruido_corto["evos"]:
            st.warning("No hay mediciones disponibles para esta selección.")
            return

        # 1. Desvío estándar del ruido
        graficos.graficar_curvas(
            titulo=f"Desvío estándar del ruido - {die}",
            dict_datos=ruido_corto["std_ruido"],
            xlabel="Corriente nominal de polarización [µA]",
            ylabel="Desvío estándar [µV]",
            modo="markers",
            logx=True,
            template=template
        )

        # 2. Evolución temporal del ruido
        graficos.graficar_curvas(
            titulo="Tensión vs tiempo a corto plazo",
            dict_datos=ruido_corto["evos"],
            xlabel="Tiempo [s]",
            ylabel=(
                "Tensión de ruido neto [mV]"
                if restar_deriva
                else "Tensión equivalente [mV]"
            ),
            modo="markers",
            logx=logx,
            template=template
        )

        # 3. Histograma
        graficos.graficar_histograma_ruido(
            "Distribución del ruido a corto plazo",
            dict_datos=ruido_corto["evos"],
            template=template
        )

        # 4. Densidad espectral de potencia
        graficos.graficar_curvas(
            titulo="Densidad Espectral de Potencia (PSD)",
            dict_datos=ruido_corto["psd"],
            xlabel="Frecuencia [Hz]",
            ylabel=r"$\text{PSD [mV}^2/\text{Hz]}$",
            modo="lines",
            logx=True,
            logy=True,
            template=template
        )

        # 5. Evolución de temperatura
        graficos.graficar_curvas(
            titulo="Evolución de temperatura durante la medición de ruido",
            dict_datos=ruido_corto["evos_temp"],
            xlabel="Tiempo [s]",
            ylabel="Temperatura [°C]",
            modo="markers",
            template=template
        )

        # 6. Tensión vs temperatura
        graficos.graficar_curvas(
            titulo="Tensión vs temperatura durante la medición de ruido",
            dict_datos=ruido_corto["i_vs_t"],
            xlabel="Temperatura [°C]",
            ylabel=r"$V_{GS}\text{ [mV]}$",
            modo="markers",
            template=template
        )

    # =====================================================================
    # SECCIÓN 4: TEMPERATURA
    # =====================================================================


        # 7. Comparación de ruido entre irradiaciones
        if tanda == "tanda2":

            st.markdown("---")
            st.subheader("Comparación del ruido entre irradiaciones")

            datos_comparacion = (
                proc_ruido.obtener_comparacion_ruido_crudo(
                    die=die
                )
            )

            for corr in [10, 100]:

                if datos_comparacion[corr]:

                    graficos.graficar_curvas(
                        titulo=(
                            f"Comparación de ruido crudo - "
                            f"{die} - FFC2 @ {corr} µA"
                        ),
                        dict_datos=datos_comparacion[corr],
                        xlabel="Tiempo desde inicio del recorte [s]",
                        ylabel="ΔVGS [mV]",
                        modo="markers",
                        template=template
                    )

                else:

                    st.info(
                        f"No hay datos disponibles para {corr} µA."
                    )


    elif opcion == "Temperatura":
        st.markdown("---")
        st.header("Análisis de Coeficiente Térmico")

        die = st.selectbox("Seleccionar DIE", options=["DIE4", "DIE19"])
        postrad = st.selectbox("Seleccionar postrad", options=["0", "1", "2", "3", "4"])
        if postrad=="0":
            fecha="2026-08-28"
        elif postrad=="1":
            fecha="2026-09-18"
        elif postrad=="2":
            fecha="2026-10-02"
        elif postrad=="3":
            fecha="2026-10-09"
        elif postrad=="4":
            fecha="2026-12-04"            
        else:
            fecha="**"

        seleccion_m = st.selectbox(
            "Seleccionar medición",
            options=["Última disponible", "M1", "M2", "M3"],
            index=0,
            key="medicion_temperatura"
        )

        medicion = (
            None if seleccion_m == "Última disponible"
            else int(seleccion_m[1:])
        )


        datos_temp_fox = proc_temp.obtener_analisis_temperatura_v2(
            DISPOS, 
            TEMPERATURAS, 
            die=die,
            es_std=False,
            fecha=fecha,
            medicion=medicion
        )

        graficos.graficar_curvas(
            titulo="Curvas de Transferencia vs Temperatura (@ VD = 5V)",
            dict_datos=datos_temp_fox["iv_vs_t"],
            xlabel=r"$\text{Tensión }V_{GS}\text{ [V]}$",
            ylabel=r"$\text{Corriente }I_D\text{ [}\mu\text{A]}$",
            modo="markers",
            template=template
        )

        st.subheader("Comparación de curvas de transferencia")

        semilog_iv = st.checkbox(
            "Escala semilogarítmica",
            value=True,
            key="semilog_iv_temp"
        )

        graficos.graficar_curvas(
            titulo="Curvas de Transferencia vs Temperatura (@ VD = 5V)",
            dict_datos=datos_temp_fox["iv_vs_t"],
            xlabel=r"$\text{Tensión }V_{GS}\text{ [V]}$",
            ylabel=r"$\text{Corriente }I_D\text{ [}\mu\text{A]}$",
            modo="lines",
            template=template,
            logy=semilog_iv
        )       


        graficos.graficar_curvas(
            titulo=r"$\text{Verificación de Linealidad: }V_{GS}\text{ vs Temperatura (a }I_D\text{ fija)}$",
            dict_datos=datos_temp_fox["vgs_vs_t_fijo"],
            xlabel=r"$\text{Temperatura [°C]}$",
            ylabel=r"$\text{Tensión }V_{GS}\text{ [V]}$",
            modo='markers+lines',
            template=template
        )
        
        graficos.graficar_curvas(
            titulo=r"$\text{Coeficiente Térmico (}\alpha\text{) vs Corriente }I_D$",
            dict_datos=datos_temp_fox["alpha_vs_i"],
            xlabel=r"$\text{Corriente }I_D\text{ [}\mu\text{A]}$",
            ylabel=r"$\text{Coeficiente Térmico }\alpha_V\text{ [mV/°C]}$",
            modo='markers',
            logx=True,
            template=template
        )


        st.markdown("---")
        st.subheader("Evolución del Coeficiente Térmico")

        en_dosis = st.checkbox(
            "Graficar en función de dosis acumulada?",
            value=False,
            key="dosis_alpha"
        )

        corrientes_alpha = st.multiselect(
            "Corrientes de polarización:",
            options=CORRIENTES,
            default=[10],
            key="corrientes_alpha"
        )

        postrad_por_fecha = {
            "2026-08-28": 0,
            "2026-09-18": 8,
            "2026-10-02": 16,
            "2026-10-09": 24,
            "2026-12-04": 32
        }

        datos_alpha_evo = proc_temp.obtener_evolucion_coeficiente_termico(
            lista_dispositivos=DISPOS,
            lista_temperaturas=TEMPERATURAS,
            corrientes=corrientes_alpha,
            postrad_por_fecha=postrad_por_fecha,
            die=die,
            en_dosis=en_dosis
        )

        if datos_alpha_evo:
            graficos.graficar_curvas(
                titulo=f"Evolución del Coeficiente Térmico - {die}",
                dict_datos=datos_alpha_evo,
                xlabel="Dosis acumulada [Gy]" if en_dosis
                       else "Tiempo de irradiación [min]",
                ylabel=r"$\text{Coeficiente Térmico }\alpha_V\text{ [mV/°C]}$",
                modo="markers",
                template=template
            )
        else:
            st.info("No hay datos disponibles para graficar.")


        st.markdown("---")
        st.subheader("Evolución del ZTC")

        en_dosis_ztc = st.checkbox(
            "Graficar ZTC en función de dosis acumulada?",
            value=False,
            key="dosis_ztc"
        )

        datos_ztc = proc_temp.obtener_evolucion_ztc(
            lista_dispositivos=DISPOS,
            lista_temperaturas=TEMPERATURAS,
            postrad_por_fecha=postrad_por_fecha,
            die=die,
            en_dosis=en_dosis_ztc
        )

        if datos_ztc:
            graficos.graficar_curvas(
                titulo=f"Evolución del ZTC - {die}",
                dict_datos=datos_ztc,
                xlabel="Dosis acumulada [Gy]" if en_dosis_ztc
                       else "Tiempo de irradiación [min]",
                ylabel=r"$I_{ZTC}\text{ [}\mu\text{A]}$",
                modo="markers",
                template=template
            )
        else:
            st.info("No se encontraron cruces por cero únicos.")

        st.markdown("---")
        st.subheader("Comparación térmica entre campañas")

        disp_comparacion = st.selectbox(
            "Seleccionar dispositivo",
            options=DISPOS,
            index=1,
            key="disp_comparacion"
        )

        corriente_comparacion = st.selectbox(
            "Corriente de polarización [µA]",
            options=CORRIENTES,
            index=2,
            key="corr_comparacion"
        )

        datos_comparacion = {}

        for fecha_campana, nro_postrad in postrad_por_fecha.items():

            datos_temp = proc_temp.obtener_analisis_temperatura_v2(
                [disp_comparacion],
                TEMPERATURAS,
                die=die,
                es_std=False,
                fecha=fecha_campana,
                medicion=medicion
            )

            curvas = datos_temp["vgs_vs_t_fijo"]

            etiqueta = f"{disp_comparacion} @ {float(corriente_comparacion)} µA"

            for tipo in ["Medido", "Fit"]:

                clave = f"{etiqueta} ({tipo})"

                if clave in curvas:
                    datos_comparacion[f"Postrad {nro_postrad} ({tipo})"] = curvas[clave]

        if datos_comparacion:
            graficos.graficar_curvas(
                titulo=f"Comparación térmica - {die} - {disp_comparacion} @ {corriente_comparacion} µA",
                dict_datos=datos_comparacion,
                xlabel="Temperatura [°C]",
                ylabel=r"$V_{GS}\text{ [V]}$",
                modo="markers+lines",
                template=template
            )
        else:
            st.info("No hay datos disponibles.")
        st.subheader("Comparación térmica normalizada")

        datos_normalizados = {}

        for nro_postrad in postrad_por_fecha.values():

            clave_medido = f"Postrad {nro_postrad} (Medido)"

            if clave_medido not in datos_comparacion:
                continue

            x_medido = np.asarray(datos_comparacion[clave_medido]["x"])
            y_medido = np.asarray(datos_comparacion[clave_medido]["y"])

            idx_ref = np.where(x_medido == 30)[0]

            if len(idx_ref) == 0:
                continue

            referencia = y_medido[idx_ref[0]]

            for tipo in ["Medido", "Fit"]:

                clave = f"Postrad {nro_postrad} ({tipo})"

                if clave in datos_comparacion:

                    datos_normalizados[clave] = {
                        "x": datos_comparacion[clave]["x"],
                        "y": np.asarray(datos_comparacion[clave]["y"]) - referencia
                    }

        if datos_normalizados:
            graficos.graficar_curvas(
                titulo=f"Comparación térmica normalizada - {die} - {disp_comparacion} @ {corriente_comparacion} µA",
                dict_datos=datos_normalizados,
                xlabel="Temperatura [°C]",
                ylabel=r"$\Delta V_{GS}\text{ [V]}$",
                modo="markers+lines",
                template=template
            )
        else:
            st.info("No hay datos disponibles para normalizar.")

    # =====================================================================
    # SECCIÓN: HORNEADO
    # =====================================================================
    elif opcion == "Horneado":

        st.markdown("---")
        st.header("Análisis de horneado")

        die = st.selectbox(
            "Seleccionar DIE",
            options=["DIE4", "DIE19"],
            index=1,
            key="die_horneado"
        )

        dispositivos = st.multiselect(
            "Seleccionar dispositivos",
            options=DISPOS,
            default=["FFC1"],
            key="disp_horneado"
        )

        step = st.selectbox(
            "Paso de tensión [mV]",
            options=[100, 500],
            index=0,
            key="step_horneado"
        )

        corrientes = st.multiselect(
            "Corrientes de polarización [µA]",
            options=CORRIENTES,
            default=[10],
            key="corr_horneado"
        )

        semilog = st.checkbox(
            "Escala semilogarítmica",
            value=True,
            key="semilog_horneado"
        )

        en_tiempo = st.checkbox(
            "Graficar en función del tiempo acumulado",
            value=False,
            key="tiempo_horneado"
        )

        datos_horneado = proc_horneado.obtener_datos_horneado(
            lista_dispositivos=dispositivos,
            corrientes=corrientes,
            die=die,
            step=step,
            medicion=1,
            en_tiempo=en_tiempo
        )

        # Gráfico 1: Curvas de transferencia

        st.subheader("Curvas de transferencia")

        if datos_horneado["curvas_iv"]:

            graficos.graficar_curvas(
                titulo=f"Curvas de transferencia - Horneado - {die}",
                dict_datos=datos_horneado["curvas_iv"],
                xlabel=r"$V_{GS}\text{ [V]}$",
                ylabel=r"$|I_D|\text{ [}\mu\text{A]}$",
                modo="lines",
                logy=semilog,
                template=template
            )

        else:
            st.info("No hay curvas disponibles.")

        # Gráfico 2: Evolución de VGS

        st.subheader("Evolución durante el horneado")

        if datos_horneado["evolucion_vgs"]:

            graficos.graficar_curvas(
                titulo=f"Evolución de VGS - Horneado - {die}",
                dict_datos=datos_horneado["evolucion_vgs"],
                xlabel=(
                    "Tiempo acumulado de horneado [min]"
                    if en_tiempo
                    else "Etapa de horneado"
                ),
                ylabel=r"$V_{GS}\text{ [V]}$",
                modo="markers+lines",
                template=template
            )

        else:
            st.info("No hay datos disponibles para interpolar.")

    # =====================================================================
    # SECCIÓN 6: RESUMEN
    # =====================================================================
    elif opcion == "Resumen":
        st.markdown("---")
        st.image("martillo.png", width="stretch")

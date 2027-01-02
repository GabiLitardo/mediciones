# graficos.py
import numpy as np
import streamlit as st
import plotly.graph_objects as go
import plotly.io as pio

COLORES_DISPOSITIVOS = {"PFGIW1": "#1f77b4", "PFGIW2": "#ff7f0e", "PFGIP2": "#2ca02c"}

def _renderizar_grafico(fig_ply, titulo, xaxis_kwargs=None, yaxis_kwargs=None, template="plotly_dark", **layout_kwargs):
    xaxis = dict(showgrid=False, showline=False, zeroline=False, mirror=True)
    if xaxis_kwargs: 
        xaxis.update(xaxis_kwargs)
    yaxis = dict(showgrid=True, gridcolor="rgba(255, 255, 255, 0.2)", showline=False, zeroline=False, mirror=True)
    if yaxis_kwargs: 
        yaxis.update(yaxis_kwargs)

    fig_ply.update_layout(
        title=titulo, 
        template=template, 
        paper_bgcolor="#0e1117" if template=="plotly_dark" else "white", 
        plot_bgcolor="#0e1117" if template=="plotly_dark" else "white",
        font=dict(color="white"if template=="plotly_dark" else "black"), 
        xaxis=xaxis, 
        yaxis=yaxis, 
        **layout_kwargs
    )
    html = pio.to_html(fig_ply, include_plotlyjs="cdn", include_mathjax="cdn", full_html=False)
    st.iframe(html, height="content")

def graficar_relacion_normalizada(titulo, datos_numerador, datos_sensibilidad, ylabel, factor_escala, template):
    fig = go.Figure()
    for disp, d_sens in datos_sensibilidad.items():
        if datos_numerador and disp in datos_numerador:
            d_num = datos_numerador[disp]
            x_arr = np.array(d_num["x"])
            y_arr = np.array(d_num["y"]) * factor_escala
            
            if len(x_arr) > 0:
                idx = np.argsort(x_arr)
                x_arr, y_arr = x_arr[idx], y_arr[idx]
                idx_s = np.argsort(d_sens["x"])
                x_sens_ord = np.array(d_sens["x"])[idx_s]
                y_sens_ord = np.array(d_sens["y"])[idx_s]

                sens_interp = np.interp(x_arr, x_sens_ord, y_sens_ord)
                
                relacion = y_arr / sens_interp
                color = COLORES_DISPOSITIVOS.get(disp)
                fig.add_trace(go.Scatter(x=x_arr, y=relacion, mode='markers+lines', name=disp, line=dict(color=color)))

    _renderizar_grafico(
        fig, 
        dict(text=titulo, x=0.5, xanchor="center"), 
        xaxis_kwargs=dict(title=r"$\text{Corriente Normalizada }I_{D_{norm}} \text{ [}\mu \text{A]}$"), 
        yaxis_kwargs=dict(title=ylabel),
        template=template
    )

def graficar_curvas(titulo, dict_datos, xlabel, ylabel, modo='markers+lines', logx=False, logy=False, template="plotly_dark"):
    fig = go.Figure()

    for etiqueta, serie in dict_datos.items():
        nombre_str = str(etiqueta)
        es_fit = "(Fit" in nombre_str
        modo_real = 'lines' if es_fit else modo

        # Limpieza estándar de strings
        grupo_base = (
            nombre_str
            .replace(" (Medido)", "")
            .replace(" (Fit)", "")
            .strip()
        )

        # Información adicional al pasar el mouse
        hover_kwargs = {}

        if "tiempo" in serie:
            hover_kwargs = dict(
                customdata=serie["tiempo"],
                hovertemplate=(
                    "Temperatura: %{x:.4f} °C<br>"
                    "Tensión: %{y:.3f} mV<br>"
                    "Tiempo: %{customdata:.2f} s"
                    "<extra>%{fullData.name}</extra>"
                )
            )

        fig.add_trace(go.Scatter(
            x=serie["x"],
            y=serie["y"],
            mode=modo_real,
            name=grupo_base,
            legendgroup=grupo_base,
            showlegend=not es_fit,
            **hover_kwargs
        ))

    _renderizar_grafico(
        fig, titulo,
        xaxis_kwargs=dict(title=xlabel, type="log" if logx else "-"),
        yaxis_kwargs=dict(title=ylabel, type="log" if logy else "-"),
        template=template
    )

def graficar_histograma_ruido(titulo, dict_datos, template):
    """
    Dibuja histogramas consumiendo la estructura plana unificada {"Etiqueta": {"x": ..., "y": ...}}.
    """
    fig = go.Figure()
    for etiqueta, datos in dict_datos.items():
        fig.add_trace(go.Histogram(
            x=datos["y"] * 1000.0, 
            name=etiqueta, 
            opacity=0.5, 
            histnorm='probability density'
        ))
    _renderizar_grafico(
        fig, titulo, 
        xaxis_kwargs=dict(title="Ruido Neto [nA]"), 
        yaxis_kwargs=dict(title="Densidad de Probabilidad"), 
        barmode='overlay',
        template=template
    )
import numpy as np

from lector_archivos import (
    cargar_medicion_horneado,
    cargar_medicion_tanda
)


ETAPAS_HORNEADO = {
    0: {"temp": None, "dt": 0},
    1: {"temp": 200, "dt": 100},
    2: {"temp": 250, "dt": 300},
    3: {"temp": 250, "dt": 900},
    4: {"temp": 300, "dt": 100},
    5: {"temp": 300, "dt": 300},
    6: {"temp": 300, "dt": 900},
    7: {"temp": 350, "dt": 100},
    8: {"temp": 350, "dt": 300}
}


def calcular_tiempo_horneado(etapa):
    tiempo = sum(
        ETAPAS_HORNEADO[i]["dt"]
        for i in range(etapa + 1)
    )

    return tiempo / 60


def obtener_datos_horneado(
    lista_dispositivos,
    corrientes,
    die="DIE19",
    step=100,
    medicion=1,
    en_tiempo=False
):
    curvas_iv = {}
    evolucion_vgs = {}

    for disp in lista_dispositivos:

        curvas = {}

        # Referencia previa al horneado
        datos_ref = cargar_medicion_tanda(
            disp,
            "FOXFET",
            32,
            tanda="tanda2",
            die=die
        )

        if datos_ref is not None:
            curvas[0] = datos_ref

        # Mediciones posteriores al horneado
        for etapa, condiciones in ETAPAS_HORNEADO.items():

            if etapa == 0:
                continue

            datos = cargar_medicion_horneado(
                disp=disp,
                etapa=etapa,
                temp=condiciones["temp"],
                dt=condiciones["dt"],
                step=step,
                die=die,
                medicion=medicion
            )

            if datos is not None:
                curvas[etapa] = datos

        # Curvas de transferencia
        for etapa, datos in curvas.items():

            datos = np.atleast_2d(datos)
            datos = datos[np.isfinite(datos).all(axis=1)]

            if len(datos) < 2:
                continue

            vg = datos[:, 0]
            id_abs = np.abs(datos[:, 1])

            indices = np.argsort(vg)

            if etapa == 0:
                etiqueta = f"{disp} - B00 (Postrad 32)"
            else:
                temp = ETAPAS_HORNEADO[etapa]["temp"]
                dt = ETAPAS_HORNEADO[etapa]["dt"]

                etiqueta = (
                    f"{disp} - B{etapa:02d} "
                    f"({temp}°C, {dt}s)"
                )

            curvas_iv[etiqueta] = {
                "x": vg[indices],
                "y": id_abs[indices] * 1e6
            }

        # Evolución de VGS a corriente constante
        for corriente in corrientes:

            valores_x = []
            valores_vgs = []

            i_target = corriente * 1e-6

            for etapa, datos in curvas.items():

                datos = np.atleast_2d(datos)
                datos = datos[np.isfinite(datos).all(axis=1)]

                if len(datos) < 2:
                    continue

                vg = datos[:, 0]
                id_abs = np.abs(datos[:, 1])

                if not id_abs.min() <= i_target <= id_abs.max():
                    continue

                indices = np.argsort(id_abs)

                vgs = np.interp(
                    i_target,
                    id_abs[indices],
                    vg[indices]
                )

                x = (
                    calcular_tiempo_horneado(etapa)
                    if en_tiempo
                    else etapa
                )

                valores_x.append(x)
                valores_vgs.append(vgs)

            if valores_x:
                evolucion_vgs[f"{disp} @ {corriente} µA"] = {
                    "x": np.array(valores_x),
                    "y": np.array(valores_vgs)
                }

    return {
        "curvas_iv": curvas_iv,
        "evolucion_vgs": evolucion_vgs
    }
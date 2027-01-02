
from pathlib import Path
import numpy as np
from config_ruido import RECORTES_RUIDO


RAIZ = Path(__file__).resolve().parent.parent

DESTINO = RAIZ / "ruido_procesado" / "tanda2"

APLICAR_CAMBIOS = True


def recortar_mediciones():

    total_correctos = 0
    total_errores = 0

    for clave, intervalos in RECORTES_RUIDO.items():

        die, postrad, medicion, corriente = clave

        patron = (
            f"MOSISV72M_{die}_FFC2_VD=-5_RUIDO"
            f"_postrad{postrad}"
            f"_Id={corriente}uA"
            f"_VG=*V"
            f"_M{medicion}_tanda2.txt"
        )

        archivos = [
            archivo
            for archivo in RAIZ.rglob(patron)
            if "ruido_procesado" not in archivo.parts
            and ".venv" not in archivo.parts
        ]

        if len(archivos) != 1:

            print(f"ERROR: {clave}")
            print(f"Archivos encontrados: {len(archivos)}")

            total_errores += 1
            continue

        archivo = archivos[0]

        datos = np.genfromtxt(
            archivo,
            delimiter="\t",
            skip_header=5,
            usecols=(0, 1, 2),
            encoding="cp1252"
        )

        datos = np.atleast_2d(datos)

        tiempo = datos[:, 0]

        mascara = np.zeros(len(tiempo), dtype=bool)

        for inicio, fin in intervalos:

            if fin is None:
                mascara |= tiempo >= inicio
            else:
                mascara |= (
                    (tiempo >= inicio) &
                    (tiempo <= fin)
                )

        mascara &= np.all(np.isfinite(datos), axis=1)

        datos_recortados = datos[mascara]

        for inicio, fin in intervalos:
            tramo = datos_recortados[
                (datos_recortados[:, 0] >= inicio) &
                (datos_recortados[:, 0] <= (
                    np.inf if fin is None else fin
                ))
            ]

            if len(tramo) > 0:
                print(
                    f"Intervalo efectivo: "
                    f"{tramo[0, 0]:.2f} - "
                    f"{tramo[-1, 0]:.2f} s | "
                    f"{len(tramo)} muestras"
                )
            else:
                print("ADVERTENCIA: intervalo vacío")

        if len(datos_recortados) < 10:

            print(f"ERROR: pocas muestras en {clave}")

            total_errores += 1
            continue       

        if len(datos_recortados) < 10:

            print(f"ERROR: pocas muestras en {clave}")

            total_errores += 1
            continue

        carpeta_destino = DESTINO / die

        nombre_nuevo = (
            archivo.stem + "_recortado.txt"
        )

        ruta_nueva = carpeta_destino / nombre_nuevo

        porcentaje = (
            100 * len(datos_recortados) / len(datos)
        )

        print("-" * 65)
        print(f"{die} | Postrad {postrad} | M{medicion}")
        print(f"Corriente: {corriente} uA")
        print(f"Intervalos: {intervalos}")
        print(f"Muestras originales: {len(datos)}")
        print(f"Muestras conservadas: {len(datos_recortados)}")
        print(f"Porcentaje conservado: {porcentaje:.2f}%")
        print(f"Destino: {ruta_nueva.relative_to(RAIZ)}")

        if APLICAR_CAMBIOS:

            carpeta_destino.mkdir(
                parents=True,
                exist_ok=True
            )

            np.savetxt(
                ruta_nueva,
                datos_recortados,
                delimiter="\t",
                fmt="%.17g",
                header="Tiempo [s]\tCorriente [A]\tResistencia [Ohm]",
                comments=""
            )

        total_correctos += 1

    print("\n" + "=" * 65)
    print(f"Mediciones correctas: {total_correctos}")
    print(f"Errores: {total_errores}")

    if APLICAR_CAMBIOS:
        print("Archivos recortados generados.")
    else:
        print("SIMULACION: no se modificaron archivos.")


if __name__ == "__main__":
    recortar_mediciones()

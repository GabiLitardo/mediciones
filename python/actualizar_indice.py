
import os
import json
import re
import subprocess
from pathlib import Path
from datetime import datetime

# Ubicación del índice
ROOT = Path(__file__).resolve().parent.parent
INDICE = ROOT / "indice.json"

def es_carpeta_fecha(nombre):
    """Comprueba que el nombre sea una fecha válida YYYY-MM-DD."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", nombre):
        return False

    try:
        datetime.strptime(nombre, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def obtener_carpeta_fecha(ruta):
    """Devuelve la carpeta de fecha que contiene al archivo."""
    partes = Path(ruta).parts

    for i, parte in enumerate(partes):
        if es_carpeta_fecha(parte):
            return Path(*partes[:i + 1]).as_posix()

    return None

def cargar_indice():
    """Carga el índice existente o crea uno vacío."""
    if INDICE.exists():
        with open(INDICE, "r", encoding="utf-8") as f:
            return json.load(f)

    return {}

def buscar_archivos_nuevos():
    """Obtiene los archivos agregados en el último push."""
    before = os.environ.get("BEFORE", "")
    after = os.environ.get("AFTER", "")

    # Si no existe commit anterior, hacer búsqueda completa.
    if not before or set(before) == {"0"}:
        return buscar_todos_los_archivos()

    resultado = subprocess.run(
        [
            "git", "diff",
            "--no-renames",
            "--diff-filter=A",
            "--name-only",
            "-z",
            before,
            after
        ],
        capture_output=True,
        text=True,
        check=True
    )

    archivos = resultado.stdout.split("\0")

    return [
        archivo for archivo in archivos
        if archivo and (ROOT / archivo).is_file()
    ]

def buscar_todos_los_archivos():
    """Busca todos los archivos dentro de carpetas con fecha."""
    archivos = []

    for raiz, directorios, nombres in os.walk(ROOT):
        # No recorrer metadatos de Git.
        directorios[:] = [
            d for d in directorios if d != ".git"
        ]

        for nombre in nombres:
            ruta = Path(raiz) / nombre
            relativa = ruta.relative_to(ROOT).as_posix()

            if obtener_carpeta_fecha(relativa):
                archivos.append(relativa)

    return archivos

def actualizar_indice():
    indice = cargar_indice()

    # Push: solamente archivos nuevos.
    # Ejecución manual: búsqueda completa.
    if os.environ.get("GITHUB_EVENT_NAME") == "push":
        archivos = buscar_archivos_nuevos()
    else:
        archivos = buscar_todos_los_archivos()

    agregados = 0

    for archivo in archivos:
        carpeta = obtener_carpeta_fecha(archivo)

        if carpeta is None:
            continue

        if carpeta not in indice:
            indice[carpeta] = []

        if archivo not in indice[carpeta]:
            indice[carpeta].append(archivo)
            agregados += 1

    if agregados:
        # Ordenar para mantener el JSON organizado.
        indice = {
            carpeta: sorted(set(archivos))
            for carpeta, archivos in sorted(indice.items())
        }

        temporal = INDICE.with_suffix(".tmp")

        with open(temporal, "w", encoding="utf-8") as f:
            json.dump(indice, f, indent=4, ensure_ascii=False)
            f.write("\n")

        temporal.replace(INDICE)

    print(f"Archivos nuevos incorporados: {agregados}")
    print(f"Total de carpetas indexadas: {len(indice)}")

if __name__ == "__main__":
    actualizar_indice()

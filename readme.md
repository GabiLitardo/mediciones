# Mediciones — Trabajo Final / Tesis (LFDM - FIUBA)

Repositorio de mediciones experimentales, scripts de adquisición y procesamiento en Python, documentación de referencia y memoria en LaTeX para el estudio de dispositivos MOS, transistores de compuerta flotante (FG) y FOXFETs sometidos a radiación ionizante y caracterización térmica/ruido.

## Estructura del repositorio

```text
Mediciones/
├── 2026-03-25/ ... 2026-10-09/   # 64 carpetas de mediciones diarias (.ri, .csv, .txt, .png)
├── python/                       # Módulos de procesamiento, análisis y gráficos
│   ├── orquestador.py            # Script principal de ejecución/coordinación
│   ├── lector_archivos.py        # Carga y parseo de mediciones
│   ├── graficos.py               # Utilidades de visualización
│   ├── FG.py                     # Procesamiento de Floating Gate (FG)
│   ├── FOXFET.py                 # Procesamiento de FOXFET
│   ├── proc_evo.py               # Evolución temporal / dosis
│   ├── proc_ruido.py             # Análisis de ruido
│   ├── proc_sens.py              # Cálculo de sensibilidad
│   └── proc_temp.py              # Análisis de temperatura
├── LaTeX/                        # Documento de tesis/informe en LaTeX
│   ├── main.tex                  # Documento principal
│   ├── caratula.tex              # Carátula
│   ├── main.pdf                  # PDF compilado
│   └── img/                      # Figuras exportadas y logos (20 imágenes)
├── keithley2600.py               # Control de SMU Keithley 2600
├── smu_output_4ch.py             # Barridos de salida (4 canales)
├── smu_transfer_4ch.py           # Barridos de transferencia (4 canales)
├── pulsos.py                     # Generación/medición de pulsos
├── Carga_con_pulsos_fijos_*.py   # Rutinas de carga pulsada para FG
├── Carga_pulsada_con_condicion_de_corte_v01.py
├── renombrar_foxfet.py           # Utilidad para renombrar archivos FOXFET
├── requirements.txt              # Dependencias de Python
└── *.pdf / *.docx / *.png        # Papers, planes de tesis, tesis de referencia y logos

# Caracterización de Transistores Floating Gate (FG) y FOXFET

Aplicación web desarrollada en **Streamlit** para el procesamiento, visualización y análisis integral de mediciones experimentales de radiación (dosis total), sensibilidad, ruido y deriva térmica en transistores **Floating Gate (FG)** y **FOXFET** (mediciones Chaves-Litardo).

---

## Estructura del Repositorio

La aplicación utiliza búsquedas dinámicas (`Path.glob`) sobre el directorio raíz para localizar automáticamente las curvas de medición. Se recomienda mantener la siguiente estructura de carpetas y nomenclatura de archivos:

```text
.
├── orquestador.py              # Punto de entrada de la app Streamlit (selector de familia y tema)
├── FG.py                       # Interfaz y vistas para Floating Gates (PFGIW / PFGIP)
├── FOXFET.py                   # Interfaz y vistas para FOXFETs (FFC / FFL / FFS)
├── graficos.py                 # Renderizado de gráficos interactivos con Plotly
├── lector_archivos.py          # Lectura, filtrado por carpeta y matcheo de archivos (.ri, .txt, .csv)
├── proc_evo.py                 # Evolución temporal, conversión a V_FG y fits polinómicos
├── proc_sens.py                # Cálculo de sensibilidad (derivada analítica y por ventana móvil)
├── proc_ruido.py               # Análisis de ruido, PSD (Welch), termistor Steinhart-Hart e interp. I-V
├── proc_temp.py                # Análisis térmico, coeficiente alpha y extracción de ZTC
├── martillo.png                # Imagen utilizada en la vista Resumen de FOXFET
└── <carpetas_de_datos>/        # Carpetas organizadas por fecha o tanda (ej. 2026-08-28/, 2026-09-18/, etc.)
    ├── YYYY-MM-DD/             # Carpetas por fecha para mediciones de temperatura (.csv)
    │   └── *_UTN_{die}_{disp}_{cond}_{temp}_M*.csv
    ├── *.ri                    # Curvas I-V de evolución temporal y de referencia
    └── *.txt                   # Mediciones de ruido en el tiempo
```

---

## Convención de Nombres de Archivos

El módulo `lector_archivos.py` busca los archivos según el tipo de medición:

### 1. Evolución Temporal e I-V de Referencia (`.ri`)
- **Curvas de referencia FG:**
  - `PFGIW1` → `MOSISV72M_DIE4_PMOS_STD2_IV_VD=-4.5V_M1.ri`
  - `PFGIW2`, `PFGIW3`, `PFGIP2` → `MOSISV72M_DIE4_PMOS_STD1_IV_VD=-4.5V_M1.ri`
- **FG Tanda 1:** `MOSISV72M_DIE4_{disp}_VG=0_postrad{nro}_{M1|M2}.ri`
- **FG Tanda 2:** `MOSISV72M_DIE4_{disp}_VG=0_postrad{nro}_{M1|M2}_2.ri`
- **FOXFET:** `MOSISV72M_{die}_{disp}_IV_VD=5V_postrad{nro}_{M1|M2}[_{tanda}].ri`
  - Las primeras mediciones de `tanda2` pueden incluir el sufijo `_tanda2.ri` y las restantes `.ri`.

### 2. Mediciones de Ruido (`.txt`)
- **FG:** `MOSISV72M_{die}_{disp}_VD=-4.5_RUIDO_{corr}u_M1[_LARGA].txt`
- **FOXFET:** `MOSISV72M_{die}_{disp}_VD=-5_RUIDO_Id={corr}u_M1.txt`
  - Para convertir la corriente de ruido a tensión equivalente ($V_{GS}$) en FOXFETs, se interpola linealmente sobre la curva I-V de referencia `postrad59`.

### 3. Mediciones de Temperatura (`.csv`)
Ubicadas dentro de carpetas nombradas por fecha (`YYYY-MM-DD`):
- **FG:** `*_UTN_{die}_{disp}_{corr}u[A]_{temp}_M*.csv`
- **FOXFET / STD:** `*_UTN_{die}_{disp}_VD={5|-5}_{temp}_M*.csv`
  - Si existen múltiples versiones (`_M1`, `_M2`, ...), se selecciona automáticamente la de mayor número.

---

## Instalación y Uso

1. Clonar el repositorio:
   ```bash
   git clone <url-del-repositorio>
   cd <nombre-del-repositorio>
   ```

2. Instalar las dependencias:
   ```bash
   pip install streamlit numpy scipy plotly
   ```

3. Ejecutar la aplicación:
   ```bash
   streamlit run orquestador.py
   ```

---

## Secciones de la Aplicación

- **Evolución temporal:** Corriente de drain $I_D$ y tensión equivalente $V_{FG}$ / $V_{GS}$ en función del tiempo de irradiación o la dosis acumulada (tasa de dosis: $0.18\text{ Gy/min}$).
- **Sensibilidad:** Tasa de cambio absoluta y normalizada mediante derivada analítica del ajuste polinómico y método discreto por ventana móvil.
- **Ruido:** Evolución temporal (corto y largo plazo), resta de deriva térmica mediante ajuste de temperatura (ecuación de Steinhart-Hart), histogramas de distribución y Densidad Espectral de Potencia (PSD) por el método de Welch.
- **Temperatura:** Curvas de transferencia a distintas temperaturas ($30\,^\circ\text{C}$ a $130\,^\circ\text{C}$), extracción de coeficientes térmicos ($\alpha_I$, $\alpha_V$) y estimación de la corriente $I_{ZTC}$ (Zero Temperature Coefficient).
- **Resumen:** Error equivalente por ruido ($\sigma / S$), error térmico equivalente ($|\alpha| / S$) y error total combinado en cuadratura en función de la corriente normalizada.

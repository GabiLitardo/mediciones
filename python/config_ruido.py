# Intervalos de tiempo a conservar [s].
# None indica hasta el final de la medición.
# Clave: (DIE, postrad, medicion, corriente en uA)

RECORTES_RUIDO = {

    # DIE4
    ("DIE4", 8, 1, 10): [(0, 1300)],
    ("DIE4", 8, 1, 100): [(0, 2500), (2710, None)],

    ("DIE4", 16, 1, 10): [(3500, None)],
    ("DIE4", 16, 1, 100): [(0, 6000)],

    ("DIE4", 24, 1, 10): [(3500, None)],
    ("DIE4", 24, 1, 100): [(2500, None)],

    ("DIE4", 32, 1, 10): [(1800, 5500)],
    ("DIE4", 32, 1, 100): [(3500, None)],

    # DIE19
    ("DIE19", 8, 1, 10): [(800, 6500)],
    ("DIE19", 8, 1, 100): [(3500, None)],

    ("DIE19", 8, 2, 10): [(800, None)],
    ("DIE19", 8, 2, 100): [(2000, 6500)],

    ("DIE19", 16, 1, 10): [(1500, 5000)],
    ("DIE19", 16, 1, 100): [(2800, 6200)],

    ("DIE19", 24, 1, 10): [(1000, None)],
    ("DIE19", 24, 1, 100): [(3500, None)],

    ("DIE19", 32, 1, 10): [(4000, None)],
    ("DIE19", 32, 1, 100): [(4800, None)],
}
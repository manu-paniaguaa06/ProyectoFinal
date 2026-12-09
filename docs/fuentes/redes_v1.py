"""Lista unica de componentes y conexiones del diseno HYDRA AI V1.0.

El diagrama de cableado y el esquematico se dibujan a partir de esta lista, y el script
generar_diseno_v1.py comprueba que los dos dibujos produzcan exactamente estas redes.
"""

# ref: (descripcion, valor o modelo, esta en la placa)
COMPONENTES = {
    "U1": ("Tarjeta de desarrollo ESP32 DevKit V1, 30 pines", "ESP32-WROOM-32", True),
    "U2": ("Controlador de motores, breakout", "TB6612FNG", True),
    "U3": ("Módulo de pH con electrodo y conector BNC", "PH014 generico", False),
    "U4": ("Módulo de turbidez con sonda óptica", "3.3 a 5 V, 40 mA", False),
    "U5": ("Módulo de conductividad TDS con sonda", "Solviora TDS", False),
    "U6": ("Sonda de temperatura impermeable, cable de 1 m", "DS18B20", False),
    "U7": ("Módulo de temperatura y humedad ambiental (opcional)", "DHT11", False),
    "J1": ("Bornera de 2 posiciones: alimentación lógica 5 V", "Bornera 5 mm", True),
    "J2": ("Bornera de 2 posiciones: alimentación de motores 5 V", "Bornera 5 mm", True),
    "J3": ("Bornera de 3 posiciones: sensor de pH", "Bornera 5 mm", True),
    "J4": ("Bornera de 3 posiciones: sensor de turbidez", "Bornera 5 mm", True),
    "J5": ("Bornera de 3 posiciones: sensor TDS", "Bornera 5 mm", True),
    "J6": ("Bornera de 3 posiciones: DHT11", "Bornera 5 mm", True),
    "J7": ("Bornera de 3 posiciones: DS18B20", "Bornera 5 mm", True),
    "R1": ("Divisor de pH, resistencia superior", "10 kΩ", True),
    "R2": ("Divisor de pH, resistencia inferior", "15 kΩ", True),
    "R3": ("Divisor de turbidez, resistencia superior", "10 kΩ", True),
    "R4": ("Divisor de turbidez, resistencia inferior", "15 kΩ", True),
    "R5": ("Divisor de TDS, resistencia superior", "10 kΩ", True),
    "R6": ("Divisor de TDS, resistencia inferior", "15 kΩ", True),
    "R7": ("Pull-up del DS18B20", "4.7 kΩ", True),
    "R8": ("Pull-up del DHT11", "10 kΩ", True),
    "R9": ("Pull-down de STBY", "10 kΩ", True),
    "R10": ("Resistencia del LED verde", "470 Ω", True),
    "R11": ("Resistencia del LED azul", "470 Ω", True),
    "R12": ("Resistencia del LED amarillo", "470 Ω", True),
    "C1": ("Desacoplamiento de +5V", "100 nF", True),
    "C2": ("Desacoplamiento de VCC del TB6612FNG", "100 nF", True),
    "C3": ("Filtro de VM, electrolítico", "470 µF", True),
    "C4": ("Desacoplamiento de VM", "100 nF", True),
    "C5": ("Filtro de la entrada de pH", "100 nF", True),
    "C6": ("Filtro de la entrada de turbidez", "100 nF", True),
    "C7": ("Filtro de la entrada de TDS", "100 nF", True),
    "D1": ("LED verde: funcionamiento", "LED 5 mm verde", True),
    "D2": ("LED azul: conexión WiFi", "LED 5 mm azul", True),
    "D3": ("LED amarillo: conexión con la base de datos", "LED 5 mm amarillo", True),
    "SW1": ("Pulsador de 4 terminales", "Pulsador 6 x 6 mm", True),
    "M1": ("Motor izquierdo con caja reductora", "DC 3 a 6 V, 110 RPM", False),
    "M2": ("Motor derecho con caja reductora", "DC 3 a 6 V, 110 RPM", False),
}

# Pines unidos por dentro del propio componente.
UNIONES_INTERNAS = [
    ("U1.GND1", "U1.GND2"),
    ("U2.GND1", "U2.GND2"), ("U2.GND2", "U2.GND3"),
    ("SW1.1", "SW1.2"), ("SW1.3", "SW1.4"),
]

REDES = {
    "+5V": ["J1.1", "U1.VIN", "C1.1", "J3.3", "J4.3", "J5.3", "U3.VCC", "U4.VCC", "U5.VCC"],
    "+3V3": ["U1.3V3", "U2.VCC", "C2.1", "R7.2", "R8.2", "J6.3", "J7.3", "U6.VCC", "U7.VCC"],
    "+5V_MOT": ["J2.1", "U2.VM", "C3.1", "C4.1"],
    "GND": ["J1.2", "J2.2", "U1.GND1", "U1.GND2", "U2.GND1", "U2.GND2", "U2.GND3",
            "C1.2", "C2.2", "C3.2", "C4.2", "C5.2", "C6.2", "C7.2",
            "R2.2", "R4.2", "R6.2", "R9.2", "D1.K", "D2.K", "D3.K", "SW1.3", "SW1.4",
            "J3.2", "J4.2", "J5.2", "J6.2", "J7.2",
            "U3.GND", "U4.GND", "U5.GND", "U6.GND", "U7.GND"],
    "PH_AO": ["J3.1", "U3.AO", "R1.1"],
    "PH_ADC": ["R1.2", "R2.1", "C5.1", "U1.D34"],
    "TURB_AO": ["J4.1", "U4.OUT", "R3.1"],
    "TURB_ADC": ["R3.2", "R4.1", "C6.1", "U1.D32"],
    "TDS_AO": ["J5.1", "U5.A", "R5.1"],
    "TDS_ADC": ["R5.2", "R6.1", "C7.1", "U1.D33"],
    "DHT_DATA": ["J6.1", "U7.DATA", "R8.1", "U1.D22"],
    "DS_DATA": ["J7.1", "U6.DATA", "R7.1", "U1.D4"],
    "AIN1": ["U1.D25", "U2.AIN1"],
    "AIN2": ["U1.D26", "U2.AIN2"],
    "PWMA": ["U1.D27", "U2.PWMA"],
    "BIN1": ["U1.D14", "U2.BIN1"],
    "BIN2": ["U1.D16", "U2.BIN2"],
    "PWMB": ["U1.D17", "U2.PWMB"],
    "STBY": ["U1.D13", "U2.STBY", "R9.1"],
    "MOT_A1": ["U2.AO1", "M1.1"],
    "MOT_A2": ["U2.AO2", "M1.2"],
    "MOT_B1": ["U2.BO1", "M2.1"],
    "MOT_B2": ["U2.BO2", "M2.2"],
    "LED_VERDE": ["U1.D18", "R10.1"],
    "LED_VERDE_A": ["R10.2", "D1.A"],
    "LED_AZUL": ["U1.D19", "R11.1"],
    "LED_AZUL_A": ["R11.2", "D2.A"],
    "LED_AMARILLO": ["U1.D23", "R12.1"],
    "LED_AMARILLO_A": ["R12.2", "D3.A"],
    "BOTON": ["U1.D21", "SW1.1", "SW1.2"],
}


def _revisar():
    vistos = {}
    for red, pines in REDES.items():
        for p in pines:
            if p in vistos:
                raise ValueError(f"{p} esta en {vistos[p]} y en {red}")
            vistos[p] = red
            if p.split(".")[0] not in COMPONENTES:
                raise ValueError(f"{p}: componente desconocido")
    return vistos


RED_DE_PIN = _revisar()

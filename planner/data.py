"""Dados de preços, clima e roteiro (Toronto, julho/2026). Ver SOURCES."""

ATTRACTIONS = {
    "cn_tower": {"name": "CN Tower", "price": 47, "hours": 1.5, "rating": 4.6,
                 "tags": ["turismo"], "indoor": True},
    "ripleys": {"name": "Ripley's Aquarium", "price": 40, "hours": 2.0, "rating": 4.6,
                "tags": ["turismo", "natureza"], "indoor": True},
    "rom": {"name": "Royal Ontario Museum", "price": 26, "hours": 2.5, "rating": 4.6,
            "tags": ["museus"], "indoor": True},
    "casa_loma": {"name": "Casa Loma", "price": 30, "hours": 2.0, "rating": 4.6,
                  "tags": ["turismo", "museus"], "indoor": True},
    "ago": {"name": "Art Gallery of Ontario (AGO)", "price": 30, "hours": 2.0, "rating": 4.6,
            "tags": ["museus"], "indoor": True},
    "islands": {"name": "Toronto Islands (balsa)", "price": 9, "hours": 4.0, "rating": 4.8,
                "tags": ["natureza", "turismo"], "indoor": False},
    "high_park": {"name": "High Park", "price": 0, "hours": 2.5, "rating": 4.7,
                  "tags": ["natureza"], "indoor": False},
    "st_lawrence": {"name": "St. Lawrence Market", "price": 0, "hours": 1.5, "rating": 4.7,
                    "tags": ["gastronomia", "turismo"], "indoor": True},
    "kensington": {"name": "Kensington Market", "price": 0, "hours": 1.5, "rating": 4.7,
                   "tags": ["gastronomia", "natureza"], "indoor": False},
    "distillery": {"name": "Distillery District", "price": 0, "hours": 2.0, "rating": 4.7,
                   "tags": ["turismo", "gastronomia"], "indoor": False},
    "graffiti": {"name": "Graffiti Alley", "price": 0, "hours": 1.0, "rating": 4.5,
                 "tags": ["turismo"], "indoor": False},
    "bluffs": {"name": "Scarborough Bluffs", "price": 0, "hours": 3.0, "rating": 4.6,
               "tags": ["natureza"], "indoor": False},
}

CITYPASS_PRICE = 147  # CAD c/ HST, cobre CN Tower + Ripley's + ROM + Casa Loma + 1
CITYPASS_COVERS = {"cn_tower", "ripleys", "rom", "casa_loma"}

DAY_TRIPS = {
    "niagara": {"name": "Niagara Falls (tour c/ cruzeiro)", "price": 99, "rating": 4.8,
                "overnight": False},
    "niagara_otl": {"name": "Niagara-on-the-Lake (vinícolas)", "price": 120, "rating": 4.7,
                    "overnight": False},
    "ottawa": {"name": "Ottawa (VIA Rail, 1 pernoite)", "price": 100, "rating": 4.6,
               "overnight": True},
    "montreal": {"name": "Montreal (VIA Rail, 2 pernoites)", "price": 110, "rating": 4.7,
                 "overnight": True},
}

TRANSPORT = {  # CAD
    "ttc_single": 3.35, "ttc_daypass": 13.50,
    "up_express_presto": 9.25, "uber_airport": 50,
}

# Faixa diária de alimentação por estilo (CAD)
FOOD_BUDGET = {
    "economico": (30, 45),
    "medio": (50, 80),
    "luxo": (120, 200),
}
TRANSPORT_DAILY = {"economico": 7, "medio": 11, "luxo": 30}
EMERGENCY_PCT = 0.15
HST = 0.13      # imposto não incluso nos preços de etiqueta
TIP = 0.18      # gorjeta média em restaurantes

WEATHER_JULY = {
    "high_c": 27, "low_c": 16, "rain_days": 9, "rain_mm": "53–70",
    "sun_hours": 9, "humidity": 82,
    "pack": ["Roupas leves + protetor solar + óculos de sol",
             "Casaco leve para noites/ar-condicionado",
             "Capa de chuva fina ou guarda-chuva dobrável",
             "Tênis confortável (muita caminhada)",
             "Roupa de banho (Islands / Niagara)"],
}

# Ordem de prioridade de atrações por interesse
INTEREST_MAP = {
    "turismo": ["cn_tower", "casa_loma", "islands", "distillery", "graffiti"],
    "natureza": ["islands", "high_park", "bluffs", "kensington"],
    "museus": ["rom", "ago", "casa_loma"],
    "gastronomia": ["st_lawrence", "kensington", "distillery"],
}

# Roteiro base (sequência de chaves) que cresce conforme os dias.
# Chaves entre "__" são bate-voltas (DAY_TRIPS); as demais são ATTRACTIONS.
ITINERARY_TEMPLATE = [
    ("Dia 1 — Downtown & Waterfront", ["cn_tower", "ripleys", "st_lawrence", "distillery"]),
    ("Dia 2 — Natureza & Vistas", ["islands", "casa_loma", "kensington"]),
    ("Dia 3 — Cultura & Compras", ["rom", "graffiti", "kensington"]),
    ("Dia 4 — Bate-volta", ["__niagara__"]),
    ("Dia 5 — Parques & bairros alternativos", ["high_park", "ago"]),
    ("Dia 6 — Bate-volta longo", ["__ottawa__"]),
    ("Dia 7 — Ottawa (museus)", ["__ottawa__"]),
    ("Dia 8 — Viagem", ["__montreal__"]),
    ("Dia 9 — Montreal", ["__montreal__"]),
    ("Dia 10 — Montreal/retorno", ["__montreal__"]),
    ("Dia 11 — Natureza alternativa", ["bluffs"]),
    ("Dia 12 — Compras / dia livre", []),
    ("Dia 13 — Região de Niagara", ["__niagara_otl__"]),
    ("Dia 14 — Dia livre / favoritos", []),
]

SOURCES = [
    "Câmbio: Wise, XE, Investing.com",
    "Atrações: cntower.ca, citypass.com/toronto, casaloma.ca, rom.on.ca",
    "Transporte: ttc.ca, upexpress.com",
    "Bate-volta: airlinktours.ca, viarail.ca",
    "Comida/custos: budgetyourtrip.com, expatistan.com",
    "Clima: weatherspark.com, weather2travel.com",
]

DURATION_UNITS = {"dias": 1, "semanas": 7, "meses": 30, "anos": 365}

# Conjuntos de validação (derivados dos dados acima)
VALID_STYLES = set(FOOD_BUDGET)
VALID_INTERESTS = set(INTEREST_MAP)
VALID_CURRENCIES = {"CAD", "BRL", "USD"}

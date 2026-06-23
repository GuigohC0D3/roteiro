"""Parâmetros genéricos de planejamento (independentes de destino)."""

# Gasto diário em solo por estilo, em USD/pessoa (convertido p/ moeda do usuário).
STYLE_DAILY_USD = {
    "economico": {"food": 30, "transport": 8, "activities": 12},
    "medio": {"food": 65, "transport": 15, "activities": 35},
    "luxo": {"food": 150, "transport": 45, "activities": 90},
}

# Diária de hotel estimada por estilo (USD por quarto/noite).
HOTEL_NIGHT_USD = {"economico": 40, "medio": 110, "luxo": 320}

# Estimativa de voo: preço-base só ida = BASE + dist_km * RATE (USD, classe econ.).
FLIGHT_BASE_USD = 40
FLIGHT_PER_KM_USD = 0.10
FLIGHT_ROUNDTRIP_MULT = 1.9
FLIGHT_STYLE_MULT = {"economico": 1.0, "medio": 1.5, "luxo": 3.6}

# Atrações por dia conforme o ritmo da viagem.
ATTRACTIONS_PER_DAY = {"economico": 3, "medio": 3, "luxo": 2}

EMERGENCY_PCT = 0.15

VALID_CURRENCIES = ["BRL", "USD", "EUR", "GBP", "CAD", "AUD", "JPY", "MXN"]
VALID_STYLES = list(STYLE_DAILY_USD)
VALID_INTERESTS = ["turismo", "natureza", "museus", "gastronomia", "historia"]

INTEREST_LABELS = {
    "turismo": "Turismo & pontos icônicos",
    "natureza": "Natureza, praias & parques",
    "museus": "Museus & cultura",
    "gastronomia": "Gastronomia & mercados",
    "historia": "História & monumentos",
}

# Código IATA das principais cidades (para deep-links de voo). chave = minúsculas.
CITY_IATA = {
    "sao paulo": "SAO", "são paulo": "SAO", "rio de janeiro": "RIO",
    "brasilia": "BSB", "brasília": "BSB", "salvador": "SSA",
    "recife": "REC", "fortaleza": "FOR", "porto alegre": "POA",
    "belo horizonte": "CNF", "curitiba": "CWB", "manaus": "MAO",
    "buenos aires": "BUE", "santiago": "SCL", "lima": "LIM",
    "bogota": "BOG", "bogotá": "BOG", "mexico city": "MEX",
    "cidade do mexico": "MEX", "cancun": "CUN", "cancún": "CUN",
    "new york": "NYC", "nova york": "NYC", "los angeles": "LAX",
    "miami": "MIA", "orlando": "MCO", "chicago": "CHI",
    "san francisco": "SFO", "las vegas": "LAS", "toronto": "YTO",
    "vancouver": "YVR", "montreal": "YMQ", "london": "LON",
    "londres": "LON", "paris": "PAR", "madrid": "MAD",
    "barcelona": "BCN", "lisbon": "LIS", "lisboa": "LIS",
    "porto": "OPO", "rome": "ROM", "roma": "ROM", "milan": "MIL",
    "milao": "MIL", "milão": "MIL", "amsterdam": "AMS",
    "amsterdã": "AMS", "berlin": "BER", "berlim": "BER",
    "munich": "MUC", "frankfurt": "FRA", "zurich": "ZRH",
    "vienna": "VIE", "viena": "VIE", "prague": "PRG",
    "praga": "PRG", "dublin": "DUB", "tokyo": "TYO",
    "toquio": "TYO", "tóquio": "TYO", "osaka": "OSA",
    "seoul": "SEL", "beijing": "BJS", "pequim": "BJS",
    "shanghai": "SHA", "xangai": "SHA", "hong kong": "HKG",
    "bangkok": "BKK", "singapore": "SIN", "singapura": "SIN",
    "dubai": "DXB", "doha": "DOH", "istanbul": "IST",
    "istambul": "IST", "sydney": "SYD", "melbourne": "MEL",
    "cape town": "CPT", "cidade do cabo": "CPT", "cairo": "CAI",
}

SOURCES = [
    "Atrações e geocoding: OpenStreetMap (Nominatim + Overpass)",
    "Voos: links Google Flights / Skyscanner / Kayak (preço ao vivo no site)",
    "Hotéis: links Booking.com / Airbnb / Google Hotels",
    "Câmbio: open.er-api.com",
    "Estimativas de preço: heurística por distância/estilo (aproximada)",
]

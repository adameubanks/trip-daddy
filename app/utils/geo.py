EUROPE_COUNTRIES = {
    "AD", "AL", "AT", "BA", "BE", "BG", "BY", "CH", "CY", "CZ", "DE", "DK",
    "EE", "ES", "FI", "FR", "GB", "GR", "HR", "HU", "IE", "IS", "IT", "LI",
    "LT", "LU", "LV", "MC", "MD", "ME", "MK", "MT", "NL", "NO", "PL", "PT",
    "RO", "RS", "SE", "SI", "SK", "SM", "UA", "VA", "XK"
}

SOUTH_AMERICA_COUNTRIES = {
    "AR", "BO", "BR", "CL", "CO", "EC", "FK", "GF", "GY", "PE", "PY", "SR",
    "UY", "VE"
}


def classify_region(country_code, state=None):
    if country_code in EUROPE_COUNTRIES or country_code in SOUTH_AMERICA_COUNTRIES:
        return "EU_SA"

    return "OTHER"

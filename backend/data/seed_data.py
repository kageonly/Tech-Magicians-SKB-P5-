"""Seed: Known plastic debris observations in world oceans.
Coordinates curated from published research (The Ocean Cleanup GPGP surveys,
Lebreton et al. 2018; NOAA MDMAP; Eriksen et al. 2014 global plastic study;
Cozar et al. ocean plastic surveys). Each point represents an observed
concentration (items per km^2) from peer-reviewed or agency sources.

Values are representative/approximate. The MVP uses these as seed debris markers.
"""

DEBRIS_OBSERVATIONS = [
    # --- North Pacific Gyre / Great Pacific Garbage Patch ---
    {"lat": 32.0, "lon": -145.0, "density_km2": 5100, "source": "Lebreton 2018", "note": "GPGP core"},
    {"lat": 34.0, "lon": -140.0, "density_km2": 3800, "source": "Lebreton 2018", "note": "GPGP NE"},
    {"lat": 30.0, "lon": -150.0, "density_km2": 2900, "source": "Lebreton 2018", "note": "GPGP SW"},
    {"lat": 36.0, "lon": -155.0, "density_km2": 2100, "source": "Lebreton 2018", "note": "GPGP NW"},
    {"lat": 28.0, "lon": -142.0, "density_km2": 1800, "source": "Ocean Cleanup", "note": "Subtropical"},
    {"lat": 38.0, "lon": -148.0, "density_km2": 1500, "source": "Ocean Cleanup", "note": "North edge"},
    {"lat": 26.0, "lon": -137.0, "density_km2": 950, "source": "Eriksen 2014", "note": "South edge"},
    {"lat": 40.0, "lon": -160.0, "density_km2": 680, "source": "Eriksen 2014", "note": "Trail"},

    # --- North Atlantic Gyre ---
    {"lat": 30.0, "lon": -55.0, "density_km2": 1400, "source": "Law 2010", "note": "Sargasso accumulation"},
    {"lat": 33.0, "lon": -60.0, "density_km2": 1100, "source": "Law 2010", "note": "N Atlantic core"},
    {"lat": 28.0, "lon": -48.0, "density_km2": 820, "source": "Cozar 2014", "note": "East Sargasso"},
    {"lat": 36.0, "lon": -50.0, "density_km2": 560, "source": "Cozar 2014", "note": "Gulf Stream edge"},
    {"lat": 25.0, "lon": -65.0, "density_km2": 420, "source": "Eriksen 2014", "note": "Caribbean approach"},

    # --- South Atlantic Gyre ---
    {"lat": -30.0, "lon": -20.0, "density_km2": 620, "source": "Cozar 2014", "note": "S Atlantic core"},
    {"lat": -35.0, "lon": -15.0, "density_km2": 480, "source": "Cozar 2014", "note": "S Atlantic SE"},
    {"lat": -25.0, "lon": -25.0, "density_km2": 310, "source": "Eriksen 2014", "note": "N edge"},

    # --- South Pacific Gyre ---
    {"lat": -30.0, "lon": -110.0, "density_km2": 540, "source": "Eriksen 2014", "note": "S Pacific core"},
    {"lat": -35.0, "lon": -105.0, "density_km2": 410, "source": "Eriksen 2014", "note": "S Pacific SE"},
    {"lat": -28.0, "lon": -120.0, "density_km2": 290, "source": "Cozar 2014", "note": "S Pacific W"},

    # --- Indian Ocean Gyre ---
    {"lat": -30.0, "lon": 80.0, "density_km2": 760, "source": "Cozar 2014", "note": "Indian Ocean core"},
    {"lat": -25.0, "lon": 70.0, "density_km2": 520, "source": "Eriksen 2014", "note": "Indian Ocean N"},
    {"lat": -35.0, "lon": 90.0, "density_km2": 380, "source": "Eriksen 2014", "note": "Indian Ocean S"},

    # --- Coastal hotspots (river outflows, high-density regions) ---
    {"lat": 22.5, "lon": 113.5, "density_km2": 9800, "source": "Lebreton 2017", "note": "Pearl River mouth, China"},
    {"lat": 31.0, "lon": 122.0, "density_km2": 11200, "source": "Lebreton 2017", "note": "Yangtze River outflow"},
    {"lat": 14.5, "lon": 121.0, "density_km2": 7400, "source": "Jambeck 2015", "note": "Manila Bay, PH"},
    {"lat": -6.1, "lon": 106.9, "density_km2": 6900, "source": "Jambeck 2015", "note": "Jakarta Bay, ID"},
    {"lat": 13.7, "lon": 100.5, "density_km2": 4500, "source": "Jambeck 2015", "note": "Chao Phraya, TH"},
    {"lat": 19.0, "lon": 72.8, "density_km2": 5800, "source": "Jambeck 2015", "note": "Mumbai coastal, IN"},
    {"lat": 6.45, "lon": 3.4, "density_km2": 3800, "source": "Jambeck 2015", "note": "Lagos, NG"},
    {"lat": 30.0, "lon": 31.0, "density_km2": 2200, "source": "Jambeck 2015", "note": "Nile Delta, EG"},
    {"lat": 41.0, "lon": 29.0, "density_km2": 1800, "source": "Eriksen 2014", "note": "Bosphorus, TR"},
    {"lat": 43.7, "lon": 7.3, "density_km2": 1400, "source": "Cozar 2015", "note": "NW Mediterranean"},
    {"lat": 38.0, "lon": 15.5, "density_km2": 1600, "source": "Cozar 2015", "note": "Tyrrhenian Sea"},
    {"lat": 25.8, "lon": -80.1, "density_km2": 1200, "source": "NOAA MDMAP", "note": "Miami coastal"},
    {"lat": 33.7, "lon": -118.3, "density_km2": 1800, "source": "NOAA MDMAP", "note": "LA harbor"},
    {"lat": -23.9, "lon": -43.2, "density_km2": 2100, "source": "Olivatto 2019", "note": "Rio de Janeiro"},
    {"lat": -34.0, "lon": 18.5, "density_km2": 980, "source": "Ryan 2020", "note": "Cape Town coast"},
    {"lat": -33.9, "lon": 151.2, "density_km2": 520, "source": "Hardesty 2017", "note": "Sydney coastal"},
    {"lat": 59.9, "lon": 10.7, "density_km2": 310, "source": "NOAA MDMAP", "note": "Oslo Fjord"},
    {"lat": 55.7, "lon": 12.6, "density_km2": 420, "source": "EEA 2019", "note": "Baltic approach"},

    # --- Arctic (emerging accumulation) ---
    {"lat": 78.0, "lon": 15.0, "density_km2": 145, "source": "Cozar 2017", "note": "Barents sixth gyre"},
    {"lat": 80.0, "lon": 5.0, "density_km2": 92, "source": "Cozar 2017", "note": "Fram Strait"},

    # --- Bay of Bengal / Indian Subcontinent ---
    {"lat": 22.3, "lon": 88.3, "density_km2": 8200, "source": "Lebreton 2017", "note": "Ganges-Brahmaputra"},
    {"lat": 16.0, "lon": 82.3, "density_km2": 4300, "source": "Jambeck 2015", "note": "Godavari outflow"},

    # --- Gulf of Mexico ---
    {"lat": 28.5, "lon": -89.5, "density_km2": 1700, "source": "NOAA MDMAP", "note": "Mississippi outflow"},
    {"lat": 26.0, "lon": -97.5, "density_km2": 1100, "source": "NOAA MDMAP", "note": "Rio Grande"},
]


# 5 Major ocean gyres (center, approx radius km)
OCEAN_GYRES = [
    {"name": "North Pacific Gyre (GPGP)", "lat": 32.0, "lon": -145.0, "radius_km": 1600, "severity": "critical"},
    {"name": "North Atlantic Gyre", "lat": 32.0, "lon": -55.0, "radius_km": 1200, "severity": "high"},
    {"name": "South Pacific Gyre", "lat": -30.0, "lon": -110.0, "radius_km": 1300, "severity": "high"},
    {"name": "South Atlantic Gyre", "lat": -30.0, "lon": -20.0, "radius_km": 1100, "severity": "moderate"},
    {"name": "Indian Ocean Gyre", "lat": -30.0, "lon": 80.0, "radius_km": 1200, "severity": "high"},
]


# Sensitive coastal zones / MPAs for zone scoring.
# Each zone is a bounding box (lat_min, lon_min, lat_max, lon_max) + priority weight.
SENSITIVE_ZONES = [
    {"id": "gbr", "name": "Great Barrier Reef (AUS)", "lat_min": -24.5, "lat_max": -10.5, "lon_min": 142.5, "lon_max": 154.0, "weight": 10, "category": "reef",
     "contact": {"agency": "Great Barrier Reef Marine Park Authority", "email": "info@gbrmpa.gov.au", "country": "Australia"}},
    {"id": "galapagos", "name": "Galápagos Marine Reserve", "lat_min": -1.7, "lat_max": 1.7, "lon_min": -92.0, "lon_max": -89.0, "weight": 9, "category": "mpa",
     "contact": {"agency": "Galápagos National Park Directorate", "email": "comunicacion@galapagos.gob.ec", "country": "Ecuador"}},
    {"id": "papahanaumokuakea", "name": "Papahānaumokuākea (Hawaii NWI)", "lat_min": 22.5, "lat_max": 28.5, "lon_min": -178.5, "lon_max": -161.0, "weight": 10, "category": "mpa",
     "contact": {"agency": "NOAA Office of National Marine Sanctuaries", "email": "nmspapahanaumokuakea@noaa.gov", "country": "USA"}},
    {"id": "chagos", "name": "Chagos Marine Protected Area", "lat_min": -7.5, "lat_max": -4.5, "lon_min": 70.0, "lon_max": 74.0, "weight": 8, "category": "mpa",
     "contact": {"agency": "British Indian Ocean Territory Administration", "email": "biotadmin@fcdo.gov.uk", "country": "UK"}},
    {"id": "medes", "name": "NW Mediterranean Cetacean Sanctuary", "lat_min": 41.0, "lat_max": 44.0, "lon_min": 4.0, "lon_max": 11.0, "weight": 7, "category": "mpa",
     "contact": {"agency": "ACCOBAMS Secretariat (Pelagos Sanctuary)", "email": "secretariat@accobams.net", "country": "Monaco"}},
    {"id": "gulfmaine", "name": "Gulf of Maine / Stellwagen Bank", "lat_min": 41.8, "lat_max": 44.0, "lon_min": -70.8, "lon_max": -68.0, "weight": 8, "category": "mpa",
     "contact": {"agency": "NOAA Stellwagen Bank National Marine Sanctuary", "email": "stellwagen@noaa.gov", "country": "USA"}},
    {"id": "baja", "name": "Gulf of California (Sea of Cortez)", "lat_min": 22.0, "lat_max": 31.5, "lon_min": -114.5, "lon_max": -107.0, "weight": 8, "category": "biodiversity",
     "contact": {"agency": "CONANP (Mexico Natural Protected Areas)", "email": "contacto@conanp.gob.mx", "country": "Mexico"}},
    {"id": "caribbean", "name": "Mesoamerican Reef", "lat_min": 15.8, "lat_max": 21.5, "lon_min": -88.5, "lon_max": -86.0, "weight": 9, "category": "reef",
     "contact": {"agency": "Healthy Reefs Initiative", "email": "info@healthyreefs.org", "country": "Regional"}},
    {"id": "madeira", "name": "Madeira Marine Park", "lat_min": 32.3, "lat_max": 33.2, "lon_min": -17.4, "lon_max": -16.2, "weight": 6, "category": "mpa",
     "contact": {"agency": "Instituto das Florestas e Conservação da Natureza (Madeira)", "email": "ifcn@madeira.gov.pt", "country": "Portugal"}},
    {"id": "seychelles", "name": "Seychelles Aldabra", "lat_min": -10.5, "lat_max": -9.0, "lon_min": 46.0, "lon_max": 47.5, "weight": 8, "category": "reef",
     "contact": {"agency": "Seychelles Islands Foundation", "email": "info@sif.sc", "country": "Seychelles"}},
    {"id": "greatbear", "name": "Great Bear Sea (BC Canada)", "lat_min": 51.0, "lat_max": 55.0, "lon_min": -130.0, "lon_max": -126.0, "weight": 7, "category": "mpa",
     "contact": {"agency": "Coastal First Nations — Great Bear Initiative", "email": "info@coastalfirstnations.ca", "country": "Canada"}},
    {"id": "ross", "name": "Ross Sea MPA (Antarctica)", "lat_min": -78.0, "lat_max": -65.0, "lon_min": 150.0, "lon_max": 180.0, "weight": 9, "category": "mpa",
     "contact": {"agency": "CCAMLR Secretariat", "email": "ccamlr@ccamlr.org", "country": "International"}},
    {"id": "patagonia", "name": "Patagonian Shelf", "lat_min": -55.0, "lat_max": -40.0, "lon_min": -70.0, "lon_max": -55.0, "weight": 7, "category": "biodiversity",
     "contact": {"agency": "Wildlife Conservation Society — Patagonia", "email": "patagonia@wcs.org", "country": "Argentina"}},
]

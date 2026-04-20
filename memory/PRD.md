# DriftCast PRD

## Original Problem Statement
User requested a Plastic Trajectory Prediction Dashboard ("DriftCast") after rejecting an earlier generic productivity dashboard. Full PRD provided by the user (v1.0 draft) covers:
- Lagrangian drift simulation of ocean plastic debris
- Real ocean current + wind data integration
- Confidence cone / uncertainty envelope
- Interactive world map
- Hotspot accumulation visualization
- Sensitive-zone scoring + cleanup prioritization matrix
- GeoJSON / CSV export

User explicitly requested: "use world map and every plastic that is available in the ocean too".

## Target Users
- Environmental Protection Agencies, Coastal Management Authorities
- NGOs (Ocean Cleanup, Surfrider), oceanographers, climate scientists
- Government emergency response teams

## Architecture
- **Backend**: FastAPI + Motor (MongoDB) + httpx for async API proxies
- **Simulation**: Python Lagrangian particle solver (`services/drift.py`) using real hourly data
- **Ocean data**: Open-Meteo Marine API (ocean_current_velocity, ocean_current_direction) — FREE, no key
- **Wind data**: Open-Meteo Weather API (wind_speed_10m, wind_direction_10m) — FREE, no key
- **Frontend**: React + Leaflet + leaflet.heat + Tailwind + sonner toasts
- **Map tiles**: CartoDB Voyager (free, OSM data)

## Data Seeds
- 46 known plastic observations (curated from Lebreton 2018, Ocean Cleanup, NOAA MDMAP, Jambeck 2015, Cozar 2014, Eriksen 2014)
- 5 major ocean gyres (North/South Pacific, North/South Atlantic, Indian)
- 13 sensitive marine zones (GBR, Galápagos, Papahānaumokuākea, Chagos, Mediterranean Cetacean Sanctuary, Gulf of Maine, Sea of Cortez, Mesoamerican Reef, Madeira, Seychelles, Great Bear Sea, Ross Sea MPA, Patagonian Shelf)

## Implemented Features (Phase 1 + most of Phase 2)
- [x] M-001 Lat/Lon input + 7/14/21/30 day forecast horizon
- [x] M-002 Real-time ocean current + wind ingestion (Open-Meteo)
- [x] M-003 Lagrangian ensemble drift simulation (15 particles default, windage + diffusion)
- [x] M-004 Confidence envelope (10th/90th percentile)
- [x] V-001 Interactive world map with mean path + ensemble + envelope
- [x] V-002 Hotspot accumulation heatmap (leaflet.heat)
- [x] V-003 Zone scoring based on ensemble intersection + mean path hits
- [x] O-001 Cleanup prioritization matrix (score, probability, hours, priority tier)
- [x] O-002 GeoJSON + CSV export
- [x] Known plastic observations (46 points) overlay + clickable
- [x] Ocean gyres overlay
- [x] Sensitive zones overlay
- [x] Layer toggle controls
- [x] Map-click to set custom origin anywhere

## Deferred (Future Scope)
- O-003 Alerting system (thresholded notifications)
- Optional Copernicus Marine CMEMS integration (requires paid credentials)
- Optional Mapbox tiles (requires paid token)
- Historical validation against observed debris tracks
- Temperature, salinity, wave height overlays
- Multi-particle source simulation (e.g., river outflow continuous release)

## Performance
- 7-day simulation: ~1 second
- 30-day simulation: ~4 seconds (well under 60s target)

## No Authentication
Single-user demo as requested. All endpoints are public under `/api`.

## Backlog (Prioritized)
- P1: Alerting thresholds (O-003)
- P1: Historical simulation replay / save bookmark
- P2: Integrate Copernicus Marine (requires credentials)
- P2: Additional sensitive zones (dynamic, user-editable)
- P3: Continuous river outflow mode (multi-particle source)

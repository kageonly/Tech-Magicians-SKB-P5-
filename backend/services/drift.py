"""Lagrangian drift simulation for floating plastic debris.

Uses real ocean current and wind forecast data from Open-Meteo Marine / Weather
forecast APIs. No API key required. The model integrates hourly along the particle
trajectory using:

    v_debris = v_current + windage * v_wind + stochastic_diffusion

Windage coefficient ~2% for floating plastic (Trinanes et al. 2016; Neumann 2014).

For the ensemble / confidence cone, we run N particles with small random
perturbations in initial position and per-step diffusive noise. The uncertainty
envelope is the 10th/50th/90th percentile positions at each hour.
"""

from __future__ import annotations

import asyncio
import math
import random
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional

import httpx


MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

# Typical windage for floating plastic (fraction of wind velocity imparted to debris)
WINDAGE = 0.02

# Stochastic horizontal diffusion (m/s RMS). Represents sub-grid turbulent mixing.
DIFFUSION_SIGMA_MS = 0.08

# Initial ensemble position jitter (km)
INITIAL_JITTER_KM = 2.5

# How often to refresh the flow forecast along a particle's trajectory (hours)
REFRESH_HOURS = 24 * 5  # every ~5 days


@dataclass
class ParticleStep:
    hour: int
    lat: float
    lon: float


@dataclass
class ParticleTrack:
    steps: List[ParticleStep] = field(default_factory=list)


# ---------------- geo helpers ----------------

EARTH_R_KM = 6371.0


def meters_per_deg(lat_deg: float) -> Tuple[float, float]:
    """Return (m_per_deg_lat, m_per_deg_lon) at a given latitude."""
    m_per_deg_lat = 111_320.0
    m_per_deg_lon = 111_320.0 * math.cos(math.radians(lat_deg))
    if abs(m_per_deg_lon) < 1.0:
        m_per_deg_lon = 1.0  # avoid pole singularity
    return m_per_deg_lat, m_per_deg_lon


def haversine_km(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    phi1, phi2 = math.radians(a_lat), math.radians(b_lat)
    dphi = math.radians(b_lat - a_lat)
    dlam = math.radians(b_lon - a_lon)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return 2 * EARTH_R_KM * math.asin(min(1.0, math.sqrt(a)))


def advance(lat: float, lon: float, u_ms: float, v_ms: float, dt_s: float) -> Tuple[float, float]:
    """u=eastward m/s, v=northward m/s. Returns new (lat, lon)."""
    m_lat, m_lon = meters_per_deg(lat)
    dlat = (v_ms * dt_s) / m_lat
    dlon = (u_ms * dt_s) / m_lon
    new_lat = max(-89.9, min(89.9, lat + dlat))
    new_lon = lon + dlon
    # wrap longitude to [-180, 180]
    if new_lon > 180:
        new_lon -= 360
    elif new_lon < -180:
        new_lon += 360
    return new_lat, new_lon


def direction_uv(speed: float, direction_deg: Optional[float]) -> Tuple[float, float]:
    """Oceanographic convention: 'direction' is *where it's going toward* (for currents in Open-Meteo).
    We'll treat both ocean current and wind directions the same way for MVP consistency.
    Returns (u_east, v_north) in same units as speed.
    """
    if direction_deg is None or speed is None:
        return 0.0, 0.0
    theta = math.radians(direction_deg)
    u = speed * math.sin(theta)
    v = speed * math.cos(theta)
    return u, v


# ---------------- data fetch ----------------

async def _get_json(client: httpx.AsyncClient, url: str, params: dict) -> dict:
    r = await client.get(url, params=params)
    r.raise_for_status()
    return r.json()


async def fetch_flow(
    client: httpx.AsyncClient, lat: float, lon: float, forecast_days: int = 8
) -> Dict:
    """Fetch marine currents + 10m wind hourly forecast at a point.
    Returns a dict with hourly arrays:
        hours: [0..N-1]
        u_c, v_c: current velocity components (m/s)
        u_w, v_w: wind velocity components (m/s)
    Length is min(requested_days*24, actually_returned_hours).
    """
    forecast_days = max(1, min(16, forecast_days))

    marine_params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "ocean_current_velocity,ocean_current_direction",
        "forecast_days": forecast_days,
        "timezone": "UTC",
    }
    weather_params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "wind_speed_10m,wind_direction_10m",
        "forecast_days": forecast_days,
        "timezone": "UTC",
        "wind_speed_unit": "ms",
    }

    marine, weather = await asyncio.gather(
        _get_json(client, MARINE_URL, marine_params),
        _get_json(client, WEATHER_URL, weather_params),
    )

    m_hourly = marine.get("hourly", {}) or {}
    w_hourly = weather.get("hourly", {}) or {}

    current_vel = m_hourly.get("ocean_current_velocity") or []
    current_dir = m_hourly.get("ocean_current_direction") or []
    wind_spd = w_hourly.get("wind_speed_10m") or []
    wind_dir = w_hourly.get("wind_direction_10m") or []

    n = min(len(current_vel), len(wind_spd))
    u_c, v_c, u_w, v_w = [], [], [], []
    for i in range(n):
        cv = current_vel[i] if i < len(current_vel) else 0.0
        cd = current_dir[i] if i < len(current_dir) else 0.0
        ws = wind_spd[i] if i < len(wind_spd) else 0.0
        wd = wind_dir[i] if i < len(wind_dir) else 0.0
        uc, vc = direction_uv(cv or 0.0, cd)
        uw, vw = direction_uv(ws or 0.0, wd)
        # Wind *direction* in meteorological convention is "from" — flip:
        # (direction_uv treats direction as "going toward"). Meteo wind_direction
        # is the direction FROM which the wind blows, so invert:
        uw, vw = -uw, -vw
        u_c.append(uc)
        v_c.append(vc)
        u_w.append(uw)
        v_w.append(vw)

    return {
        "hours": n,
        "u_c": u_c,
        "v_c": v_c,
        "u_w": u_w,
        "v_w": v_w,
    }


def sample_flow(flow: Dict, hour_idx: int) -> Tuple[float, float, float, float]:
    """Return (u_c, v_c, u_w, v_w) at given local hour index, clamped to forecast length."""
    n = flow["hours"]
    if n == 0:
        return 0.0, 0.0, 0.0, 0.0
    idx = hour_idx % n if n > 0 else 0
    return flow["u_c"][idx], flow["v_c"][idx], flow["u_w"][idx], flow["v_w"][idx]


# ---------------- simulation ----------------

async def simulate_drift(
    start_lat: float,
    start_lon: float,
    days: int,
    n_particles: int = 15,
    windage: float = WINDAGE,
    diffusion: float = DIFFUSION_SIGMA_MS,
    seed: Optional[int] = None,
) -> Dict:
    """Run an ensemble Lagrangian drift simulation.

    Returns a dict with:
        mean_path: [{hour, lat, lon}]  (ensemble median)
        ensemble: [[{hour, lat, lon} ...], ...]  per particle
        envelope: [{hour, lat_lo, lat_hi, lon_lo, lon_hi}]  10th/90th percentile box
        final_positions: [{lat, lon}] per particle (for hotspot heatmap)
        flow_source: "open-meteo"
        days: int
        total_hours: int
    """
    if seed is not None:
        random.seed(seed)

    days = max(1, min(30, int(days)))
    total_hours = days * 24
    dt_s = 3600.0  # 1 hour

    # Initialize particles with slight positional jitter
    particles: List[List[ParticleStep]] = []
    for _ in range(n_particles):
        # jitter in km -> degrees
        jitter_km = random.gauss(0, INITIAL_JITTER_KM / 2)
        bearing = random.uniform(0, 2 * math.pi)
        m_lat, m_lon = meters_per_deg(start_lat)
        dlat = (jitter_km * 1000 * math.cos(bearing)) / m_lat
        dlon = (jitter_km * 1000 * math.sin(bearing)) / m_lon
        p0 = ParticleStep(0, start_lat + dlat, start_lon + dlon)
        particles.append([p0])

    # Each particle has its own flow forecast, refreshed every REFRESH_HOURS
    async with httpx.AsyncClient(
        timeout=25.0,
        headers={"User-Agent": "DriftCast/1.0", "Accept": "application/json"},
    ) as client:
        # Pre-fetch flow for each particle at start (concurrently)
        flows: List[Optional[Dict]] = [None] * n_particles
        last_fetch_hour: List[int] = [0] * n_particles

        async def fetch_for(i: int, lat: float, lon: float, days_ahead: int):
            try:
                flows[i] = await fetch_flow(client, lat, lon, forecast_days=max(2, min(8, days_ahead)))
            except Exception as e:  # noqa
                flows[i] = {"hours": 0, "u_c": [], "v_c": [], "u_w": [], "v_w": []}

        # initial fetch
        await asyncio.gather(
            *(
                fetch_for(i, particles[i][0].lat, particles[i][0].lon, min(8, days))
                for i in range(n_particles)
            )
        )

        # integrate
        for h in range(1, total_hours + 1):
            # Refresh flow every REFRESH_HOURS for each particle
            refresh_tasks = []
            for i in range(n_particles):
                if h - last_fetch_hour[i] >= REFRESH_HOURS:
                    cur = particles[i][-1]
                    remaining_days = max(2, min(8, (total_hours - h) // 24 + 1))
                    refresh_tasks.append((i, cur.lat, cur.lon, remaining_days))
            if refresh_tasks:
                await asyncio.gather(
                    *(fetch_for(i, la, lo, dd) for (i, la, lo, dd) in refresh_tasks)
                )
                for (i, _, _, _) in refresh_tasks:
                    last_fetch_hour[i] = h

            for i in range(n_particles):
                flow = flows[i] or {"hours": 0}
                last = particles[i][-1]
                local_hour = h - last_fetch_hour[i]
                uc, vc, uw, vw = sample_flow(flow, local_hour) if flow.get("hours", 0) > 0 else (0.0, 0.0, 0.0, 0.0)
                u = uc + windage * uw + random.gauss(0, diffusion)
                v = vc + windage * vw + random.gauss(0, diffusion)
                new_lat, new_lon = advance(last.lat, last.lon, u, v, dt_s)
                particles[i].append(ParticleStep(h, new_lat, new_lon))

    # Compute mean / envelope per hour
    ensemble_out = [[{"hour": s.hour, "lat": s.lat, "lon": s.lon} for s in track] for track in particles]

    mean_path = []
    envelope = []
    for h in range(0, total_hours + 1):
        lats = sorted(track[h].lat for track in particles)
        lons = sorted(track[h].lon for track in particles)
        n = len(lats)
        med = n // 2
        lat_lo = lats[max(0, int(n * 0.1))]
        lat_hi = lats[min(n - 1, int(n * 0.9))]
        lon_lo = lons[max(0, int(n * 0.1))]
        lon_hi = lons[min(n - 1, int(n * 0.9))]
        mean_path.append({"hour": h, "lat": lats[med], "lon": lons[med]})
        envelope.append({
            "hour": h,
            "lat_lo": lat_lo, "lat_hi": lat_hi,
            "lon_lo": lon_lo, "lon_hi": lon_hi,
        })

    final_positions = [
        {"lat": track[-1].lat, "lon": track[-1].lon} for track in particles
    ]

    return {
        "mean_path": mean_path,
        "ensemble": ensemble_out,
        "envelope": envelope,
        "final_positions": final_positions,
        "flow_source": "open-meteo",
        "days": days,
        "total_hours": total_hours,
        "n_particles": n_particles,
        "windage": windage,
    }


# ---------------- zone scoring ----------------

def point_in_zone(lat: float, lon: float, zone: Dict) -> bool:
    return (
        zone["lat_min"] <= lat <= zone["lat_max"]
        and zone["lon_min"] <= lon <= zone["lon_max"]
    )


def score_trajectory(mean_path: List[Dict], ensemble: List[List[Dict]], zones: List[Dict]) -> List[Dict]:
    """Return scored zones. Score = (mean-path-hits * weight) + (ensemble probability * weight)."""
    total_particles = max(1, len(ensemble))
    results = []
    for z in zones:
        mean_hits = sum(1 for p in mean_path if point_in_zone(p["lat"], p["lon"], z))
        # probability: fraction of ensemble particles whose path ever enters zone
        ens_hits = 0
        for track in ensemble:
            if any(point_in_zone(p["lat"], p["lon"], z) for p in track):
                ens_hits += 1
        probability = ens_hits / total_particles
        base = z.get("weight", 5)
        score = round((0.6 * probability + 0.4 * min(1.0, mean_hits / 24.0)) * base * 10, 2)
        priority = "low"
        if score >= 50:
            priority = "critical"
        elif score >= 30:
            priority = "high"
        elif score >= 10:
            priority = "medium"
        results.append({
            "zone_id": z["id"],
            "name": z["name"],
            "category": z.get("category"),
            "weight": base,
            "mean_path_hours": mean_hits,
            "probability": round(probability, 3),
            "score": score,
            "priority": priority,
            "bbox": [z["lat_min"], z["lon_min"], z["lat_max"], z["lon_max"]],
            "contact": z.get("contact"),
        })
    results.sort(key=lambda x: x["score"], reverse=True)
    return results

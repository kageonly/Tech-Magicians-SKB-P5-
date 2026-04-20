from fastapi import FastAPI, APIRouter, HTTPException, Query, Response
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import io
import csv
import json
import uuid
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime, timezone

from data.seed_data import DEBRIS_OBSERVATIONS, OCEAN_GYRES, SENSITIVE_ZONES
from services.drift import simulate_drift, score_trajectory


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI(title="DriftCast — Plastic Trajectory Prediction")
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# --------------- models ---------------

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class DebrisPoint(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    lat: float
    lon: float
    density_km2: float
    source: str
    note: Optional[str] = None


class Gyre(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    lat: float
    lon: float
    radius_km: float
    severity: str


class Zone(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    name: str
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float
    weight: int
    category: str
    contact: Optional[dict] = None


class SimulateRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    days: int = Field(7, ge=1, le=30)
    n_particles: int = Field(15, ge=3, le=30)
    windage: float = Field(0.02, ge=0.0, le=0.1)


class SimulationRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    created_at: str
    request: dict
    result: dict
    scoring: list


# --------------- lifecycle: seed data ---------------

@app.on_event("startup")
async def seed_on_startup():
    # Idempotent seed of debris points (keyed by id)
    existing = await db.debris.count_documents({})
    if existing == 0:
        docs = []
        for i, d in enumerate(DEBRIS_OBSERVATIONS):
            docs.append({
                "id": f"debris-{i:03d}",
                "lat": d["lat"],
                "lon": d["lon"],
                "density_km2": d["density_km2"],
                "source": d["source"],
                "note": d.get("note"),
            })
        if docs:
            await db.debris.insert_many(docs)
            logger.info("Seeded %d debris observations", len(docs))


# --------------- routes ---------------

@api_router.get("/")
async def root():
    return {"ok": True, "service": "DriftCast", "version": "1.0"}


@api_router.get("/debris", response_model=List[DebrisPoint])
async def list_debris():
    docs = await db.debris.find({}, {"_id": 0}).to_list(2000)
    return docs


@api_router.get("/gyres", response_model=List[Gyre])
async def list_gyres():
    return OCEAN_GYRES


@api_router.get("/zones", response_model=List[Zone])
async def list_zones():
    return SENSITIVE_ZONES


@api_router.post("/simulate")
async def simulate(req: SimulateRequest):
    try:
        result = await simulate_drift(
            start_lat=req.lat,
            start_lon=req.lon,
            days=req.days,
            n_particles=req.n_particles,
            windage=req.windage,
        )
    except Exception as e:
        logger.exception("Simulation failed")
        raise HTTPException(status_code=502, detail=f"Simulation failed: {e}")

    scoring = score_trajectory(result["mean_path"], result["ensemble"], SENSITIVE_ZONES)
    # hotspot points = final positions + all ensemble last-quarter positions
    hotspot_points = []
    for track in result["ensemble"]:
        last_q = track[max(0, int(len(track) * 0.75)):]
        for p in last_q:
            hotspot_points.append({"lat": p["lat"], "lon": p["lon"], "weight": 0.6})
    for p in result["final_positions"]:
        hotspot_points.append({"lat": p["lat"], "lon": p["lon"], "weight": 1.0})

    sim_id = str(uuid.uuid4())
    record = {
        "id": sim_id,
        "created_at": _now_iso(),
        "request": req.model_dump(),
        "result": result,
        "scoring": scoring,
        "hotspot_points": hotspot_points,
    }
    await db.simulations.insert_one(record)

    return {
        "id": sim_id,
        "created_at": record["created_at"],
        "request": record["request"],
        "result": result,
        "scoring": scoring,
        "hotspot_points": hotspot_points,
    }


@api_router.get("/simulate/{sim_id}")
async def get_simulation(sim_id: str):
    doc = await db.simulations.find_one({"id": sim_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Simulation not found")
    return doc


@api_router.get("/simulate/{sim_id}/export")
async def export_simulation(sim_id: str, format: str = Query("geojson", pattern="^(geojson|csv)$")):
    doc = await db.simulations.find_one({"id": sim_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Simulation not found")

    mean_path = doc["result"]["mean_path"]
    ensemble = doc["result"]["ensemble"]
    envelope = doc["result"]["envelope"]

    if format == "geojson":
        features = []
        # mean path as LineString
        features.append({
            "type": "Feature",
            "properties": {"kind": "mean_path"},
            "geometry": {
                "type": "LineString",
                "coordinates": [[p["lon"], p["lat"]] for p in mean_path],
            },
        })
        # envelope polygon (simple rectangle per hour not ideal; instead build a hi/lo band)
        lo_line = [[e["lon_lo"], e["lat_lo"]] for e in envelope]
        hi_line = [[e["lon_hi"], e["lat_hi"]] for e in envelope]
        features.append({
            "type": "Feature",
            "properties": {"kind": "confidence_envelope"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [lo_line + list(reversed(hi_line)) + [lo_line[0]]],
            },
        })
        # ensemble paths
        for i, track in enumerate(ensemble):
            features.append({
                "type": "Feature",
                "properties": {"kind": "ensemble", "particle_id": i},
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[p["lon"], p["lat"]] for p in track],
                },
            })
        geojson = {"type": "FeatureCollection", "features": features, "properties": {
            "simulation_id": sim_id,
            "created_at": doc["created_at"],
            "scoring": doc["scoring"],
            "request": doc["request"],
        }}
        return Response(
            content=json.dumps(geojson, indent=2),
            media_type="application/geo+json",
            headers={"Content-Disposition": f'attachment; filename="driftcast-{sim_id}.geojson"'},
        )

    # CSV
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["kind", "particle_id", "hour", "lat", "lon"])
    for p in mean_path:
        w.writerow(["mean", "", p["hour"], f"{p['lat']:.6f}", f"{p['lon']:.6f}"])
    for i, track in enumerate(ensemble):
        for p in track:
            w.writerow(["ensemble", i, p["hour"], f"{p['lat']:.6f}", f"{p['lon']:.6f}"])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="driftcast-{sim_id}.csv"'},
    )


# --------------- app boilerplate ---------------

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

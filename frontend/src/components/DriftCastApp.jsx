import { useEffect, useRef, useState, useCallback } from "react";
import { api } from "@/lib/api";
import DriftMap from "@/components/DriftMap";
import SimulationPanel from "@/components/SimulationPanel";
import PrioritizationMatrix from "@/components/PrioritizationMatrix";
import DebrisList from "@/components/DebrisList";
import Header from "@/components/Header";
import { Toaster, toast } from "sonner";

export default function DriftCastApp() {
  const [debris, setDebris] = useState([]);
  const [gyres, setGyres] = useState([]);
  const [zones, setZones] = useState([]);
  const [selected, setSelected] = useState(null); // {lat, lon} chosen as origin
  const [simulation, setSimulation] = useState(null);
  const [simRunning, setSimRunning] = useState(false);
  const [params, setParams] = useState({ days: 7, n_particles: 15, windage: 0.02 });
  const [layers, setLayers] = useState({
    debris: true,
    gyres: true,
    zones: true,
    ensemble: true,
    envelope: true,
    hotspots: true,
  });
  const mapRef = useRef(null);

  useEffect(() => {
    Promise.all([api.get("/debris"), api.get("/gyres"), api.get("/zones")])
      .then(([d, g, z]) => {
        setDebris(d.data);
        setGyres(g.data);
        setZones(z.data);
      })
      .catch(() => toast.error("Failed to load reference data"));
  }, []);

  const onPickLocation = useCallback(
    (lat, lon, meta) => {
      setSelected({ lat, lon, meta });
    },
    []
  );

  const runSimulation = useCallback(async () => {
    if (!selected) {
      toast.error("Click a point on the map or a known debris marker first");
      return;
    }
    setSimRunning(true);
    setSimulation(null);
    try {
      const r = await api.post("/simulate", {
        lat: selected.lat,
        lon: selected.lon,
        days: params.days,
        n_particles: params.n_particles,
        windage: params.windage,
      });
      setSimulation(r.data);
      toast.success(`Predicted ${params.days}-day drift (${r.data.result.n_particles} particles)`);
    } catch (e) {
      console.error(e);
      toast.error("Simulation failed. Try a different location (must be in ocean).");
    } finally {
      setSimRunning(false);
    }
  }, [selected, params]);

  const exportSim = (format) => {
    if (!simulation) return;
    const url = `${api.defaults.baseURL}/simulate/${simulation.id}/export?format=${format}`;
    window.open(url, "_blank");
  };

  return (
    <div className="flex flex-col h-screen w-full overflow-hidden bg-background text-foreground" data-testid="driftcast-app">
      <Toaster position="top-right" richColors closeButton />
      <Header />

      <div className="flex flex-1 overflow-hidden">
        {/* Left control sidebar */}
        <aside className="w-full sm:w-[380px] shrink-0 border-r border-border bg-card/60 backdrop-blur overflow-y-auto dc-scroll" data-testid="left-sidebar">
          <div className="p-5 space-y-5">
            <SimulationPanel
              selected={selected}
              params={params}
              setParams={setParams}
              onRun={runSimulation}
              running={simRunning}
              simulation={simulation}
              onExport={exportSim}
              onClear={() => {
                setSimulation(null);
                setSelected(null);
              }}
              layers={layers}
              setLayers={setLayers}
            />
            <DebrisList
              debris={debris}
              onPick={(d) => {
                onPickLocation(d.lat, d.lon, d);
                if (mapRef.current) mapRef.current.flyTo(d.lat, d.lon, 5);
              }}
            />
          </div>
        </aside>

        {/* Map */}
        <main className="flex-1 relative min-w-0" data-testid="map-area">
          <DriftMap
            ref={mapRef}
            debris={debris}
            gyres={gyres}
            zones={zones}
            selected={selected}
            simulation={simulation}
            layers={layers}
            onPick={onPickLocation}
          />
          {/* Right panel floating */}
          <div className="absolute top-4 right-4 w-[320px] max-h-[calc(100%-2rem)] overflow-y-auto dc-scroll z-[500] hidden lg:block" data-testid="right-panel">
            <PrioritizationMatrix simulation={simulation} zones={zones} />
          </div>
        </main>
      </div>
    </div>
  );
}

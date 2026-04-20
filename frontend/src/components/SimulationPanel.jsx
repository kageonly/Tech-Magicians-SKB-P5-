import { Play, Loader2, Download, XCircle, MapPin, Trash2, Waves, Wind, Layers } from "lucide-react";

const DAY_OPTIONS = [7, 14, 21, 30];

export default function SimulationPanel({
  selected,
  params,
  setParams,
  onRun,
  running,
  simulation,
  onExport,
  onClear,
  layers,
  setLayers,
}) {
  const toggleLayer = (k) => setLayers({ ...layers, [k]: !layers[k] });

  return (
    <div className="space-y-4" data-testid="sim-panel">
      <div className="dc-panel">
        <div className="dc-label mb-2">Origin</div>
        {selected ? (
          <div className="flex items-start gap-2" data-testid="sim-origin">
            <MapPin className="w-4 h-4 text-primary mt-0.5" />
            <div className="flex-1 min-w-0">
              <div className="font-display text-sm font-medium">
                {selected.meta?.note || selected.meta?.name || "Custom point"}
              </div>
              <div className="text-xs text-muted-foreground mono tabular-nums">
                {selected.lat.toFixed(3)}°, {selected.lon.toFixed(3)}°
              </div>
              {selected.meta?.density_km2 && (
                <div className="text-[11px] text-muted-foreground mt-1">
                  ~{Math.round(selected.meta.density_km2).toLocaleString()} items/km² · {selected.meta.source}
                </div>
              )}
            </div>
          </div>
        ) : (
          <p className="text-xs text-muted-foreground" data-testid="sim-origin-empty">
            Click any ocean location on the map, or pick from the debris list below.
          </p>
        )}
      </div>

      <div className="dc-panel">
        <div className="dc-label mb-3">Forecast horizon</div>
        <div className="grid grid-cols-4 gap-2" data-testid="sim-days">
          {DAY_OPTIONS.map((d) => (
            <button
              key={d}
              onClick={() => setParams({ ...params, days: d })}
              data-testid={`sim-days-${d}`}
              className={`py-2 rounded-lg text-sm font-medium transition-all ${
                params.days === d
                  ? "bg-primary text-primary-foreground shadow"
                  : "bg-muted text-muted-foreground hover:bg-muted/70"
              }`}
            >
              {d}d
            </button>
          ))}
        </div>

        <div className="mt-4">
          <div className="flex items-center justify-between">
            <label className="dc-label">Ensemble particles</label>
            <span className="text-xs mono tabular-nums">{params.n_particles}</span>
          </div>
          <input
            type="range"
            min={5}
            max={30}
            value={params.n_particles}
            onChange={(e) => setParams({ ...params, n_particles: parseInt(e.target.value) })}
            className="w-full mt-2 accent-primary"
            data-testid="sim-particles"
          />
        </div>

        <div className="mt-3">
          <div className="flex items-center justify-between">
            <label className="dc-label">Wind coupling (windage)</label>
            <span className="text-xs mono tabular-nums">{(params.windage * 100).toFixed(1)}%</span>
          </div>
          <input
            type="range"
            min={0}
            max={0.06}
            step={0.005}
            value={params.windage}
            onChange={(e) => setParams({ ...params, windage: parseFloat(e.target.value) })}
            className="w-full mt-2 accent-primary"
            data-testid="sim-windage"
          />
          <p className="text-[11px] text-muted-foreground mt-1">
            Fraction of wind velocity transferred to floating debris (typical 1–3%).
          </p>
        </div>

        <div className="flex gap-2 mt-4">
          <button
            onClick={onRun}
            disabled={running || !selected}
            data-testid="sim-run-btn"
            className="flex-1 inline-flex items-center justify-center gap-2 py-2.5 rounded-full bg-primary text-primary-foreground font-medium disabled:opacity-50 disabled:cursor-not-allowed hover:bg-primary/90 active:scale-95 transition-all"
          >
            {running ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" /> Simulating…
              </>
            ) : (
              <>
                <Play className="w-4 h-4" /> Predict drift
              </>
            )}
          </button>
          {(simulation || selected) && (
            <button
              onClick={onClear}
              data-testid="sim-clear-btn"
              className="inline-flex items-center justify-center p-2.5 rounded-full bg-muted hover:bg-muted/70 transition-all"
              aria-label="Clear"
            >
              <Trash2 className="w-4 h-4 text-muted-foreground" />
            </button>
          )}
        </div>
      </div>

      {/* Layers toggle */}
      <div className="dc-panel">
        <div className="dc-label mb-2 flex items-center gap-2">
          <Layers className="w-3.5 h-3.5" /> Map layers
        </div>
        <div className="space-y-1.5" data-testid="layer-toggles">
          {[
            { key: "debris", label: "Known plastic observations" },
            { key: "gyres", label: "Ocean gyres" },
            { key: "zones", label: "Sensitive zones" },
            { key: "ensemble", label: "Ensemble paths" },
            { key: "envelope", label: "Confidence envelope" },
            { key: "hotspots", label: "Accumulation heatmap" },
          ].map((l) => (
            <label key={l.key} className="flex items-center gap-2 text-sm cursor-pointer">
              <input
                type="checkbox"
                checked={layers[l.key]}
                onChange={() => toggleLayer(l.key)}
                className="accent-primary"
                data-testid={`layer-${l.key}`}
              />
              <span className="text-foreground/90">{l.label}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Results summary */}
      {simulation && (
        <div className="dc-panel" data-testid="sim-results">
          <div className="dc-label mb-2">Prediction summary</div>
          <div className="grid grid-cols-2 gap-3 text-sm">
            <Stat label="Horizon" value={`${simulation.result.days} d`} />
            <Stat label="Particles" value={simulation.result.n_particles} />
            <Stat label="Final lat" value={`${simulation.result.mean_path.at(-1).lat.toFixed(2)}°`} />
            <Stat label="Final lon" value={`${simulation.result.mean_path.at(-1).lon.toFixed(2)}°`} />
          </div>
          <div className="flex gap-2 mt-3">
            <button
              onClick={() => onExport("geojson")}
              className="flex-1 inline-flex items-center justify-center gap-1.5 py-2 rounded-full text-xs bg-muted hover:bg-muted/70 transition-all"
              data-testid="export-geojson"
            >
              <Download className="w-3 h-3" /> GeoJSON
            </button>
            <button
              onClick={() => onExport("csv")}
              className="flex-1 inline-flex items-center justify-center gap-1.5 py-2 rounded-full text-xs bg-muted hover:bg-muted/70 transition-all"
              data-testid="export-csv"
            >
              <Download className="w-3 h-3" /> CSV
            </button>
          </div>
          <div className="text-[11px] text-muted-foreground mt-3 inline-flex items-center gap-1">
            <Waves className="w-3 h-3" /> currents + <Wind className="w-3 h-3" /> wind · Open-Meteo
          </div>
        </div>
      )}
    </div>
  );
}

function Stat({ label, value }) {
  return (
    <div className="bg-muted/40 rounded-lg p-2">
      <div className="text-[10px] uppercase tracking-wider text-muted-foreground">{label}</div>
      <div className="dc-kpi text-base mt-0.5">{value}</div>
    </div>
  );
}

// eslint unused import guard
void XCircle;

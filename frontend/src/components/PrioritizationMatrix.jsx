import { AlertTriangle, ShieldCheck } from "lucide-react";

export default function PrioritizationMatrix({ simulation, zones }) {
  if (!simulation) {
    return (
      <div className="dc-panel fade-in-up" data-testid="matrix-empty">
        <div className="dc-label mb-2">Cleanup prioritization</div>
        <p className="text-xs text-muted-foreground">
          Run a simulation to see which sensitive zones are at risk of debris
          intrusion across the ensemble forecast.
        </p>
      </div>
    );
  }

  const scoring = simulation.scoring || [];
  const flagged = scoring.filter((s) => s.score > 0);
  const total = zones.length;

  return (
    <div className="dc-panel fade-in-up" data-testid="matrix">
      <div className="flex items-center justify-between mb-3">
        <div>
          <div className="dc-label">Prioritization matrix</div>
          <div className="text-[11px] text-muted-foreground mt-0.5">
            {flagged.length}/{total} zones intersect the drift ensemble
          </div>
        </div>
        {flagged.length === 0 ? (
          <span className="dc-pill dc-priority-low">
            <ShieldCheck className="w-3 h-3" /> No zones hit
          </span>
        ) : (
          <span className="dc-pill dc-priority-critical">
            <AlertTriangle className="w-3 h-3" /> {flagged.length} at risk
          </span>
        )}
      </div>

      <div className="max-h-[70vh] overflow-y-auto dc-scroll pr-1 space-y-2">
        {scoring.slice(0, 10).map((s) => (
          <div
            key={s.zone_id}
            className="rounded-xl border border-border p-3 bg-card"
            data-testid={`zone-${s.zone_id}`}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="font-display text-sm font-medium truncate">{s.name}</div>
              <span className={`dc-pill dc-priority-${s.priority}`} data-testid={`zone-priority-${s.zone_id}`}>
                {s.priority}
              </span>
            </div>
            <div className="mt-2 grid grid-cols-3 gap-2 text-[11px]">
              <MiniStat label="Score" value={s.score} mono />
              <MiniStat label="Prob." value={`${Math.round(s.probability * 100)}%`} mono />
              <MiniStat label="Hours" value={s.mean_path_hours} mono />
            </div>
            <div className="mt-2 h-1.5 rounded-full bg-muted overflow-hidden">
              <div
                className="h-full rounded-full"
                style={{
                  width: `${Math.min(100, s.score * 1.2)}%`,
                  backgroundColor:
                    s.priority === "critical"
                      ? "#c62828"
                      : s.priority === "high"
                      ? "#ef6c00"
                      : s.priority === "medium"
                      ? "#0f8ea6"
                      : "#94a3b8",
                }}
              />
            </div>
            <div className="text-[10px] text-muted-foreground mt-1.5">
              {s.category} · weight {s.weight}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function MiniStat({ label, value, mono }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-wider text-muted-foreground">{label}</div>
      <div className={`text-xs ${mono ? "mono tabular-nums" : ""}`}>{value}</div>
    </div>
  );
}

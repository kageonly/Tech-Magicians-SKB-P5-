import { useMemo, useState } from "react";
import { Database, Search } from "lucide-react";

function densityColor(d) {
  if (d >= 5000) return "#c62828";
  if (d >= 1500) return "#ef6c00";
  if (d >= 500) return "#f9a825";
  return "#1565c0";
}

export default function DebrisList({ debris, onPick }) {
  const [query, setQuery] = useState("");
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const sorted = [...debris].sort((a, b) => b.density_km2 - a.density_km2);
    if (!q) return sorted;
    return sorted.filter(
      (d) =>
        (d.note || "").toLowerCase().includes(q) ||
        (d.source || "").toLowerCase().includes(q)
    );
  }, [debris, query]);

  return (
    <div className="dc-panel" data-testid="debris-list">
      <div className="flex items-center justify-between mb-2">
        <div className="dc-label flex items-center gap-2">
          <Database className="w-3.5 h-3.5" /> Known plastic observations
        </div>
        <span className="text-[11px] text-muted-foreground">{filtered.length}</span>
      </div>
      <div className="relative">
        <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Filter locations…"
          className="w-full bg-muted/60 focus:bg-background rounded-full pl-8 pr-3 py-1.5 text-xs border border-transparent focus:border-border outline-none focus:ring-2 focus:ring-primary/20 transition-all"
          data-testid="debris-search"
        />
      </div>
      <div className="mt-3 space-y-1 max-h-[40vh] overflow-y-auto dc-scroll pr-1">
        {filtered.map((d) => (
          <button
            key={d.id}
            onClick={() => onPick(d)}
            className="w-full text-left p-2 rounded-lg hover:bg-muted/60 transition-colors flex items-center gap-2"
            data-testid={`debris-pick-${d.id}`}
          >
            <span
              className="w-2.5 h-2.5 rounded-full shrink-0"
              style={{ backgroundColor: densityColor(d.density_km2) }}
            />
            <span className="flex-1 min-w-0">
              <span className="text-sm font-medium block truncate">{d.note}</span>
              <span className="text-[11px] text-muted-foreground">
                {Math.round(d.density_km2).toLocaleString()} items/km² · {d.source}
              </span>
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}

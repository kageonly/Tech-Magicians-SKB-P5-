import { Waves, Activity } from "lucide-react";

export default function Header() {
  return (
    <header className="flex items-center justify-between px-5 py-3 border-b border-border bg-card/80 backdrop-blur z-[600]" data-testid="app-header">
      <div className="flex items-center gap-3">
        <div className="w-9 h-9 rounded-xl bg-primary text-primary-foreground flex items-center justify-center">
          <Waves className="w-5 h-5" strokeWidth={2} />
        </div>
        <div>
          <div className="font-display text-lg font-semibold leading-none">DriftCast</div>
          <div className="text-[11px] uppercase tracking-[0.2em] text-muted-foreground mt-1">
            Plastic trajectory prediction
          </div>
        </div>
      </div>
      <div className="hidden md:flex items-center gap-4 text-xs text-muted-foreground">
        <span className="inline-flex items-center gap-2">
          <span className="live-dot" />
          Open-Meteo Marine · Hourly
        </span>
        <span className="inline-flex items-center gap-1">
          <Activity className="w-3 h-3" /> Lagrangian ensemble
        </span>
      </div>
    </header>
  );
}

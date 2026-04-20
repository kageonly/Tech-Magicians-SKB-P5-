import { useState } from "react";
import { AlertTriangle, ShieldCheck, Mail, X, Copy, Check, ExternalLink, Download } from "lucide-react";
import { api } from "@/lib/api";
import { toast } from "sonner";

export default function PrioritizationMatrix({ simulation, zones }) {
  const [emailFor, setEmailFor] = useState(null); // scored zone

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
    <>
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
          {scoring.slice(0, 10).map((s) => {
            const flagged = s.score > 0;
            return (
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
                <div className="flex items-center justify-between mt-2">
                  <div className="text-[10px] text-muted-foreground">
                    {s.category} · weight {s.weight}
                  </div>
                  {flagged && s.contact?.email && (
                    <button
                      onClick={() => setEmailFor(s)}
                      className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-full bg-primary text-primary-foreground hover:bg-primary/90 active:scale-95 transition-all"
                      data-testid={`contact-agency-${s.zone_id}`}
                    >
                      <Mail className="w-3 h-3" /> Contact agency
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {emailFor && (
        <ContactAgencyModal
          zone={emailFor}
          simulation={simulation}
          onClose={() => setEmailFor(null)}
        />
      )}
    </>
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

function buildDraftEmail(zone, simulation) {
  const req = simulation.request || {};
  const final = simulation.result?.mean_path?.at(-1);
  const days = simulation.result?.days;
  const origin = `${req.lat?.toFixed?.(3)}°, ${req.lon?.toFixed?.(3)}°`;
  const finalStr = final ? `${final.lat.toFixed(3)}°, ${final.lon.toFixed(3)}°` : "n/a";
  const prob = Math.round((zone.probability || 0) * 100);
  const subject = `[DriftCast] Potential plastic debris intrusion into ${zone.name}`;
  const body =
`Dear ${zone.contact?.agency || "Marine Authority"},

DriftCast has modelled a ${days}-day Lagrangian drift simulation that indicates possible plastic-debris intrusion into the ${zone.name}.

SUMMARY
--------------------------------
• Ensemble probability of intrusion : ${prob}%
• Mean-path hours inside zone      : ${zone.mean_path_hours}
• Priority tier                    : ${String(zone.priority).toUpperCase()}
• Risk score                       : ${zone.score}
• Forecast horizon                 : ${days} days

TRAJECTORY
--------------------------------
• Origin (release point)  : ${origin}
• Predicted mean end-point: ${finalStr}
• Zone bbox               : ${zone.bbox?.join(", ")}

DATA SOURCES
--------------------------------
• Ocean currents & wind: Open-Meteo (hourly, real-time)
• Simulation: Lagrangian ensemble (windage ≈ ${(req.windage * 100).toFixed(1)}%, ${simulation.result?.n_particles} particles)
• Full trajectory (GeoJSON + CSV) available on request; simulation ID: ${simulation.id}

We would welcome the opportunity to coordinate on targeted cleanup or monitoring efforts for the affected window.

Kind regards,
DriftCast — Plastic Trajectory Prediction Dashboard`;
  return { subject, body };
}

function ContactAgencyModal({ zone, simulation, onClose }) {
  const initial = buildDraftEmail(zone, simulation);
  const [subject, setSubject] = useState(initial.subject);
  const [body, setBody] = useState(initial.body);
  const [copied, setCopied] = useState(false);

  const to = zone.contact?.email || "";

  const mailto = () => {
    const url = `mailto:${encodeURIComponent(to)}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
    window.location.href = url;
  };

  const copyAll = async () => {
    try {
      await navigator.clipboard.writeText(
        `To: ${to}\nSubject: ${subject}\n\n${body}`
      );
      setCopied(true);
      toast.success("Email draft copied to clipboard");
      setTimeout(() => setCopied(false), 1800);
    } catch {
      toast.error("Could not copy");
    }
  };

  const downloadGeoJSON = () => {
    const url = `${api.defaults.baseURL}/simulate/${simulation.id}/export?format=geojson`;
    window.open(url, "_blank");
  };

  return (
    <div
      className="fixed inset-0 z-[1000] flex items-center justify-center bg-black/40 backdrop-blur-sm p-4"
      onClick={onClose}
      data-testid="contact-modal"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="bg-card rounded-2xl border border-border shadow-2xl max-w-xl w-full max-h-[88vh] flex flex-col fade-in-up"
      >
        <div className="flex items-start justify-between p-5 border-b border-border">
          <div>
            <div className="dc-label mb-1">Contact agency</div>
            <div className="font-display text-lg font-semibold leading-tight">{zone.contact?.agency}</div>
            <div className="text-xs text-muted-foreground mt-0.5">
              {zone.name} · {zone.contact?.country}
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-full hover:bg-muted text-muted-foreground"
            data-testid="contact-close-btn"
            aria-label="Close"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 space-y-3 overflow-y-auto dc-scroll">
          <div>
            <label className="dc-label block mb-1">To</label>
            <input
              readOnly
              value={to}
              className="w-full bg-muted/60 rounded-lg px-3 py-2 text-sm mono"
              data-testid="contact-to-input"
            />
          </div>
          <div>
            <label className="dc-label block mb-1">Subject</label>
            <input
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-primary/20 outline-none"
              data-testid="contact-subject-input"
            />
          </div>
          <div>
            <label className="dc-label block mb-1">Message</label>
            <textarea
              value={body}
              onChange={(e) => setBody(e.target.value)}
              rows={14}
              className="w-full bg-background border border-border rounded-lg px-3 py-2 text-xs mono leading-relaxed focus:ring-2 focus:ring-primary/20 outline-none resize-none"
              data-testid="contact-body-input"
            />
          </div>
          <div className="text-[11px] text-muted-foreground">
            Tip: attach the full trajectory GeoJSON for their GIS team.
          </div>
        </div>

        <div className="p-5 border-t border-border flex flex-wrap gap-2 justify-end">
          <button
            onClick={downloadGeoJSON}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-full text-xs bg-muted hover:bg-muted/70 transition-all"
            data-testid="contact-download-geojson"
          >
            <Download className="w-3.5 h-3.5" /> GeoJSON
          </button>
          <button
            onClick={copyAll}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-full text-xs bg-muted hover:bg-muted/70 transition-all"
            data-testid="contact-copy-btn"
          >
            {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
            {copied ? "Copied" : "Copy draft"}
          </button>
          <button
            onClick={mailto}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-xs bg-primary text-primary-foreground hover:bg-primary/90 active:scale-95 transition-all"
            data-testid="contact-send-btn"
          >
            <ExternalLink className="w-3.5 h-3.5" /> Open in mail client
          </button>
        </div>
      </div>
    </div>
  );
}

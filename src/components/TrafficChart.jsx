export default function TrafficChart({ forecast }) {
  if (!forecast || forecast.length === 0) {
    return <p className="text-sm text-slate-400">Loading ML traffic forecast...</p>;
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-xs text-slate-400">
        <span>24-Hour Pune Congestion Forecast (RandomForest ML)</span>
        <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300">Simulated Dataset</span>
      </div>
      <div className="flex items-end gap-1 h-32 pt-4 pb-1 px-2 bg-slate-900/60 rounded-lg border border-slate-700/60">
        {forecast.map((item) => {
          const pct = Math.round(item.congestion_index * 100);
          const color =
            item.congestion_level === "high"
              ? "bg-rose-500"
              : item.congestion_level === "moderate"
              ? "bg-amber-400"
              : "bg-emerald-400";
          return (
            <div key={item.hour} className="flex-1 flex flex-col items-center group relative">
              <div
                className={`w-full rounded-t ${color} transition-all`}
                style={{ height: `${Math.max(8, pct)}%` }}
                title={`${item.hour}: ${pct}% (${item.congestion_level})`}
              />
            </div>
          );
        })}
      </div>
      <div className="flex justify-between text-[10px] text-slate-500 px-1">
        <span>00:00</span>
        <span>06:00</span>
        <span>12:00</span>
        <span>18:00</span>
        <span>23:00</span>
      </div>
    </div>
  );
}

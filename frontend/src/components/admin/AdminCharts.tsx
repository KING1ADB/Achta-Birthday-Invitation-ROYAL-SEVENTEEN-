import React from "react";
import type { DashboardResponse } from "../../types/api";

interface AdminChartsProps {
  dashboard: DashboardResponse;
}

export const AdminCharts: React.FC<AdminChartsProps> = ({ dashboard }) => {
  const { stats, timeline } = dashboard;
  const total = Math.max(1, stats.confirmed + stats.declined + stats.pending);

  // 1. Doughnut segments
  const r = 52;
  const c = 2 * Math.PI * r;
  const segs = [
    { label: "Confirmed", value: stats.confirmed, color: "#002366" },
    { label: "Pending", value: stats.pending, color: "#7AA4E4" },
    { label: "Declined", value: stats.declined, color: "#C0C0C0" },
  ];
  let offset = 0;

  // 2. Bar chart max
  const statusMax = Math.max(1, stats.confirmed, stats.declined, stats.pending);

  // 3. Timeline max
  const recentDays = timeline.slice(-10);
  const timeMax = Math.max(1, ...recentDays.map((d) => d.Confirmed + d.Declined));

  // 4. Primary vs Plus-one
  const attMax = Math.max(1, stats.confirmed, stats.plus_ones_confirmed, stats.plus_ones_pending, stats.total_attendees);

  return (
    <div className="grid gap-5 lg:grid-cols-2">
      {/* 1. RSVP Distribution Doughnut */}
      <div className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-5 shadow-sm">
        <h3 className="text-xs font-semibold tracking-[0.2em] text-[#002366] uppercase">
          RSVP Distribution
        </h3>
        <div className="mt-4 flex flex-col items-center gap-6 sm:flex-row">
          <svg viewBox="0 0 140 140" className="h-36 w-36 shrink-0" role="img" aria-label="RSVP distribution doughnut chart">
            <circle cx="70" cy="70" r={r} fill="none" stroke="#E7EBF2" strokeWidth="18" />
            {stats.total_registered > 0 &&
              segs.map((s) => {
                const len = (s.value / total) * c;
                const el = (
                  <circle
                    key={s.label}
                    cx="70"
                    cy="70"
                    r={r}
                    fill="none"
                    stroke={s.color}
                    strokeWidth="18"
                    strokeDasharray={`${len} ${c - len}`}
                    strokeDashoffset={-offset}
                    transform="rotate(-90 70 70)"
                  />
                );
                offset += len;
                return el;
              })}
            <text x="70" y="67" textAnchor="middle" className="fill-[#002366] text-2xl font-bold">
              {stats.total_registered}
            </text>
            <text x="70" y="84" textAnchor="middle" className="fill-[#07162F]/60 text-[10px]">
              guests
            </text>
          </svg>
          <div className="flex-1 space-y-2.5 text-sm">
            {segs.map((s) => (
              <div key={s.label} className="flex items-center justify-between gap-4">
                <span className="flex items-center gap-2 text-[#07162F]/80">
                  <span className="h-3 w-3 rounded-full" style={{ backgroundColor: s.color }} />
                  {s.label}
                </span>
                <span className="font-semibold text-[#002366]">
                  {s.value}{" "}
                  <span className="text-xs font-normal text-[#07162F]/50">
                    ({stats.total_registered ? Math.round((s.value / stats.total_registered) * 100) : 0}%)
                  </span>
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* 2. Confirmed vs Declined vs Pending Bar Chart */}
      <div className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-5 shadow-sm">
        <h3 className="text-xs font-semibold tracking-[0.2em] text-[#002366] uppercase">
          Confirmed vs Declined vs Pending
        </h3>
        <div className="mt-5 space-y-4">
          {segs.map((s) => (
            <div key={s.label}>
              <div className="flex justify-between text-xs font-medium text-[#07162F]/80">
                <span>{s.label}</span>
                <span className="font-semibold text-[#002366]">{s.value}</span>
              </div>
              <div className="mt-1.5 h-3 overflow-hidden rounded-full bg-[#E7EBF2]">
                <div
                  className="h-full rounded-full transition-all duration-500"
                  style={{ width: `${(s.value / statusMax) * 100}%`, backgroundColor: s.color }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* 3. RSVP Responses Over Time */}
      <div className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-5 shadow-sm">
        <h3 className="text-xs font-semibold tracking-[0.2em] text-[#002366] uppercase">
          RSVP Responses Over Time
        </h3>
        {recentDays.length === 0 ? (
          <p className="mt-8 text-center text-xs text-[#07162F]/55">
            Responses will appear here as guests reply.
          </p>
        ) : (
          <div className="mt-5 flex h-36 items-end gap-2">
            {recentDays.map((d) => {
              const confH = (d.Confirmed / timeMax) * 100;
              const declH = (d.Declined / timeMax) * 100;
              return (
                <div key={d.date} className="flex flex-1 flex-col items-center gap-1.5">
                  <div className="flex h-28 w-full max-w-[28px] flex-col justify-end overflow-hidden rounded-t bg-[#E7EBF2]/60">
                    {d.Declined > 0 && (
                      <div
                        title={`${d.date}: ${d.Declined} declined`}
                        style={{ height: `${declH}%` }}
                        className="w-full bg-[#C0C0C0]"
                      />
                    )}
                    {d.Confirmed > 0 && (
                      <div
                        title={`${d.date}: ${d.Confirmed} confirmed`}
                        style={{ height: `${confH}%` }}
                        className="w-full bg-[#0F52BA]"
                      />
                    )}
                  </div>
                  <span className="text-[10px] text-[#07162F]/55">{d.date.slice(5)}</span>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* 4. Primary Guests vs Additional Guests */}
      <div className="rounded-2xl border border-[#C0C0C0]/55 bg-white p-5 shadow-sm">
        <h3 className="text-xs font-semibold tracking-[0.2em] text-[#002366] uppercase">
          Primary Guests vs Additional Guests (+1)
        </h3>
        <div className="mt-5 space-y-3.5">
          {[
            { label: "Confirmed Primary Guests", value: stats.confirmed, color: "#002366" },
            { label: "Confirmed Plus-Ones", value: stats.plus_ones_confirmed, color: "#0F52BA" },
            { label: "Pending Plus-Ones", value: stats.plus_ones_pending, color: "#7AA4E4" },
            { label: "Total Confirmed Attendees", value: stats.total_attendees, color: "#07162F" },
          ].map((row) => (
            <div key={row.label}>
              <div className="flex justify-between text-xs font-medium text-[#07162F]/80">
                <span>{row.label}</span>
                <span className="font-semibold text-[#002366]">{row.value}</span>
              </div>
              <div className="mt-1 h-2.5 overflow-hidden rounded-full bg-[#E7EBF2]">
                <div
                  className="h-full rounded-full transition-all duration-500"
                  style={{ width: `${(row.value / attMax) * 100}%`, backgroundColor: row.color }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

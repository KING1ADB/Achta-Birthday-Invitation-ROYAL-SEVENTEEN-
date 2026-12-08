import React, { useEffect, useMemo, useState } from "react";
import { motion } from "motion/react";
import { Sparkles } from "lucide-react";

interface LiveCountdownProps {
  targetIso: string;
  serverTimeIso: string;
  completionMessage: string;
}

interface Remaining {
  days: number;
  hours: number;
  minutes: number;
  seconds: number;
  done: boolean;
}

function calcRemaining(targetMs: number, offsetMs: number): Remaining {
  const nowMs = Date.now() + offsetMs;
  const diff = Math.max(0, targetMs - nowMs);
  if (diff <= 0) {
    return { days: 0, hours: 0, minutes: 0, seconds: 0, done: true };
  }
  const totalSeconds = Math.floor(diff / 1000);
  const days = Math.floor(totalSeconds / 86400);
  const hours = Math.floor((totalSeconds % 86400) / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;
  return { days, hours, minutes, seconds, done: false };
}

export const LiveCountdown: React.FC<LiveCountdownProps> = ({
  targetIso,
  serverTimeIso,
  completionMessage,
}) => {
  const targetMs = useMemo(() => Date.parse(targetIso), [targetIso]);
  const offsetMs = useMemo(() => {
    const srv = Date.parse(serverTimeIso);
    return Number.isFinite(srv) ? srv - Date.now() : 0;
  }, [serverTimeIso]);

  const [remaining, setRemaining] = useState<Remaining>(() => calcRemaining(targetMs, offsetMs));

  useEffect(() => {
    setRemaining(calcRemaining(targetMs, offsetMs));
    const timer = window.setInterval(() => {
      setRemaining(calcRemaining(targetMs, offsetMs));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [targetMs, offsetMs]);

  if (remaining.done) {
    return (
      <motion.div
        initial={{ opacity: 0, scale: 0.96 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.7 }}
        data-testid="countdown-complete"
        className="mx-auto max-w-xl rounded-2xl border border-[#C0C0C0]/60 bg-gradient-to-br from-[#07162F] via-[#002366] to-[#0F52BA] p-8 text-center text-white shadow-xl"
      >
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full border border-[#E7EBF2]/40 bg-white/10">
          <Sparkles className="h-6 w-6 text-[#E7EBF2]" aria-hidden="true" />
        </div>
        <p className="font-display text-2xl leading-relaxed tracking-wide sm:text-3xl">
          {completionMessage}
        </p>
      </motion.div>
    );
  }

  const units = [
    { label: "Days", value: remaining.days },
    { label: "Hours", value: remaining.hours },
    { label: "Minutes", value: remaining.minutes },
    { label: "Seconds", value: remaining.seconds },
  ];

  return (
    <div
      data-testid="live-countdown"
      role="timer"
      aria-live="off"
      className="grid grid-cols-2 gap-3 sm:grid-cols-4 sm:gap-4"
    >
      {units.map((u) => (
        <div
          key={u.label}
          className="relative overflow-hidden rounded-xl border border-[#C0C0C0]/55 bg-gradient-to-b from-[#07162F] to-[#002366] px-4 py-5 text-center text-white shadow-[0_14px_30px_-14px_rgba(0,35,102,0.55)]"
        >
          <div className="silver-hairline absolute inset-x-0 top-0 h-px opacity-80" />
          <span className="font-display silver-foil-text block text-4xl font-semibold tabular-nums leading-none sm:text-5xl">
            {String(u.value).padStart(2, "0")}
          </span>
          <span className="mt-2.5 block text-[10px] font-medium tracking-[0.26em] text-[#E7EBF2]/75 uppercase">
            {u.label}
          </span>
        </div>
      ))}
    </div>
  );
};

import React, { useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { AgateBackdrop } from "../components/AgateBackdrop";

interface EnvelopeExperienceProps {
  guestName: string;
  celebrantName: string;
  age: number;
  eventTitle: string;
  onOpened: () => void;
}

type Stage = "closed" | "unsealing" | "opening" | "rising" | "expanding";

export const EnvelopeExperience: React.FC<EnvelopeExperienceProps> = ({
  guestName,
  celebrantName,
  age,
  eventTitle,
  onOpened,
}) => {
  const prefersReduced = useReducedMotion();
  const [stage, setStage] = useState<Stage>("closed");
  const [started, setStarted] = useState(false);

  useEffect(() => {
    if (!started) return undefined;
    setStage("unsealing");
    const t1 = window.setTimeout(() => setStage("opening"), 380);
    const t2 = window.setTimeout(() => setStage("rising"), 980);
    const t3 = window.setTimeout(() => setStage("expanding"), 1680);
    const t4 = window.setTimeout(() => onOpened(), 2250);
    return () => {
      window.clearTimeout(t1);
      window.clearTimeout(t2);
      window.clearTimeout(t3);
      window.clearTimeout(t4);
    };
  }, [started, onOpened]);

  const handleOpen = () => {
    if (started) return;
    if (prefersReduced) {
      onOpened();
      return;
    }
    setStarted(true);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      handleOpen();
    }
  };

  const isFlapOpen = stage === "opening" || stage === "rising" || stage === "expanding";
  const isCardRising = stage === "rising" || stage === "expanding";
  const isExpanding = stage === "expanding";

  return (
    <motion.div
      initial={{ opacity: 1 }}
      animate={{
        opacity: isExpanding ? 0 : 1,
        backgroundColor: isExpanding ? "#F7F9FC" : "#07162F",
      }}
      transition={{ duration: 0.55, ease: [0.4, 0, 0.2, 1] }}
      className="fixed inset-0 z-50 flex flex-col items-center justify-center overflow-hidden px-4 py-8"
      role="dialog"
      aria-modal="true"
      aria-label="Personalised birthday invitation envelope"
    >
      {/* Blue agate ambient backdrop */}
      <motion.div
        animate={{ opacity: isExpanding ? 0 : 1 }}
        transition={{ duration: 0.5 }}
        className="absolute inset-0"
      >
        <AgateBackdrop variant="hero" className="h-full w-full" />
      </motion.div>

      {/* Discreet skip button */}
      <button
        type="button"
        onClick={onOpened}
        className="absolute right-5 top-5 z-30 rounded-full border border-white/20 bg-white/5 px-4 py-1.5 text-xs tracking-[0.2em] text-[#E7EBF2]/80 uppercase backdrop-blur-sm transition hover:border-white/40 hover:bg-white/10 hover:text-white"
      >
        Skip animation
      </button>

      {/* Subtle header above envelope */}
      <motion.div
        animate={{ opacity: isCardRising ? 0 : 1, y: isCardRising ? -16 : 0 }}
        transition={{ duration: 0.45 }}
        className="relative z-10 mb-8 text-center"
      >
        <p className="text-[11px] font-medium tracking-[0.35em] text-[#E7EBF2]/75 uppercase">
          Private Invitation
        </p>
        <h1 className="font-display mt-2 text-2xl font-light tracking-[0.16em] text-white sm:text-3xl">
          {eventTitle}
        </h1>
      </motion.div>

      {/* Interactive 3D Envelope */}
      <div
        role="button"
        tabIndex={0}
        onClick={handleOpen}
        onKeyDown={handleKeyDown}
        aria-label="Tap to open your invitation"
        className="group relative z-20 w-full max-w-[360px] cursor-pointer select-none sm:max-w-[430px]"
        style={{ perspective: "1400px" }}
      >
        <motion.div
          animate={{
            scale: isExpanding ? 1.18 : 1,
            y: isExpanding ? 24 : 0,
          }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="relative aspect-[1.45/1] w-full"
        >
          {/* Ambient glow under envelope */}
          <div
            aria-hidden="true"
            className="absolute -inset-4 rounded-2xl bg-[#0F52BA]/25 blur-2xl transition duration-500 group-hover:bg-[#0F52BA]/40"
          />

          {/* Envelope back body */}
          <div className="envelope-paper relative h-full w-full overflow-visible rounded-lg border border-[#C0C0C0]/40 shadow-[0_30px_70px_-15px_rgba(0,0,0,0.75)]">
            {/* Inner metallic frame */}
            <div className="pointer-events-none absolute inset-2.5 rounded border border-[#E7EBF2]/20" />

            {/* Rising Invitation Card */}
            <motion.div
              initial={{ y: 0, opacity: 0.92, scale: 0.94 }}
              animate={
                isExpanding
                  ? { y: -155, opacity: 1, scale: 1.06 }
                  : isCardRising
                    ? { y: -118, opacity: 1, scale: 0.98 }
                    : { y: 0, opacity: 0, scale: 0.92 }
              }
              transition={{ duration: 0.72, ease: [0.22, 1, 0.36, 1] }}
              className="absolute inset-x-4 bottom-3 top-3 z-10 flex flex-col items-center justify-center rounded-md border border-[#C0C0C0]/70 bg-gradient-to-b from-white via-[#F9FBFE] to-[#E7EBF2] px-5 py-4 text-center shadow-2xl"
            >
              <div className="pointer-events-none absolute inset-2 rounded border border-[#002366]/15" />
              <span className="font-display silver-foil-dark-text text-4xl font-semibold leading-none sm:text-5xl">
                {age}
              </span>
              <span className="mt-1.5 text-[10px] font-medium tracking-[0.28em] text-[#002366]/70 uppercase">
                {celebrantName}
              </span>
              <div className="silver-hairline-dark my-2.5 h-px w-20" />
              <p className="font-display text-base italic text-[#07162F] sm:text-lg">
                {guestName}
              </p>
            </motion.div>

            {/* Front pocket (left, right, bottom folds) */}
            <svg
              aria-hidden="true"
              viewBox="0 0 400 275"
              preserveAspectRatio="none"
              className="pointer-events-none absolute inset-0 z-20 h-full w-full rounded-lg"
            >
              <defs>
                <linearGradient id="pocketLeft" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#07225A" />
                  <stop offset="100%" stopColor="#001B4D" />
                </linearGradient>
                <linearGradient id="pocketBottom" x1="0" y1="1" x2="0" y2="0">
                  <stop offset="0%" stopColor="#07162F" />
                  <stop offset="100%" stopColor="#002366" />
                </linearGradient>
                <linearGradient id="pocketEdge" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stopColor="#C0C0C0" stopOpacity="0.2" />
                  <stop offset="50%" stopColor="#FFFFFF" stopOpacity="0.7" />
                  <stop offset="100%" stopColor="#C0C0C0" stopOpacity="0.2" />
                </linearGradient>
              </defs>
              <polygon points="0,0 185,140 0,275" fill="url(#pocketLeft)" />
              <polygon points="400,0 215,140 400,275" fill="url(#pocketLeft)" />
              <polygon points="0,275 200,124 400,275" fill="url(#pocketBottom)" />
              <polyline
                points="0,275 200,124 400,275"
                fill="none"
                stroke="url(#pocketEdge)"
                strokeWidth="1.2"
              />
            </svg>

            {/* Top 3D Envelope Flap */}
            <motion.div
              initial={{ rotateX: 0 }}
              animate={{ rotateX: isFlapOpen ? -175 : 0 }}
              transition={{ duration: 0.65, ease: [0.4, 0, 0.2, 1] }}
              style={{
                transformOrigin: "top center",
                transformStyle: "preserve-3d",
                zIndex: isCardRising ? 5 : 25,
              }}
              className="pointer-events-none absolute inset-x-0 top-0 h-[58%]"
            >
              <svg
                aria-hidden="true"
                viewBox="0 0 400 160"
                preserveAspectRatio="none"
                className="h-full w-full drop-shadow-[0_12px_18px_rgba(0,0,0,0.45)]"
              >
                <defs>
                  <linearGradient id="flapGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#0B2E78" />
                    <stop offset="100%" stopColor="#002366" />
                  </linearGradient>
                </defs>
                <polygon points="0,0 400,0 200,152" fill="url(#flapGrad)" />
                <polyline
                  points="0,0 200,152 400,0"
                  fill="none"
                  stroke="#E7EBF2"
                  strokeOpacity="0.55"
                  strokeWidth="1.4"
                />
              </svg>
            </motion.div>

            {/* Metallic Silver Wax Seal */}
            <motion.div
              animate={
                stage === "closed"
                  ? { scale: 1, opacity: 1, y: 0 }
                  : { scale: 1.18, opacity: 0, y: -12 }
              }
              transition={{ duration: 0.38, ease: "easeOut" }}
              className="wax-seal-surface absolute left-1/2 top-[53%] z-30 flex h-[66px] w-[66px] -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border border-white/80 transition-transform duration-300 group-hover:scale-105 sm:h-[74px] sm:w-[74px]"
            >
              <div className="flex h-[54px] w-[54px] items-center justify-center rounded-full border border-[#002366]/25 sm:h-[60px] sm:w-[60px]">
                <span className="font-display text-2xl font-semibold tracking-wider text-[#002366] sm:text-3xl">
                  {age}
                </span>
              </div>
            </motion.div>
          </div>
        </motion.div>
      </div>

      {/* Discreet instruction */}
      <motion.div
        animate={{ opacity: stage === "closed" ? 1 : 0, y: stage === "closed" ? 0 : 12 }}
        transition={{ duration: 0.35 }}
        className="relative z-10 mt-9 text-center"
      >
        <p className="text-xs font-medium tracking-[0.26em] text-[#E7EBF2]/90 uppercase sm:text-sm">
          Tap to open your invitation.
        </p>
        <p className="mt-2 font-display text-base italic text-[#C0C0C0]">
          Prepared exclusively for {guestName}
        </p>
      </motion.div>
    </motion.div>
  );
};

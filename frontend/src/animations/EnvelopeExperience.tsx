import React, { useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import envelopeBackdrop from "../assets/luxury/envelope-backdrop.webp";
import silverCrown from "../assets/luxury/silver-crown.webp";
import linenBlue from "../assets/luxury/linen-blue.webp";
import silverWaxSeal from "../assets/luxury/silver-wax-seal.webp";
import agateCard from "../assets/luxury/agate-card.webp";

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
    const t2 = window.setTimeout(() => setStage("rising"), 1020);
    const t3 = window.setTimeout(() => setStage("expanding"), 1780);
    const t4 = window.setTimeout(() => onOpened(), 2380);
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
      animate={{ opacity: isExpanding ? 0 : 1 }}
      transition={{ duration: 0.6, ease: [0.4, 0, 0.2, 1] }}
      className="fixed inset-0 z-50 flex flex-col items-center justify-center overflow-hidden bg-[#F5F6F9] px-5 py-8"
      role="dialog"
      aria-modal="true"
      aria-label="Personalised birthday invitation envelope"
    >
      {/* Fine-art cotton watercolor paper backdrop with blue botanical washes */}
      <img
        src={envelopeBackdrop}
        alt=""
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 h-full w-full object-cover object-center select-none"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-gradient-to-b from-white/15 via-transparent to-white/15"
      />

      {/* Discreet skip button */}
      <button
        type="button"
        onClick={onOpened}
        className="absolute right-4 top-4 z-40 rounded-full border border-[#002366]/20 bg-white/75 px-4 py-1.5 text-[11px] font-medium tracking-[0.2em] text-[#002366]/80 uppercase shadow-sm backdrop-blur-md transition hover:border-[#002366]/45 hover:bg-white hover:text-[#002366]"
      >
        Skip animation
      </button>

      {/* Main Envelope Composition */}
      <div
        role="button"
        tabIndex={0}
        onClick={handleOpen}
        onKeyDown={handleKeyDown}
        aria-label="Tap to open your invitation"
        className="group relative z-20 mt-6 w-full max-w-[350px] cursor-pointer select-none sm:max-w-[440px]"
        style={{ perspective: "1600px" }}
      >
        {/* Photorealistic Metallic Silver Royal Crown resting above envelope */}
        <motion.div
          animate={{
            y: isFlapOpen ? -14 : 0,
            opacity: isCardRising ? 0 : 1,
            scale: isFlapOpen ? 0.96 : 1,
          }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="pointer-events-none relative z-10 mx-auto -mb-[6%] flex w-[56%] justify-center sm:w-[52%]"
        >
          <img
            src={silverCrown}
            alt=""
            aria-hidden="true"
            className="w-full object-contain mix-blend-multiply drop-shadow-[0_6px_12px_rgba(7,22,47,0.18)]"
          />
        </motion.div>

        {/* 3D Royal-Blue Cotton Linen Envelope */}
        <motion.div
          animate={{
            scale: isExpanding ? 1.15 : 1,
            y: isExpanding ? 26 : 0,
          }}
          transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
          className="relative aspect-[1.46/1] w-full"
        >
          {/* Realistic soft ground shadow on the watercolor paper */}
          <div
            aria-hidden="true"
            className="absolute -bottom-3.5 inset-x-3 h-8 rounded-[50%] bg-[#07162F]/35 blur-xl transition duration-500 group-hover:bg-[#07162F]/45"
          />

          {/* Envelope Outer Shell (Real Royal Linen Texture) */}
          <div
            className="relative h-full w-full overflow-visible rounded-[4px] shadow-[0_22px_45px_-12px_rgba(7,22,47,0.55),0_4px_12px_rgba(7,22,47,0.28)]"
            style={{
              backgroundImage: `url(${linenBlue})`,
              backgroundSize: "cover",
              backgroundPosition: "center",
            }}
          >
            {/* Subtle interior silver-pearl envelope liner (visible when flap lifts) */}
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-[3px] rounded-[2px] bg-gradient-to-b from-[#081F4A] via-[#0B2A63] to-[#06183A] shadow-inner"
            />

            {/* Rising Personalised Blue-Agate Invitation Card */}
            <motion.div
              initial={{ y: 0, opacity: 0, scale: 0.94 }}
              animate={
                isExpanding
                  ? { y: -175, opacity: 1, scale: 1.08 }
                  : isCardRising
                    ? { y: -132, opacity: 1, scale: 0.99 }
                    : { y: 0, opacity: 0, scale: 0.94 }
              }
              transition={{ duration: 0.78, ease: [0.22, 1, 0.36, 1] }}
              className="absolute inset-x-4 bottom-3 top-3 z-10 flex flex-col items-center justify-center overflow-hidden rounded-[4px] border border-[#C0C0C0]/80 px-5 py-4 text-center shadow-[0_18px_40px_rgba(7,22,47,0.35)]"
              style={{
                backgroundImage: `url(${agateCard})`,
                backgroundSize: "cover",
                backgroundPosition: "center",
              }}
            >
              <div className="rounded bg-white/60 px-4 py-2.5 backdrop-blur-[2px]">
                <p className="text-[9px] font-semibold tracking-[0.3em] text-[#002366]/80 uppercase">
                  {eventTitle}
                </p>
                <p className="font-script mt-1 text-3xl leading-none text-[#002366] sm:text-4xl">
                  {celebrantName}&rsquo;s {age}th
                </p>
                <div className="silver-hairline-dark mx-auto my-2 h-px w-16" />
                <p className="font-display text-sm font-semibold tracking-wide text-[#07162F] sm:text-base">
                  {guestName}
                </p>
              </div>
            </motion.div>

            {/* Front Envelope Pocket (Real Linen Texture clipped into realistic left, right & bottom folds) */}
            {/* Left fold */}
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-0 z-20 rounded-[4px]"
              style={{
                clipPath: "polygon(0 0, 50% 53%, 0 100%)",
                backgroundImage: `linear-gradient(125deg, rgba(255,255,255,0.06) 0%, rgba(0,0,0,0.22) 100%), url(${linenBlue})`,
                backgroundSize: "cover",
              }}
            />
            {/* Right fold */}
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-0 z-20 rounded-[4px]"
              style={{
                clipPath: "polygon(100% 0, 50% 53%, 100% 100%)",
                backgroundImage: `linear-gradient(235deg, rgba(255,255,255,0.04) 0%, rgba(0,0,0,0.28) 100%), url(${linenBlue})`,
                backgroundSize: "cover",
              }}
            />
            {/* Bottom fold */}
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-0 z-20 rounded-[4px]"
              style={{
                clipPath: "polygon(0 100%, 50% 48%, 100% 100%)",
                backgroundImage: `linear-gradient(0deg, rgba(0,0,0,0.26) 0%, rgba(255,255,255,0.05) 75%, rgba(255,255,255,0.12) 100%), url(${linenBlue})`,
                backgroundSize: "cover",
                filter: "drop-shadow(0 -2px 4px rgba(0,0,0,0.35))",
              }}
            />

            {/* Crisp paper crease hairline shadows */}
            <svg
              aria-hidden="true"
              viewBox="0 0 400 274"
              preserveAspectRatio="none"
              className="pointer-events-none absolute inset-0 z-20 h-full w-full"
            >
              <line x1="0" y1="274" x2="200" y2="132" stroke="rgba(255,255,255,0.12)" strokeWidth="1" />
              <line x1="400" y1="274" x2="200" y2="132" stroke="rgba(0,0,0,0.35)" strokeWidth="1" />
            </svg>

            {/* 3D Rotating Triangular Top Flap (Real Linen Texture + Realistic Cast Shadow) */}
            <motion.div
              initial={{ rotateX: 0 }}
              animate={{ rotateX: isFlapOpen ? -178 : 0 }}
              transition={{ duration: 0.7, ease: [0.4, 0, 0.2, 1] }}
              style={{
                transformOrigin: "top center",
                transformStyle: "preserve-3d",
                zIndex: isCardRising ? 5 : 25,
              }}
              className="pointer-events-none absolute inset-x-0 top-0 h-[62%]"
            >
              <div
                className="h-full w-full"
                style={{
                  filter: isFlapOpen
                    ? "drop-shadow(0 -4px 8px rgba(7,22,47,0.25))"
                    : "drop-shadow(0 8px 12px rgba(4,12,28,0.62))",
                }}
              >
                <div
                  className="h-full w-full rounded-t-[4px]"
                  style={{
                    clipPath: "polygon(0 0, 100% 0, 50% 96%)",
                    backgroundImage: `linear-gradient(180deg, rgba(255,255,255,0.10) 0%, rgba(0,0,0,0.05) 55%, rgba(0,0,0,0.22) 100%), url(${linenBlue})`,
                    backgroundSize: "cover",
                    backgroundPosition: "top center",
                  }}
                />
              </div>
            </motion.div>

            {/* Photorealistic Molten Silver "17" Wax Seal */}
            <motion.div
              animate={
                stage === "closed"
                  ? { scale: 1, opacity: 1, y: 0, rotate: 0 }
                  : { scale: 1.16, opacity: 0, y: -14, rotate: -6 }
              }
              transition={{ duration: 0.4, ease: "easeOut" }}
              className="pointer-events-none absolute left-1/2 top-[59%] z-30 h-[78px] w-[78px] -translate-x-1/2 -translate-y-1/2 transition-transform duration-300 group-hover:scale-105 sm:h-[90px] sm:w-[90px]"
            >
              <img
                src={silverWaxSeal}
                alt={`Metallic silver wax seal stamped ${age}`}
                className="h-full w-full object-contain drop-shadow-[0_8px_14px_rgba(3,10,24,0.72)]"
              />
            </motion.div>
          </div>
        </motion.div>
      </div>

      {/* Discreet luxury caption */}
      <motion.div
        animate={{ opacity: stage === "closed" ? 1 : 0, y: stage === "closed" ? 0 : 12 }}
        transition={{ duration: 0.35 }}
        className="relative z-20 mt-10 text-center"
      >
        <p className="rounded-full border border-[#002366]/15 bg-white/75 px-5 py-2 text-[11px] font-semibold tracking-[0.26em] text-[#002366] uppercase shadow-sm backdrop-blur-sm sm:text-xs">
          Tap to open your invitation.
        </p>
        <p className="font-display mt-3 text-lg italic text-[#07162F]/80">
          Exclusively prepared for <span className="font-semibold text-[#002366]">{guestName}</span>
        </p>
      </motion.div>
    </motion.div>
  );
};

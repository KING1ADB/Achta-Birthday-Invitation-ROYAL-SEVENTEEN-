import React from "react";

interface AgateProps {
  variant?: "hero" | "corner-top" | "corner-bottom";
  className?: string;
}

/**
 * Custom lightweight SVG blue-agate layered mineral textures with metallic silver veins.
 */
export const AgateBackdrop: React.FC<AgateProps> = ({ variant = "hero", className = "" }) => {
  if (variant === "corner-top") {
    return (
      <svg
        aria-hidden="true"
        viewBox="0 0 800 220"
        preserveAspectRatio="none"
        className={`pointer-events-none select-none ${className}`}
      >
        <defs>
          <linearGradient id="agateTop1" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#07162F" />
            <stop offset="55%" stopColor="#002366" />
            <stop offset="100%" stopColor="#0F52BA" />
          </linearGradient>
          <linearGradient id="agateVeinTop" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#C0C0C0" stopOpacity="0.1" />
            <stop offset="35%" stopColor="#FFFFFF" stopOpacity="0.95" />
            <stop offset="65%" stopColor="#C0C0C0" stopOpacity="0.7" />
            <stop offset="100%" stopColor="#E7EBF2" stopOpacity="0.15" />
          </linearGradient>
        </defs>
        <path
          d="M0,0 L800,0 L800,90 C680,155 560,60 410,125 C260,190 130,115 0,165 Z"
          fill="url(#agateTop1)"
          opacity="0.96"
        />
        <path
          d="M0,0 L800,0 L800,62 C660,120 530,36 390,94 C245,152 125,85 0,130 Z"
          fill="#0F52BA"
          opacity="0.34"
        />
        <path
          d="M0,152 C140,104 265,176 415,112 C565,48 680,142 800,78"
          fill="none"
          stroke="url(#agateVeinTop)"
          strokeWidth="2.2"
        />
        <path
          d="M0,174 C145,128 270,200 420,136 C570,74 685,164 800,102"
          fill="none"
          stroke="url(#agateVeinTop)"
          strokeWidth="1"
          opacity="0.65"
        />
      </svg>
    );
  }

  if (variant === "corner-bottom") {
    return (
      <svg
        aria-hidden="true"
        viewBox="0 0 800 220"
        preserveAspectRatio="none"
        className={`pointer-events-none select-none ${className}`}
      >
        <defs>
          <linearGradient id="agateBot1" x1="0" y1="1" x2="1" y2="0">
            <stop offset="0%" stopColor="#07162F" />
            <stop offset="50%" stopColor="#002366" />
            <stop offset="100%" stopColor="#0F52BA" />
          </linearGradient>
          <linearGradient id="agateVeinBot" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#E7EBF2" stopOpacity="0.15" />
            <stop offset="40%" stopColor="#FFFFFF" stopOpacity="0.9" />
            <stop offset="75%" stopColor="#C0C0C0" stopOpacity="0.65" />
            <stop offset="100%" stopColor="#C0C0C0" stopOpacity="0.1" />
          </linearGradient>
        </defs>
        <path
          d="M0,220 L800,220 L800,65 C655,120 530,45 385,110 C245,172 135,95 0,145 Z"
          fill="url(#agateBot1)"
          opacity="0.96"
        />
        <path
          d="M0,134 C135,84 250,162 390,98 C535,34 660,110 800,54"
          fill="none"
          stroke="url(#agateVeinBot)"
          strokeWidth="2.2"
        />
        <path
          d="M0,112 C140,66 255,140 395,78 C540,18 665,88 800,36"
          fill="none"
          stroke="url(#agateVeinBot)"
          strokeWidth="1"
          opacity="0.55"
        />
      </svg>
    );
  }

  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 1200 720"
      preserveAspectRatio="xMidYMid slice"
      className={`pointer-events-none select-none ${className}`}
    >
      <defs>
        <radialGradient id="agateGlow" cx="50%" cy="38%" r="65%">
          <stop offset="0%" stopColor="#0F52BA" stopOpacity="0.42" />
          <stop offset="55%" stopColor="#002366" stopOpacity="0.88" />
          <stop offset="100%" stopColor="#07162F" stopOpacity="1" />
        </radialGradient>
        <linearGradient id="veinMain" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#C0C0C0" stopOpacity="0.05" />
          <stop offset="30%" stopColor="#E7EBF2" stopOpacity="0.55" />
          <stop offset="52%" stopColor="#FFFFFF" stopOpacity="0.9" />
          <stop offset="78%" stopColor="#C0C0C0" stopOpacity="0.4" />
          <stop offset="100%" stopColor="#C0C0C0" stopOpacity="0.05" />
        </linearGradient>
      </defs>
      <rect width="1200" height="720" fill="url(#agateGlow)" />
      {/* Mineral bands */}
      <path
        d="M-60,180 C180,90 360,260 640,150 C900,50 1050,150 1260,80 L1260,0 L-60,0 Z"
        fill="#0F52BA"
        opacity="0.24"
      />
      <path
        d="M-60,120 C210,40 400,200 690,95 C920,15 1080,95 1260,35 L1260,0 L-60,0 Z"
        fill="#07162F"
        opacity="0.45"
      />
      <path
        d="M-60,600 C220,490 480,670 790,540 C990,460 1120,520 1260,470 L1260,720 L-60,720 Z"
        fill="#0F52BA"
        opacity="0.22"
      />
      {/* Metallic silver veins */}
      <path
        d="M-40,192 C200,104 375,274 655,164 C915,64 1065,162 1250,92"
        fill="none"
        stroke="url(#veinMain)"
        strokeWidth="1.8"
      />
      <path
        d="M-40,214 C210,126 385,296 665,186 C925,86 1075,184 1250,114"
        fill="none"
        stroke="url(#veinMain)"
        strokeWidth="0.8"
        opacity="0.6"
      />
      <path
        d="M-40,588 C230,478 490,656 800,526 C1000,446 1130,506 1250,456"
        fill="none"
        stroke="url(#veinMain)"
        strokeWidth="1.6"
      />
    </svg>
  );
};

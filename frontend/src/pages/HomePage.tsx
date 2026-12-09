import React from "react";
import { Link } from "react-router";
import { Lock } from "lucide-react";
import { SilverDivider } from "../components/SilverDivider";
import agateHero from "../assets/luxury/agate-hero.webp";

export const HomePage: React.FC = () => (
  <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#07162F] px-5 py-16 text-white">
    <img
      src={agateHero}
      alt=""
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 h-full w-full object-cover object-left"
    />
    <div className="pointer-events-none absolute inset-0 bg-[#07162F]/45" />
    <div className="relative z-10 w-full max-w-lg rounded-3xl border border-[#C0C0C0]/45 bg-[#07162F]/75 p-10 text-center shadow-2xl backdrop-blur-md">
      <p className="text-[11px] font-medium tracking-[0.34em] text-[#E7EBF2]/85 uppercase">
        A Celebration in Blue &amp; Silver
      </p>
      <p className="font-display silver-foil-text mt-2 text-7xl font-semibold leading-none sm:text-8xl">
        17<span className="align-top text-2xl">TH</span>
      </p>
      <h1 className="font-script mt-1 text-5xl font-normal text-white sm:text-6xl">
        Royal Seventeen
      </h1>
      <SilverDivider dark className="mx-auto my-6 max-w-xs" />
      <p className="text-sm leading-relaxed text-[#E7EBF2]/85">
        This is a private birthday celebration. Please open the personal invitation link sent to you to view your invitation and confirm your attendance.
      </p>
      <div className="mt-8 flex items-center justify-center">
        <Link
          to="/admin"
          className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/10 px-5 py-2 text-xs font-medium tracking-[0.2em] text-[#E7EBF2] uppercase transition hover:border-white/50 hover:bg-white/20 hover:text-white"
        >
          <Lock className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Host Dashboard</span>
        </Link>
      </div>
    </div>
  </main>
);

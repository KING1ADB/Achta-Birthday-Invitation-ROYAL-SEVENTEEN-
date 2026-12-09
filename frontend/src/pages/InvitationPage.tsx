import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { motion } from "motion/react";
import {
  Calendar,
  Clock,
  ExternalLink,
  Gift,
  Lock,
  MailOpen,
  MapPin,
  Shirt,
  Sparkles,
} from "lucide-react";
import { EnvelopeExperience } from "../animations/EnvelopeExperience";
import { LiveCountdown } from "../components/LiveCountdown";
import { RsvpSection } from "../components/RsvpSection";
import { SilverDivider } from "../components/SilverDivider";
import { ApiError, publicApi } from "../services/api";
import type { PublicGuest, PublicInvitationResponse } from "../types/api";
import agateHero from "../assets/luxury/agate-hero.webp";
import agateCard from "../assets/luxury/agate-card.webp";
import silverCrown from "../assets/luxury/silver-crown.webp";

function splitOrdinal(age: number): { num: string; suffix: string } {
  const mod100 = age % 100;
  let suffix = "TH";
  if (mod100 < 11 || mod100 > 13) {
    if (age % 10 === 1) suffix = "ST";
    else if (age % 10 === 2) suffix = "ND";
    else if (age % 10 === 3) suffix = "RD";
  }
  return { num: String(age), suffix };
}

export const InvitationPage: React.FC = () => {
  const { token = "" } = useParams();
  const [data, setData] = useState<PublicInvitationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ code: string; message: string } | null>(null);
  const [envelopeOpen, setEnvelopeOpen] = useState<boolean>(() => {
    try {
      return sessionStorage.getItem(`rs_opened_${token}`) === "1";
    } catch {
      return false;
    }
  });

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    publicApi
      .getInvitation(token)
      .then((res) => {
        if (!active) return;
        setData(res);
        if (res.event.website_title) {
          document.title = res.event.website_title;
        }
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof ApiError) {
          setError({ code: err.code, message: err.message });
        } else {
          setError({
            code: "network_error",
            message: "Unable to load your invitation right now. Please check your connection and try again.",
          });
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const handleEnvelopeOpened = useCallback(() => {
    setEnvelopeOpen(true);
    try {
      sessionStorage.setItem(`rs_opened_${token}`, "1");
    } catch {
      // ignore
    }
    publicApi.recordOpen(token).catch(() => {});
  }, [token]);

  const handleGuestUpdated = (guest: PublicGuest) => {
    setData((prev) => (prev ? { ...prev, guest } : prev));
  };

  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#07162F] px-6 text-center text-white">
        <div className="h-12 w-12 animate-spin rounded-full border-2 border-[#E7EBF2]/20 border-t-[#E7EBF2]" />
        <p className="mt-5 text-xs tracking-[0.28em] text-[#E7EBF2]/75 uppercase">
          Preparing your invitation
        </p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#07162F] px-5 py-16 text-white">
        <img
          src={agateHero}
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-85"
        />
        <div
          data-testid="invitation-error"
          className="relative z-10 max-w-md rounded-2xl border border-[#C0C0C0]/45 bg-[#07162F]/80 p-8 text-center shadow-2xl backdrop-blur-md sm:p-10"
        >
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full border border-[#C0C0C0]/50 bg-white/5">
            <Lock className="h-6 w-6 text-[#E7EBF2]" aria-hidden="true" />
          </div>
          <p className="mt-5 text-[11px] font-medium tracking-[0.3em] text-[#C0C0C0] uppercase">
            Royal Seventeen
          </p>
          <h1 className="font-display mt-2 text-3xl font-normal text-white">
            Invitation Unavailable
          </h1>
          <SilverDivider dark className="my-5" />
          <p className="text-sm leading-relaxed text-[#E7EBF2]/85">
            {error?.message || "This invitation link is not valid."}
          </p>
        </div>
      </main>
    );
  }

  const { guest, event, texts, rsvp, server_time } = data;
  const ord = splitOrdinal(event.age);
  const startDate = new Date(event.start_iso);
  const weekdayUpper = startDate.toLocaleDateString("en-US", { weekday: "long", timeZone: event.timezone }).toUpperCase();
  const monthUpper = startDate.toLocaleDateString("en-US", { month: "long", timeZone: event.timezone }).toUpperCase();
  const dayNum = startDate.toLocaleDateString("en-US", { day: "numeric", timeZone: event.timezone });
  const yearNum = startDate.toLocaleDateString("en-US", { year: "numeric", timeZone: event.timezone });

  return (
    <>
      {!envelopeOpen && (
        <EnvelopeExperience
          guestName={guest.display_name}
          celebrantName={event.celebrant_name}
          age={event.age}
          eventTitle={event.title}
          onOpened={handleEnvelopeOpened}
        />
      )}

      <div className="min-h-screen bg-[#07162F] bg-[radial-gradient(ellipse_at_top,_#102E63_0%,_#07162F_65%)] pb-16 pt-0 sm:px-4 sm:py-10">
        {guest.is_test && (
          <div className="mx-auto mb-4 max-w-[780px] rounded-lg border border-[#C0C0C0]/35 bg-[#0B2352]/90 px-4 py-2.5 text-center text-xs font-medium tracking-wide text-[#E7EBF2] backdrop-blur sm:rounded-xl">
            Sample Preview Invitation — Responses here do not affect live attendance statistics.
          </div>
        )}

        {/* Long Vertical Luxury Couture Invitation Composition */}
        <motion.main
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
          className="relative mx-auto max-w-[780px] overflow-hidden border border-[#C0C0C0]/45 bg-white shadow-[0_32px_90px_-18px_rgba(0,0,0,0.75)] sm:rounded-3xl"
        >
          {/* ================= HERO SECTION (Blue Agate & Silver Geode Starlight) ================= */}
          <header className="relative min-h-[600px] overflow-hidden bg-[#081F4A] px-6 pb-16 pt-14 text-center text-white sm:min-h-[680px] sm:px-14 sm:pb-20 sm:pt-18">
            <img
              src={agateHero}
              alt=""
              aria-hidden="true"
              className="pointer-events-none absolute inset-0 h-full w-full object-cover object-left select-none"
            />
            {/* Gentle readability vignette on the right side without hiding the left agate crystal */}
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-0 bg-gradient-to-r from-transparent via-[#071C44]/35 to-[#071C44]/65"
            />
            {/* Delicate silver inset couture frame */}
            <div
              aria-hidden="true"
              className="pointer-events-none absolute inset-4 rounded-2xl border border-white/20 sm:inset-6"
            />

            <div className="relative z-10 mx-auto max-w-md pl-8 sm:pl-24">
              <p className="text-[11px] font-medium tracking-[0.34em] text-[#E7EBF2] uppercase drop-shadow">
                You Are Invited To The
              </p>

              {/* Dramatic Serif 17 + Superscript TH */}
              <div className="mt-3 flex items-start justify-center">
                <span className="font-display silver-foil-text text-[6.8rem] font-semibold leading-[0.88] tracking-tight drop-shadow-[0_10px_24px_rgba(0,0,0,0.45)] sm:text-[8.8rem]">
                  {ord.num}
                </span>
                <span className="font-display silver-foil-text mt-2 ml-1 text-2xl font-semibold tracking-widest sm:mt-3 sm:text-3xl">
                  {ord.suffix}
                </span>
              </div>

              {/* Flowing Calligraphic "Birthday" + Glowing Silver Light Flare */}
              <p className="font-script -mt-2 text-6xl font-normal leading-none text-white drop-shadow-[0_4px_18px_rgba(192,216,255,0.45)] sm:text-7xl">
                Birthday
              </p>
              <div
                aria-hidden="true"
                className="mx-auto my-3 h-[2px] w-52 bg-gradient-to-r from-transparent via-white to-transparent opacity-90 shadow-[0_0_16px_3px_rgba(255,255,255,0.75)]"
              />

              <p className="mt-4 text-[11px] font-medium tracking-[0.32em] text-[#E7EBF2]/90 uppercase">
                Celebration Of
              </p>

              <h1 className="font-script mt-2 text-6xl font-normal leading-tight text-white drop-shadow-[0_4px_20px_rgba(192,216,255,0.5)] sm:text-7xl">
                {event.celebrant_name}
              </h1>

              <p className="mt-1 text-[10px] font-medium tracking-[0.36em] text-[#C0C0C0] uppercase">
                {event.title} &bull; {event.subtitle}
              </p>

              {event.has_portrait && (
                <div className="mt-7 flex justify-center">
                  <div className="rounded-full border-2 border-[#E7EBF2]/80 p-1.5 shadow-[0_0_30px_rgba(255,255,255,0.22)]">
                    <img
                      src={`/api/v1/invitations/${encodeURIComponent(token)}/portrait`}
                      alt={`Portrait of ${event.celebrant_name}`}
                      loading="eager"
                      className="h-32 w-32 rounded-full object-cover sm:h-40 sm:w-40"
                    />
                  </div>
                </div>
              )}

              {/* Classic Editorial Date Bar (inspired by Image 1) */}
              <div className="mt-8 inline-block rounded-xl border border-white/20 bg-[#07162F]/40 px-5 py-3.5 backdrop-blur-xs">
                <p className="text-[11px] font-semibold tracking-[0.34em] text-[#E7EBF2] uppercase">
                  {monthUpper} {yearNum}
                </p>
                <div className="mt-1.5 flex items-center justify-center gap-3.5 text-white">
                  <span className="text-xs font-medium tracking-[0.2em] uppercase">{weekdayUpper}</span>
                  <span className="h-7 w-px bg-white/55" aria-hidden="true" />
                  <span className="font-display text-4xl font-semibold leading-none">{dayNum}</span>
                  <span className="h-7 w-px bg-white/55" aria-hidden="true" />
                  <span className="text-xs font-medium tracking-[0.16em] uppercase">AT {event.time_display}</span>
                </div>
              </div>
            </div>
          </header>

          {/* ================= PERSONALISED GREETING (Shades of Blue Agate Stationery Card) ================= */}
          <section
            aria-labelledby="greeting-heading"
            className="relative overflow-hidden px-6 py-20 text-center sm:px-14 sm:py-24"
            style={{
              backgroundImage: `url(${agateCard})`,
              backgroundSize: "cover",
              backgroundPosition: "center",
            }}
          >
            <div className="relative z-10 mx-auto max-w-lg rounded-2xl border border-white/75 bg-white/78 px-6 py-10 shadow-[0_20px_50px_-20px_rgba(7,22,47,0.22)] backdrop-blur-md sm:px-10 sm:py-12">
              <img
                src={silverCrown}
                alt=""
                aria-hidden="true"
                className="mx-auto mb-3 h-10 object-contain opacity-90 mix-blend-multiply"
              />
              <p className="text-[11px] font-semibold tracking-[0.34em] text-[#0F52BA] uppercase">
                Personal Invitation
              </p>
              <h2
                id="greeting-heading"
                data-testid="guest-display-name"
                className="font-display silver-foil-dark-text mt-3 text-4xl font-semibold tracking-wide sm:text-5xl"
              >
                {guest.display_name}
              </h2>

              <SilverDivider className="mx-auto my-6 max-w-xs" />

              <p className="font-display mx-auto max-w-md text-xl italic leading-relaxed text-[#002366] sm:text-2xl">
                &ldquo;{texts.exclusive}&rdquo;
              </p>
              <p className="mx-auto mt-5 max-w-md text-sm leading-7 text-[#07162F]/85 sm:text-base">
                {texts.message}
              </p>
            </div>
          </section>

          {/* ================= EVENT INFORMATION (4 SECTIONS) ================= */}
          <section
            aria-labelledby="details-heading"
            className="bg-[#F4F7FC] px-6 py-14 sm:px-12 sm:py-16"
          >
            <div className="text-center">
              <p className="text-[11px] font-semibold tracking-[0.32em] text-[#0F52BA] uppercase">
                Celebration Details
              </p>
              <h2
                id="details-heading"
                className="font-display mt-2 text-3xl font-semibold text-[#002366] sm:text-4xl"
              >
                An Afternoon to Remember
              </h2>
            </div>

            <div className="mt-9 grid gap-4 sm:grid-cols-2">
              {/* Date */}
              <div className="rounded-2xl border border-[#C0C0C0]/60 bg-white p-6 text-center shadow-[0_10px_28px_-14px_rgba(0,35,102,0.18)]">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full border border-[#002366]/15 bg-[#002366]/6 text-[#002366]">
                  <Calendar className="h-5 w-5" aria-hidden="true" />
                </div>
                <p className="mt-4 text-[10px] font-semibold tracking-[0.28em] text-[#0F52BA] uppercase">
                  Date
                </p>
                <p className="font-display mt-1.5 text-2xl font-semibold text-[#002366]">
                  {event.date_display}
                </p>
              </div>

              {/* Time */}
              <div className="rounded-2xl border border-[#C0C0C0]/60 bg-white p-6 text-center shadow-[0_10px_28px_-14px_rgba(0,35,102,0.18)]">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full border border-[#002366]/15 bg-[#002366]/6 text-[#002366]">
                  <Clock className="h-5 w-5" aria-hidden="true" />
                </div>
                <p className="mt-4 text-[10px] font-semibold tracking-[0.28em] text-[#0F52BA] uppercase">
                  Time
                </p>
                <p className="font-display mt-1.5 text-2xl font-semibold text-[#002366]">
                  {event.time_display}
                </p>
                <p className="mt-1 text-xs text-[#07162F]/55">{event.timezone}</p>
              </div>

              {/* Venue */}
              <div className="rounded-2xl border border-[#C0C0C0]/60 bg-white p-6 text-center shadow-[0_10px_28px_-14px_rgba(0,35,102,0.18)]">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full border border-[#002366]/15 bg-[#002366]/6 text-[#002366]">
                  <MapPin className="h-5 w-5" aria-hidden="true" />
                </div>
                <p className="mt-4 text-[10px] font-semibold tracking-[0.28em] text-[#0F52BA] uppercase">
                  Venue
                </p>
                <p className="font-display mt-1.5 text-2xl font-semibold text-[#002366]">
                  {event.venue_name}
                </p>
                {event.venue_detail && (
                  <p className="mt-1 text-xs font-medium text-[#07162F]/65">{event.venue_detail}</p>
                )}
                {event.directions_url && (
                  <a
                    href={event.directions_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="mt-4 inline-flex items-center gap-1.5 rounded-full border border-[#002366]/25 px-4 py-1.5 text-xs font-medium text-[#002366] transition hover:border-[#002366] hover:bg-[#002366] hover:text-white"
                  >
                    <span>Directions</span>
                    <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  </a>
                )}
              </div>

              {/* Dress code */}
              <div className="rounded-2xl border border-[#C0C0C0]/60 bg-white p-6 text-center shadow-[0_10px_28px_-14px_rgba(0,35,102,0.18)]">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full border border-[#002366]/15 bg-[#002366]/6 text-[#002366]">
                  <Shirt className="h-5 w-5" aria-hidden="true" />
                </div>
                <p className="mt-4 text-[10px] font-semibold tracking-[0.28em] text-[#0F52BA] uppercase">
                  Dress Code
                </p>
                <p className="font-display mt-1.5 text-2xl font-semibold text-[#002366]">
                  {event.dress_code}
                </p>
                <p className="mt-1 text-xs text-[#07162F]/55">Refined white &amp; silver touches</p>
              </div>
            </div>
          </section>

          {/* ================= CHIC EN BLANC DRESS CODE SECTION ================= */}
          <section
            aria-labelledby="dresscode-heading"
            className="relative overflow-hidden bg-white px-6 py-14 text-center sm:px-14 sm:py-16"
          >
            <div className="mx-auto max-w-xl rounded-2xl border border-[#C0C0C0]/70 bg-gradient-to-b from-white via-[#F9FBFE] to-[#E7EBF2]/65 p-8 shadow-inner sm:p-10">
              <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full border border-[#C0C0C0] bg-white text-[#002366] shadow-sm">
                <Sparkles className="h-5 w-5" aria-hidden="true" />
              </div>
              <p className="mt-4 text-[10px] font-semibold tracking-[0.3em] text-[#0F52BA] uppercase">
                Style Guide
              </p>
              <h2
                id="dresscode-heading"
                className="font-display mt-2 text-3xl font-semibold text-[#002366] sm:text-4xl"
              >
                {event.dress_code}
              </h2>
              <SilverDivider className="mx-auto my-5 max-w-[180px]" />
              <p className="text-sm leading-7 text-[#07162F]/80">
                {event.dress_code_description}
              </p>
              <div className="mt-6 flex items-center justify-center gap-3" aria-label="Suggested colour palette">
                {[
                  { name: "Pure White", hex: "#FFFFFF" },
                  { name: "Pearl", hex: "#F7F9FC" },
                  { name: "Platinum", hex: "#E7EBF2" },
                  { name: "Silver Accent", hex: "#C0C0C0" },
                ].map((s) => (
                  <div key={s.name} className="flex flex-col items-center gap-1.5">
                    <span
                      style={{ backgroundColor: s.hex }}
                      className="h-7 w-7 rounded-full border border-[#002366]/20 shadow-sm"
                    />
                    <span className="text-[10px] text-[#07162F]/60">{s.name}</span>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {/* ================= LIVE COUNTDOWN ================= */}
          <section
            aria-labelledby="countdown-heading"
            className="bg-[#F4F7FC] px-6 py-12 sm:px-12 sm:py-16"
          >
            <div className="text-center">
              <p className="text-[11px] font-semibold tracking-[0.3em] text-[#0F52BA] uppercase">
                Counting Down
              </p>
              <h2
                id="countdown-heading"
                className="font-display mt-2 text-3xl font-semibold text-[#002366] sm:text-4xl"
              >
                Until the Celebration Begins
              </h2>
            </div>
            <div className="mt-8">
              <LiveCountdown
                targetIso={event.start_iso}
                serverTimeIso={server_time}
                completionMessage={texts.countdown_complete}
              />
            </div>
          </section>

          {/* ================= RSVP SECTION ================= */}
          <div className="bg-white px-6 py-12 sm:px-12 sm:py-16">
            <RsvpSection
              token={token}
              guest={guest}
              rsvpOpen={rsvp.open}
              deadlineIso={rsvp.deadline_iso}
              question={texts.rsvp_question}
              yesMessage={texts.rsvp_yes}
              noMessage={texts.rsvp_no}
              plusOneQuestion={texts.plus_one_question}
              onUpdated={handleGuestUpdated}
            />

            {/* ================= WISHLIST CTA ================= */}
            <div className="relative mt-10 overflow-hidden rounded-2xl border border-[#C0C0C0]/60 bg-[#07162F] p-7 text-center text-white shadow-xl sm:p-9">
              <img
                src={agateHero}
                alt=""
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 h-full w-full object-cover object-left opacity-80"
              />
              <div className="pointer-events-none absolute inset-0 bg-[#07162F]/55" />
              <div className="relative z-10">
                <p className="text-[10px] font-medium tracking-[0.32em] text-[#E7EBF2]/85 uppercase">
                  Gift Inspiration
                </p>
                <h3 className="font-display mt-2 text-2xl font-normal tracking-wide sm:text-3xl">
                  Curated Birthday Wishlist
                </h3>
                <p className="mx-auto mt-2 max-w-md text-xs leading-relaxed text-[#E7EBF2]/85 sm:text-sm">
                  Your presence is the greatest gift. If you would also like a little inspiration, explore the curated wishlist.
                </p>
                <Link
                  to={`/invite/${encodeURIComponent(token)}/wishlist`}
                  data-testid="wishlist-link"
                  className="mt-5 inline-flex min-h-[48px] items-center justify-center gap-2 rounded-full border border-[#E7EBF2]/80 bg-white px-7 py-2.5 text-xs font-semibold tracking-[0.2em] text-[#002366] uppercase shadow-lg transition hover:bg-[#E7EBF2]"
                >
                  <Gift className="h-4 w-4" aria-hidden="true" />
                  <span>My Wishlist</span>
                </Link>
              </div>
            </div>
          </div>

          {/* ================= FOOTER ================= */}
          <footer className="relative overflow-hidden bg-[#07162F] px-6 pb-10 pt-12 text-center text-[#E7EBF2]/80">
            <div className="relative z-10 mx-auto max-w-md space-y-3">
              {event.contact_information && (
                <p className="text-xs leading-relaxed text-white/90">{event.contact_information}</p>
              )}
              <p className="text-[11px] leading-relaxed text-[#E7EBF2]/65">
                This invitation link is private and unique to {guest.display_name}. Please do not forward it, as anyone with the link can view or update this RSVP.
              </p>
              <div className="pt-2">
                <button
                  type="button"
                  onClick={() => setEnvelopeOpen(false)}
                  className="inline-flex items-center gap-1.5 text-[11px] tracking-[0.2em] text-[#C0C0C0] uppercase transition hover:text-white"
                >
                  <MailOpen className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Replay envelope</span>
                </button>
              </div>
            </div>
          </footer>
        </motion.main>
      </div>
    </>
  );
};

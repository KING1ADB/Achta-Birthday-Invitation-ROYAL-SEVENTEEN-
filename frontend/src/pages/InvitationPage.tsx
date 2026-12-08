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
import { AgateBackdrop } from "../components/AgateBackdrop";
import { LiveCountdown } from "../components/LiveCountdown";
import { RsvpSection } from "../components/RsvpSection";
import { SilverDivider } from "../components/SilverDivider";
import { ApiError, publicApi } from "../services/api";
import type { PublicGuest, PublicInvitationResponse } from "../types/api";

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
        <AgateBackdrop variant="hero" className="absolute inset-0 h-full w-full opacity-90" />
        <div
          data-testid="invitation-error"
          className="relative z-10 max-w-md rounded-2xl border border-[#C0C0C0]/40 bg-[#07162F]/80 p-8 text-center backdrop-blur-md shadow-2xl sm:p-10"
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

      <div className="min-h-screen bg-[#E7EBF2] pb-16 pt-0 sm:px-4 sm:py-10">
        {guest.is_test && (
          <div className="mx-auto mb-4 max-w-[780px] rounded-lg border border-[#0F52BA]/30 bg-[#002366] px-4 py-2.5 text-center text-xs font-medium tracking-wide text-[#E7EBF2] sm:rounded-xl">
            Sample Preview Invitation — Responses here do not affect live attendance statistics.
          </div>
        )}

        {/* Long Vertical Luxury Invitation Composition */}
        <motion.main
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
          className="silver-border-card relative mx-auto max-w-[780px] overflow-hidden bg-white sm:rounded-3xl"
        >
          {/* ================= HERO SECTION ================= */}
          <header className="relative overflow-hidden bg-[#07162F] px-6 pb-20 pt-14 text-center text-white sm:px-12 sm:pb-24 sm:pt-18">
            <AgateBackdrop variant="hero" className="absolute inset-0 h-full w-full" />

            <div className="relative z-10 mx-auto max-w-lg">
              <div className="mb-4 flex items-center justify-center gap-2">
                <span className="text-[11px] font-medium tracking-[0.34em] text-[#E7EBF2]/85 uppercase">
                  {event.subtitle}
                </span>
              </div>

              {/* Decorative 17 */}
              <div className="relative my-3 inline-flex items-center justify-center">
                <span
                  aria-hidden="true"
                  className="font-display silver-foil-text select-none text-[7.2rem] font-normal leading-none tracking-[0.06em] sm:text-[9.5rem]"
                >
                  {event.age}
                </span>
              </div>

              <p className="font-script -mt-3 text-3xl text-[#E7EBF2] sm:text-4xl">
                {event.celebrant_name}&rsquo;s {event.age_ordinal} Birthday
              </p>

              <h1 className="font-display mt-3 text-3xl font-light tracking-[0.22em] text-white uppercase sm:text-4xl">
                {event.title}
              </h1>

              <SilverDivider dark className="mx-auto mt-7 max-w-xs" />

              {event.has_portrait && (
                <div className="mt-8 flex justify-center">
                  <div className="rounded-full border-2 border-[#E7EBF2]/65 p-1.5 shadow-2xl">
                    <img
                      src={`/api/v1/invitations/${encodeURIComponent(token)}/portrait`}
                      alt={`Portrait of ${event.celebrant_name}`}
                      loading="eager"
                      className="h-36 w-36 rounded-full object-cover sm:h-44 sm:w-44"
                    />
                  </div>
                </div>
              )}
            </div>
          </header>

          {/* ================= PERSONALISED GREETING ================= */}
          <section
            aria-labelledby="greeting-heading"
            className="relative px-6 py-12 text-center sm:px-14 sm:py-16"
          >
            <p className="text-[11px] font-semibold tracking-[0.32em] text-[#0F52BA] uppercase">
              Personal Invitation
            </p>
            <h2
              id="greeting-heading"
              data-testid="guest-display-name"
              className="font-display silver-foil-dark-text mt-4 text-4xl font-semibold tracking-wide sm:text-5xl"
            >
              {guest.display_name}
            </h2>

            <SilverDivider className="mx-auto my-6 max-w-xs" />

            <p className="font-display mx-auto max-w-xl text-xl italic leading-relaxed text-[#002366] sm:text-2xl">
              &ldquo;{texts.exclusive}&rdquo;
            </p>
            <p className="mx-auto mt-5 max-w-lg text-sm leading-7 text-[#07162F]/80 sm:text-base">
              {texts.message}
            </p>
          </section>

          {/* ================= EVENT INFORMATION (4 SECTIONS) ================= */}
          <section
            aria-labelledby="details-heading"
            className="bg-[#F7F9FC] px-6 py-12 sm:px-12 sm:py-16"
          >
            <div className="text-center">
              <p className="text-[11px] font-semibold tracking-[0.3em] text-[#0F52BA] uppercase">
                Celebration Details
              </p>
              <h2
                id="details-heading"
                className="font-display mt-2 text-3xl font-medium text-[#002366] sm:text-4xl"
              >
                An Afternoon to Remember
              </h2>
            </div>

            <div className="mt-9 grid gap-4 sm:grid-cols-2">
              {/* Date */}
              <div className="rounded-2xl border border-[#C0C0C0]/50 bg-white p-6 text-center shadow-sm">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#002366]/8 text-[#002366]">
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
              <div className="rounded-2xl border border-[#C0C0C0]/50 bg-white p-6 text-center shadow-sm">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#002366]/8 text-[#002366]">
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
              <div className="rounded-2xl border border-[#C0C0C0]/50 bg-white p-6 text-center shadow-sm">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#002366]/8 text-[#002366]">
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
              <div className="rounded-2xl border border-[#C0C0C0]/50 bg-white p-6 text-center shadow-sm">
                <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#002366]/8 text-[#002366]">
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
            <div className="mx-auto max-w-xl rounded-2xl border border-[#C0C0C0]/65 bg-gradient-to-b from-white via-[#F9FBFE] to-[#E7EBF2]/55 p-8 shadow-inner sm:p-10">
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
              {/* Subtle colour palette swatches */}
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
            className="bg-[#F7F9FC] px-6 py-12 sm:px-12 sm:py-16"
          >
            <div className="text-center">
              <p className="text-[11px] font-semibold tracking-[0.3em] text-[#0F52BA] uppercase">
                Counting Down
              </p>
              <h2
                id="countdown-heading"
                className="font-display mt-2 text-3xl font-medium text-[#002366] sm:text-4xl"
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
            <div className="mt-10 rounded-2xl border border-[#C0C0C0]/55 bg-gradient-to-r from-[#07162F] via-[#002366] to-[#0F52BA] p-7 text-center text-white shadow-lg sm:p-9">
              <p className="text-[10px] font-medium tracking-[0.3em] text-[#E7EBF2]/75 uppercase">
                Gift Inspiration
              </p>
              <h3 className="font-display mt-2 text-2xl font-light tracking-wide sm:text-3xl">
                Curated Birthday Wishlist
              </h3>
              <p className="mx-auto mt-2 max-w-md text-xs leading-relaxed text-[#E7EBF2]/80 sm:text-sm">
                Your presence is the greatest gift. If you would also like a little inspiration, explore the curated wishlist.
              </p>
              <Link
                to={`/invite/${encodeURIComponent(token)}/wishlist`}
                data-testid="wishlist-link"
                className="mt-5 inline-flex min-h-[48px] items-center justify-center gap-2 rounded-full border border-[#E7EBF2]/70 bg-white px-7 py-2.5 text-xs font-semibold tracking-[0.2em] text-[#002366] uppercase shadow transition hover:bg-[#E7EBF2]"
              >
                <Gift className="h-4 w-4" aria-hidden="true" />
                <span>My Wishlist</span>
              </Link>
            </div>
          </div>

          {/* ================= FOOTER ================= */}
          <footer className="relative overflow-hidden bg-[#07162F] px-6 pb-10 pt-14 text-center text-[#E7EBF2]/80">
            <AgateBackdrop variant="corner-bottom" className="absolute inset-x-0 bottom-0 h-32 w-full opacity-55" />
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

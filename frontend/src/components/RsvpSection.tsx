import React, { useState } from "react";
import { Check, CheckCircle2, Loader2, UserCheck, UserMinus, Users, XCircle } from "lucide-react";
import { ApiError, publicApi } from "../services/api";
import type { PublicGuest } from "../types/api";

interface RsvpSectionProps {
  token: string;
  guest: PublicGuest;
  rsvpOpen: boolean;
  deadlineIso: string | null;
  question: string;
  yesMessage: string;
  noMessage: string;
  plusOneQuestion: string;
  onUpdated: (guest: PublicGuest) => void;
}

function makeRequestId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `req-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export const RsvpSection: React.FC<RsvpSectionProps> = ({
  token,
  guest,
  rsvpOpen,
  deadlineIso,
  question,
  yesMessage,
  noMessage,
  plusOneQuestion,
  onUpdated,
}) => {
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [confirmation, setConfirmation] = useState<string | null>(null);
  const [plusOneName, setPlusOneName] = useState(guest.plus_one_name || "");

  const submit = async (payload: { response?: "yes" | "no"; plus_one?: "yes" | "no"; plus_one_name?: string }) => {
    if (submitting || !rsvpOpen) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await publicApi.submitRsvp(token, {
        ...payload,
        request_id: makeRequestId(),
      });
      if (res.saved) {
        onUpdated(res.guest);
        setPlusOneName(res.guest.plus_one_name || "");
        setConfirmation(res.message);
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("We could not save your response right now. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const formattedDeadline = deadlineIso
    ? new Intl.DateTimeFormat("en-GB", {
        day: "numeric",
        month: "long",
        year: "numeric",
      }).format(new Date(deadlineIso))
    : null;

  const isConfirmed = guest.rsvp_status === "Confirmed";
  const isDeclined = guest.rsvp_status === "Declined";

  return (
    <section
      id="rsvp"
      aria-labelledby="rsvp-heading"
      className="rounded-2xl border border-[#C0C0C0]/60 bg-white px-6 py-9 shadow-[0_24px_60px_-28px_rgba(7,22,47,0.18)] sm:px-10 sm:py-12"
    >
      <div className="text-center">
        <p className="text-[11px] font-semibold tracking-[0.3em] text-[#0F52BA] uppercase">
          R.S.V.P.
        </p>
        <h2
          id="rsvp-heading"
          className="font-display mt-3 text-3xl font-medium text-[#002366] sm:text-4xl"
        >
          {question}
        </h2>
        {formattedDeadline && (
          <p className="mt-2 text-xs tracking-wide text-[#07162F]/60">
            {rsvpOpen
              ? `Kindly respond before ${formattedDeadline}. You may update your answer at any time before then.`
              : `Responses closed on ${formattedDeadline}.`}
          </p>
        )}
      </div>

      {/* Primary RSVP buttons */}
      <div className="mt-8 grid gap-3.5 sm:grid-cols-2">
        <button
          type="button"
          disabled={submitting || !rsvpOpen}
          onClick={() => submit({ response: "yes" })}
          data-testid="rsvp-yes-btn"
          className={`group flex min-h-[56px] items-center justify-center gap-2.5 rounded-xl border px-5 py-3.5 text-sm font-semibold tracking-wide transition focus-visible:ring-2 focus-visible:ring-[#0F52BA] disabled:cursor-not-allowed disabled:opacity-55 ${
            isConfirmed
              ? "border-[#002366] bg-[#002366] text-white shadow-lg shadow-[#002366]/25"
              : "border-[#002366]/25 bg-[#F7F9FC] text-[#002366] hover:border-[#002366] hover:bg-[#002366] hover:text-white"
          }`}
        >
          {submitting ? (
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
          ) : (
            <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
          )}
          <span>YES — I will attend.</span>
        </button>

        <button
          type="button"
          disabled={submitting || !rsvpOpen}
          onClick={() => submit({ response: "no" })}
          data-testid="rsvp-no-btn"
          className={`group flex min-h-[56px] items-center justify-center gap-2.5 rounded-xl border px-5 py-3.5 text-sm font-semibold tracking-wide transition focus-visible:ring-2 focus-visible:ring-[#0F52BA] disabled:cursor-not-allowed disabled:opacity-55 ${
            isDeclined
              ? "border-[#07162F] bg-[#07162F] text-white shadow-lg shadow-[#07162F]/20"
              : "border-[#C0C0C0] bg-white text-[#07162F]/80 hover:border-[#07162F] hover:bg-[#E7EBF2]/60"
          }`}
        >
          {submitting ? (
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
          ) : (
            <XCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
          )}
          <span>NO — Unfortunately, I cannot attend.</span>
        </button>
      </div>

      {/* Confirmation message (shown only when saved in workbook) */}
      {(confirmation || isConfirmed || isDeclined) && (
        <div
          role="status"
          aria-live="polite"
          data-testid="rsvp-confirmation"
          className={`mt-6 rounded-xl border px-5 py-4 text-center text-sm leading-relaxed ${
            isConfirmed
              ? "border-[#0F52BA]/25 bg-[#E7EBF2]/65 text-[#002366]"
              : "border-[#C0C0C0]/70 bg-[#F7F9FC] text-[#07162F]/80"
          }`}
        >
          <p className="font-medium">
            {confirmation || (isConfirmed ? yesMessage : noMessage)}
          </p>
        </div>
      )}

      {/* Conditional Plus-One section */}
      {guest.plus_one_allowed && isConfirmed && (
        <div
          data-testid="plus-one-section"
          className="mt-7 rounded-xl border border-[#C0C0C0]/60 bg-gradient-to-b from-[#F7F9FC] to-white p-6"
        >
          <div className="flex items-start gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#002366]/10 text-[#002366]">
              <Users className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <p className="text-xs font-semibold tracking-[0.22em] text-[#0F52BA] uppercase">
                Additional Guest (+1)
              </p>
              <p className="font-display mt-1 text-xl font-medium text-[#002366]">
                {plusOneQuestion}
              </p>
            </div>
          </div>

          <div className="mt-4">
            <label
              htmlFor="plus-one-name"
              className="block text-xs font-medium text-[#07162F]/70"
            >
              Optional: your guest&rsquo;s name
            </label>
            <input
              id="plus-one-name"
              type="text"
              maxLength={80}
              disabled={submitting || !rsvpOpen}
              value={plusOneName}
              onChange={(e) => setPlusOneName(e.target.value)}
              placeholder="e.g. Jordan Smith"
              className="mt-1.5 w-full rounded-lg border border-[#C0C0C0]/80 bg-white px-3.5 py-2.5 text-sm text-[#07162F] placeholder:text-[#07162F]/35 focus:border-[#0F52BA] focus:outline-none"
            />
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <button
              type="button"
              disabled={submitting || !rsvpOpen}
              onClick={() => submit({ plus_one: "yes", plus_one_name: plusOneName })}
              data-testid="plus-one-yes-btn"
              className={`flex min-h-[48px] items-center justify-center gap-2 rounded-lg border px-4 py-2.5 text-xs font-semibold tracking-wide transition ${
                guest.plus_one_status === "Confirmed"
                  ? "border-[#0F52BA] bg-[#0F52BA] text-white shadow"
                  : "border-[#002366]/25 bg-white text-[#002366] hover:border-[#0F52BA] hover:bg-[#0F52BA]/5"
              }`}
            >
              <UserCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>YES, I will bring a guest.</span>
            </button>

            <button
              type="button"
              disabled={submitting || !rsvpOpen}
              onClick={() => submit({ plus_one: "no" })}
              data-testid="plus-one-no-btn"
              className={`flex min-h-[48px] items-center justify-center gap-2 rounded-lg border px-4 py-2.5 text-xs font-semibold tracking-wide transition ${
                guest.plus_one_status === "Declined"
                  ? "border-[#07162F] bg-[#07162F] text-white shadow"
                  : "border-[#C0C0C0] bg-white text-[#07162F]/75 hover:border-[#07162F]"
              }`}
            >
              <UserMinus className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>NO, I will attend alone.</span>
            </button>
          </div>

          {guest.plus_one_status === "Confirmed" && (
            <p className="mt-3 flex items-center gap-1.5 text-xs font-medium text-[#0F52BA]">
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
              Plus-one confirmed{guest.plus_one_name ? ` (${guest.plus_one_name})` : ""} — 2 seats reserved.
            </p>
          )}
          {guest.plus_one_status === "Declined" && (
            <p className="mt-3 flex items-center gap-1.5 text-xs font-medium text-[#07162F]/70">
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
              Noted — 1 seat reserved for you.
            </p>
          )}
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-center text-xs font-medium text-red-700"
        >
          {error}
        </div>
      )}
    </section>
  );
};

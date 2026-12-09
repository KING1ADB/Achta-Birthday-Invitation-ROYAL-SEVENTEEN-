import React, { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router";
import { ArrowLeft, ExternalLink, Gift, Lock, Sparkles } from "lucide-react";
import { SilverDivider } from "../components/SilverDivider";
import agateHero from "../assets/luxury/agate-hero.webp";
import { ApiError, publicApi } from "../services/api";
import type { PublicWishlistResponse } from "../types/api";

export const WishlistPage: React.FC = () => {
  const { token = "" } = useParams();
  const [data, setData] = useState<PublicWishlistResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [category, setCategory] = useState<string>("All");

  useEffect(() => {
    let active = true;
    publicApi
      .getWishlist(token)
      .then((res) => {
        if (!active) return;
        setData(res);
        document.title = `${res.celebrant_name}'s Wishlist — Royal Seventeen`;
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof ApiError ? err.message : "Unable to load the wishlist right now.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const categories = useMemo(() => {
    if (!data) return ["All"];
    const unique = Array.from(new Set(data.items.map((i) => i.category)));
    return ["All", ...unique];
  }, [data]);

  const filtered = useMemo(() => {
    if (!data) return [];
    if (category === "All") return data.items;
    return data.items.filter((i) => i.category === category);
  }, [data, category]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#07162F] text-white">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-white/20 border-t-white" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#07162F] px-5 text-white">
        <div className="max-w-md rounded-2xl border border-[#C0C0C0]/40 bg-[#07162F]/90 p-8 text-center">
          <Lock className="mx-auto h-7 w-7 text-[#E7EBF2]" aria-hidden="true" />
          <h1 className="font-display mt-3 text-3xl">Wishlist Unavailable</h1>
          <p className="mt-3 text-sm text-[#E7EBF2]/80">{error}</p>
        </div>
      </main>
    );
  }

  return (
    <div className="min-h-screen bg-[#E7EBF2] pb-16">
      {/* Header */}
      <header className="relative overflow-hidden bg-[#07162F] px-5 pb-14 pt-8 text-white">
        <img
          src={agateHero}
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 h-full w-full object-cover object-left"
        />
        <div className="pointer-events-none absolute inset-0 bg-[#07162F]/50" />
        <div className="relative z-10 mx-auto max-w-5xl">
          <Link
            to={`/invite/${encodeURIComponent(token)}`}
            data-testid="back-to-invitation"
            className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/10 px-4 py-2 text-xs font-medium tracking-[0.18em] text-white uppercase backdrop-blur-sm transition hover:bg-white/20"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Back to Invitation</span>
          </Link>

          <div className="mt-8 text-center">
            <p className="text-[11px] font-medium tracking-[0.32em] text-[#E7EBF2]/80 uppercase">
              Royal Seventeen &bull; {data.guest.display_name}
            </p>
            <h1 className="font-display mt-2 text-4xl font-light tracking-wide sm:text-5xl">
              {data.celebrant_name}&rsquo;s Wishlist
            </h1>
            <SilverDivider dark className="mx-auto my-5 max-w-xs" />
            <p className="mx-auto max-w-lg text-sm leading-relaxed text-[#E7EBF2]/80">
              Your presence is what matters most. Here are a few thoughtful gift ideas curated by category.
            </p>
          </div>
        </div>
      </header>

      <main className="mx-auto -mt-6 max-w-5xl px-4 sm:px-6">
        {/* Category pills */}
        {categories.length > 1 && (
          <div className="relative z-10 mb-8 flex flex-wrap items-center justify-center gap-2 rounded-2xl border border-[#C0C0C0]/60 bg-white p-3 shadow-md">
            {categories.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCategory(cat)}
                className={`rounded-full px-4 py-1.5 text-xs font-semibold tracking-wider uppercase transition ${
                  category === cat
                    ? "bg-[#002366] text-white shadow"
                    : "bg-[#F7F9FC] text-[#002366] hover:bg-[#E7EBF2]"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        )}

        {filtered.length === 0 ? (
          <div className="rounded-2xl border border-[#C0C0C0]/60 bg-white p-12 text-center shadow-sm">
            <Gift className="mx-auto h-8 w-8 text-[#002366]/45" aria-hidden="true" />
            <p className="font-display mt-3 text-2xl text-[#002366]">
              No wishlist items published yet
            </p>
            <p className="mt-2 text-sm text-[#07162F]/65">
              Check back soon for gift inspiration.
            </p>
          </div>
        ) : (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {filtered.map((item) => (
              <article
                key={item.id}
                data-testid="wishlist-card"
                className="flex flex-col overflow-hidden rounded-2xl border border-[#C0C0C0]/60 bg-white shadow-sm transition hover:-translate-y-0.5 hover:shadow-lg"
              >
                <div className="relative aspect-[4/3] bg-gradient-to-br from-[#07162F] via-[#002366] to-[#0F52BA]">
                  {item.image_url ? (
                    <img
                      src={item.image_url}
                      alt={item.name}
                      loading="lazy"
                      className="h-full w-full object-cover"
                    />
                  ) : (
                    <div className="flex h-full w-full flex-col items-center justify-center text-[#E7EBF2]/75">
                      <Sparkles className="h-8 w-8" aria-hidden="true" />
                      <span className="mt-2 text-[10px] tracking-[0.26em] uppercase">
                        {item.category}
                      </span>
                    </div>
                  )}
                  <span className="absolute left-3 top-3 rounded-full bg-[#07162F]/80 px-3 py-1 text-[10px] font-semibold tracking-wider text-white uppercase backdrop-blur-sm">
                    {item.category}
                  </span>
                  {item.priority === "High" && (
                    <span className="absolute right-3 top-3 rounded-full bg-white/90 px-2.5 py-1 text-[10px] font-semibold tracking-wider text-[#002366] uppercase">
                      Favourite
                    </span>
                  )}
                </div>

                <div className="flex flex-1 flex-col p-5">
                  <h2 className="font-display text-2xl font-semibold text-[#002366]">
                    {item.name}
                  </h2>
                  {item.description && (
                    <p className="mt-2 flex-1 text-xs leading-relaxed text-[#07162F]/75">
                      {item.description}
                    </p>
                  )}

                  <div className="mt-4 flex items-center justify-between border-t border-[#E7EBF2] pt-3.5">
                    <div>
                      {item.estimated_price !== null ? (
                        <span className="text-sm font-semibold text-[#002366]">
                          {new Intl.NumberFormat("en-US").format(item.estimated_price)} {item.currency}
                        </span>
                      ) : (
                        <span className="text-xs text-[#07162F]/50">{item.availability}</span>
                      )}
                    </div>

                    {item.purchase_url && (
                      <a
                        href={item.purchase_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 rounded-full bg-[#002366] px-3.5 py-1.5 text-[11px] font-semibold tracking-wider text-white uppercase transition hover:bg-[#0F52BA]"
                      >
                        <span>View</span>
                        <ExternalLink className="h-3 w-3" aria-hidden="true" />
                      </a>
                    )}
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </main>
    </div>
  );
};

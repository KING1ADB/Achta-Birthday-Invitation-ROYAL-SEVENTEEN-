import React from "react";

export const SilverDivider: React.FC<{ dark?: boolean; className?: string }> = ({
  dark = false,
  className = "",
}) => (
  <div aria-hidden="true" className={`flex items-center justify-center gap-3 ${className}`}>
    <span className={`h-px flex-1 max-w-28 ${dark ? "silver-hairline" : "silver-hairline-dark"}`} />
    <span
      className={`h-2 w-2 rotate-45 border ${
        dark ? "border-[#E7EBF2]/80 bg-[#C0C0C0]/40" : "border-[#002366]/35 bg-[#C0C0C0]/60"
      }`}
    />
    <span className={`h-px flex-1 max-w-28 ${dark ? "silver-hairline" : "silver-hairline-dark"}`} />
  </div>
);

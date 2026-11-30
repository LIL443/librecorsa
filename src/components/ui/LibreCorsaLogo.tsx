import type { FC } from "react";
import type { LogoTone } from "./logo/geometry";
export type { LogoTone };

export interface LibreCorsaMarkProps {
  className?: string;
  title?: string;
  tone?: LogoTone;
  detail?: "auto" | "full" | "small";
}

export interface LibreCorsaLogoProps {
  variant?: "full" | "compact" | "mark";
  size?: "sm" | "md" | "lg";
  className?: string;
  subtitle?: string;
  tone?: LogoTone;
}

export const LibreCorsaMark: FC<LibreCorsaMarkProps> = ({ className = "h-10 w-10", title = "LIL443 Racing" }) => (
  <svg viewBox="0 0 64 64" className={className} aria-label={title || undefined} role={title ? "img" : undefined} aria-hidden={title ? undefined : true}>
    <rect width="64" height="64" rx="12" fill="#fd784d" />
    <path d="M14 18h9v23h14v7H14zM32 16h7v18h-7zM43 16h7v18h-7z" fill="#18202b" />
  </svg>
);

export const LibreCorsaLogo: FC<LibreCorsaLogoProps> = ({ variant = "full", size = "md", className = "", subtitle }) => {
  if (variant === "mark") return <LibreCorsaMark className={className || "h-10 w-10"} />;
  const textSize = { sm: "text-lg", md: "text-2xl", lg: "text-4xl" }[size];
  return (
    <span dir="ltr" translate="no" data-toast-avoid="" className={`inline-flex items-center gap-3 ${className}`}>
      <LibreCorsaMark title="" className="h-9 w-9 shrink-0" />
      <span className="flex flex-col">
        <strong className={`lc-disp whitespace-nowrap ${textSize}`}>LIL443 Racing</strong>
        {variant === "full" && subtitle && <small>{subtitle}</small>}
      </span>
    </span>
  );
};

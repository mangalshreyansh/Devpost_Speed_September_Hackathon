import Link from "next/link";

type MarkProps = {
  className?: string;
  inverted?: boolean;
};

export function DarpanMark({ className = "h-11 w-11", inverted = false }: MarkProps) {
  const ink = inverted ? "#ffffff" : "#102c4f";

  return (
    <svg
      viewBox="0 0 48 48"
      className={className}
      role="img"
      aria-label="DARPAN mirror mark"
    >
      <rect width="48" height="48" rx="14" fill={inverted ? "#17365d" : "#fff"} />
      <path
        d="M11 13.5h7.4c7.1 0 12.1 4.1 12.1 10.5s-5 10.5-12.1 10.5H11v-21Z"
        fill="none"
        stroke={ink}
        strokeWidth="3"
        strokeLinejoin="round"
      />
      <path
        d="M37 13.5h-5.2M37 34.5h-5.2M37 13.5v21"
        fill="none"
        stroke={ink}
        strokeWidth="3"
        strokeLinecap="round"
      />
      <path d="M23.5 10v28" stroke="#ec476f" strokeWidth="1.5" strokeDasharray="2.5 3" />
      <circle cx="23.5" cy="24" r="3.25" fill="#ec476f" />
    </svg>
  );
}

export function Brand({ href = "/", compact = false }: { href?: string; compact?: boolean }) {
  return (
    <Link href={href} className="group inline-flex items-center gap-3" aria-label="DARPAN home">
      <DarpanMark className={compact ? "h-9 w-9" : "h-11 w-11"} />
      <span className="leading-none">
        <span className="block font-display text-[0.86rem] font-bold tracking-[0.18em] text-navy">
          DARPAN
        </span>
        {!compact && (
          <span className="mt-1 block font-display text-[0.61rem] uppercase tracking-[0.15em] text-muted">
            दर्पण · mirror
          </span>
        )}
      </span>
    </Link>
  );
}

export function ArrowIcon({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className} aria-hidden>
      <path d="M4 10h11M11 6l4 4-4 4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function SparkIcon({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className} aria-hidden>
      <path d="M12 2.8c.8 5.4 3.8 8.4 9.2 9.2-5.4.8-8.4 3.8-9.2 9.2-.8-5.4-3.8-8.4-9.2-9.2 5.4-.8 8.4-3.8 9.2-9.2Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
    </svg>
  );
}


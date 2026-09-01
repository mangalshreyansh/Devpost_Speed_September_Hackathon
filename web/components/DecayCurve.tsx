"use client";

/*
  One bug's belief over time, drawn as a line.

  The y axis is P(you still run this faulty procedure), so down is good and the
  shape carries the whole story: a flat high line is a bug nobody has touched,
  a cliff is a repair session, a slow slope is transfer problems confirming it.

  Inline SVG rather than a charting library. There are at most a dozen points
  and one series, so a library would be more code than the drawing, and this
  way the line inherits the theme tokens instead of fighting them.
*/

type Props = {
  curve: number[];
  repaired: boolean;
  width?: number;
  height?: number;
};

export function DecayCurve({
  curve,
  repaired,
  width = 168,
  height = 40,
}: Props) {
  if (curve.length < 2) {
    return (
      <svg width={width} height={height} aria-hidden className="shrink-0">
        <line
          x1={2}
          y1={height / 2}
          x2={width - 2}
          y2={height / 2}
          stroke="var(--rule-2)"
          strokeWidth={1}
          strokeDasharray="3 3"
        />
      </svg>
    );
  }

  const pad = 3;
  const w = width - pad * 2;
  const h = height - pad * 2;
  const stroke = repaired ? "var(--correct)" : "var(--accent)";

  const points = curve.map((p, i) => {
    const x = pad + (i / (curve.length - 1)) * w;
    const y = pad + (1 - Math.max(0, Math.min(1, p))) * h;
    return [x, y] as const;
  });

  const line = points.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`).join(" ");
  const area = `${line} L${points[points.length - 1][0].toFixed(1)} ${height - pad} L${points[0][0].toFixed(1)} ${height - pad} Z`;
  const [lastX, lastY] = points[points.length - 1];
  const gradientId = `g-${repaired ? "ok" : "live"}`;

  return (
    <svg
      width={width}
      height={height}
      className="shrink-0"
      role="img"
      aria-label={`Confidence you still hold this went from ${Math.round(curve[0] * 100)}% to ${Math.round(curve[curve.length - 1] * 100)}%`}
    >
      <defs>
        <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={stroke} stopOpacity="0.22" />
          <stop offset="100%" stopColor={stroke} stopOpacity="0" />
        </linearGradient>
      </defs>

      {/* The repaired threshold, so a line dropping under it reads as crossing
          a line rather than just going down. */}
      <line
        x1={pad}
        y1={pad + 0.8 * h}
        x2={width - pad}
        y2={pad + 0.8 * h}
        stroke="var(--rule)"
        strokeWidth={1}
        strokeDasharray="2 3"
      />

      <path d={area} fill={`url(#${gradientId})`} />
      <path
        d={line}
        fill="none"
        stroke={stroke}
        strokeWidth={1.75}
        strokeLinejoin="round"
        strokeLinecap="round"
      />
      <circle cx={lastX} cy={lastY} r={3} fill={stroke} />
    </svg>
  );
}

type Props = { className?: string; label?: string };

/** Original WorkMesh mascot, drawn as a simple decorative SVG. */
export function Meshling({ className, label }: Props) {
  return (
    <svg className={className} viewBox="0 0 160 170" role={label ? "img" : undefined} aria-label={label} aria-hidden={label ? undefined : true} focusable="false">
      <defs>
        <linearGradient id="meshlingBody" x1="20" x2="140" y1="10" y2="160" gradientUnits="userSpaceOnUse"><stop stopColor="#A697FF"/><stop offset=".55" stopColor="#725DE0"/><stop offset="1" stopColor="#4D3AB4"/></linearGradient>
        <linearGradient id="meshlingGlass" x1="42" x2="113" y1="53" y2="116" gradientUnits="userSpaceOnUse"><stop stopColor="#fff" stopOpacity=".96"/><stop offset="1" stopColor="#E9F4FF" stopOpacity=".9"/></linearGradient>
      </defs>
      <path d="M80 16v15" stroke="#6250C7" strokeWidth="7" strokeLinecap="round"/><circle cx="80" cy="11" r="8" fill="#A8F0DF"/>
      <path d="M46 34c0-9 7-16 16-16h36c9 0 16 7 16 16v8h7c10 0 18 8 18 18v61c0 20-16 36-36 36H57c-20 0-36-16-36-36V60c0-10 8-18 18-18h7z" fill="url(#meshlingBody)" stroke="#fff" strokeOpacity=".7" strokeWidth="4"/>
      <path d="M50 59c0-8 6-14 14-14h32c8 0 14 6 14 14v35c0 8-6 14-14 14H64c-8 0-14-6-14-14z" fill="url(#meshlingGlass)"/>
      <ellipse cx="68" cy="77" rx="5" ry="7" fill="#352A72"/><ellipse cx="92" cy="77" rx="5" ry="7" fill="#352A72"/>
      <path d="M70 90c5 7 15 7 20 0" fill="none" stroke="#715ACB" strokeWidth="3.5" strokeLinecap="round"/>
      <path d="M34 127c7 8 16 11 27 11m65-11c-7 8-16 11-27 11" fill="none" stroke="#BEB2FF" strokeWidth="5" strokeLinecap="round"/>
      <circle cx="43" cy="86" r="5" fill="#FFC8B7" opacity=".85"/><circle cx="117" cy="86" r="5" fill="#FFC8B7" opacity=".85"/>
    </svg>
  );
}

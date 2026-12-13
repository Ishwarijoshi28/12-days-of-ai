import { useId } from 'react';

interface DayPatternProps {
  dayId: number;
  className?: string;
}

/**
 * 12 bespoke geometric & seasonal SVG patterns inspired by the project's
 * visual reference board, harmonized with the heritage-editorial palette.
 */
export function DayPattern({ dayId, className = '' }: DayPatternProps) {
  const uid = useId().replace(/:/g, '');
  const pid = `tdai-pat-${dayId}-${uid}`;

  const renderPatternDef = () => {
    switch (dayId) {
      // 1: Olive sage vertical stripes + crimson 8-point starbursts
      case 1:
        return (
          <pattern id={pid} width="64" height="64" patternUnits="userSpaceOnUse">
            <rect width="64" height="64" fill="#A5AB89" />
            <line x1="10" y1="0" x2="10" y2="64" stroke="#9B0B1E" strokeWidth="2.2" />
            <line x1="15" y1="0" x2="15" y2="64" stroke="#9B0B1E" strokeWidth="1.2" />
            <line x1="49" y1="0" x2="49" y2="64" stroke="#9B0B1E" strokeWidth="1.2" />
            <line x1="54" y1="0" x2="54" y2="64" stroke="#9B0B1E" strokeWidth="2.2" />
            <path
              d="M32 10 L34.8 22.2 L44 16 L37.8 25.2 L50 28 L37.8 30.8 L44 40 L34.8 33.8 L32 46 L29.2 33.8 L20 40 L26.2 30.8 L14 28 L26.2 25.2 L20 16 L29.2 22.2 Z"
              fill="#9B0B1E"
            />
            <circle cx="32" cy="56" r="2.2" fill="#9B0B1E" />
          </pattern>
        );

      // 2: Deep oxblood & dusty rose harlequin diamonds
      case 2:
        return (
          <pattern id={pid} width="40" height="56" patternUnits="userSpaceOnUse">
            <rect width="40" height="56" fill="#4A0E0F" />
            <polygon points="20,2 38,28 20,54 2,28" fill="#D98FA0" />
            <polygon points="0,0 18,0 0,26" fill="#D98FA0" opacity="0.9" />
            <polygon points="40,0 22,0 40,26" fill="#D98FA0" opacity="0.9" />
            <polygon points="0,56 18,56 0,30" fill="#D98FA0" opacity="0.9" />
            <polygon points="40,56 22,56 40,30" fill="#D98FA0" opacity="0.9" />
          </pattern>
        );

      // 3: Diagonal cream, dusty rose & olive candy stripes
      case 3:
        return (
          <pattern
            id={pid}
            width="36"
            height="36"
            patternUnits="userSpaceOnUse"
            patternTransform="rotate(42)"
          >
            <rect width="36" height="36" fill="#E8DDD3" />
            <rect x="0" y="0" width="10" height="36" fill="#D98FA0" />
            <rect x="13" y="0" width="4" height="36" fill="#616841" />
            <rect x="21" y="0" width="8" height="36" fill="#D98FA0" />
            <rect x="32" y="0" width="2.5" height="36" fill="#474931" />
          </pattern>
        );

      // 4: Geometric diamond-in-square tiles (oxblood / crimson / rose)
      case 4:
        return (
          <pattern id={pid} width="48" height="48" patternUnits="userSpaceOnUse">
            <rect width="48" height="48" fill="#4A0E0F" />
            <rect x="24" y="0" width="24" height="24" fill="#9E2A2B" />
            <rect x="0" y="24" width="24" height="24" fill="#9E2A2B" />
            <polygon points="12,3 21,12 12,21 3,12" fill="#D98FA0" />
            <polygon points="36,27 45,36 36,45 27,36" fill="#D98FA0" />
            <polygon points="12,8 16,12 12,16 8,12" fill="#B9011F" />
            <polygon points="36,32 40,36 36,40 32,36" fill="#B9011F" />
          </pattern>
        );

      // 5: Warm parchment with winter-sky 8-point starbursts & dots
      case 5:
        return (
          <pattern id={pid} width="56" height="56" patternUnits="userSpaceOnUse">
            <rect width="56" height="56" fill="#EFE7DC" />
            <g stroke="#7CBAD2" strokeWidth="2.2" strokeLinecap="round">
              <line x1="16" y1="6" x2="16" y2="26" />
              <line x1="6" y1="16" x2="26" y2="16" />
              <line x1="9" y1="9" x2="23" y2="23" />
              <line x1="23" y1="9" x2="9" y2="23" />
              <line x1="42" y1="32" x2="42" y2="52" />
              <line x1="32" y1="42" x2="52" y2="42" />
              <line x1="35" y1="35" x2="49" y2="49" />
              <line x1="49" y1="35" x2="35" y2="49" />
            </g>
            <circle cx="42" cy="14" r="2.2" fill="#7CBAD2" />
            <circle cx="16" cy="44" r="2.2" fill="#7CBAD2" />
          </pattern>
        );

      // 6: Deep oxblood with dusty rose organic polka dots
      case 6:
        return (
          <pattern id={pid} width="56" height="56" patternUnits="userSpaceOnUse">
            <rect width="56" height="56" fill="#4A0E0F" />
            <circle cx="14" cy="14" r="6.5" fill="#D98FA0" />
            <circle cx="44" cy="24" r="7" fill="#D98FA0" />
            <circle cx="24" cy="44" r="6.2" fill="#D98FA0" />
            <circle cx="52" cy="50" r="4.5" fill="#D98FA0" />
          </pattern>
        );

      // 7: Winter-blue grid with crisp cream snowflakes
      case 7:
        return (
          <pattern id={pid} width="48" height="48" patternUnits="userSpaceOnUse">
            <rect width="48" height="48" fill="#89C2D9" />
            <path d="M 48 0 L 0 0 0 48" fill="none" stroke="#F4ECE6" strokeWidth="2.5" />
            <g stroke="#F4ECE6" strokeWidth="1.6" strokeLinecap="round">
              <line x1="24" y1="13" x2="24" y2="35" />
              <line x1="13" y1="24" x2="35" y2="24" />
              <line x1="16" y1="16" x2="32" y2="32" />
              <line x1="32" y1="16" x2="16" y2="32" />
            </g>
            <circle cx="24" cy="24" r="2.5" fill="#89C2D9" stroke="#F4ECE6" strokeWidth="1.2" />
          </pattern>
        );

      // 8: Dusty rose with olive starbursts on dotted vertical lines
      case 8:
        return (
          <pattern id={pid} width="52" height="52" patternUnits="userSpaceOnUse">
            <rect width="52" height="52" fill="#DC8EA0" />
            <line
              x1="14"
              y1="0"
              x2="14"
              y2="52"
              stroke="#616841"
              strokeWidth="1.8"
              strokeDasharray="2 4"
            />
            <line
              x1="40"
              y1="0"
              x2="40"
              y2="52"
              stroke="#616841"
              strokeWidth="1.8"
              strokeDasharray="2 4"
            />
            <path
              d="M14 6 L16.2 14 L23 11 L18 16.5 L24 19 L17 20.5 L19 27 L14 21.5 L9 27 L11 20.5 L4 19 L10 16.5 L5 11 L11.8 14 Z"
              fill="#616841"
            />
            <path
              d="M40 28 L42.2 36 L49 33 L44 38.5 L50 41 L43 42.5 L45 49 L40 43.5 L35 49 L37 42.5 L30 41 L36 38.5 L31 33 L37.8 36 Z"
              fill="#616841"
            />
          </pattern>
        );

      // 9: Crimson & oxblood checkered diamond lattice
      case 9:
        return (
          <pattern id={pid} width="40" height="40" patternUnits="userSpaceOnUse">
            <rect width="40" height="40" fill="#A62629" />
            <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#4A0E0F" strokeWidth="2.2" />
            <polygon points="20,4 36,20 20,36 4,20" fill="#D98FA0" />
            <polygon points="0,0 10,0 0,10" fill="#B9011F" />
          </pattern>
        );

      // 10: Warm parchment confetti dots & winter-blue starbursts
      case 10:
        return (
          <pattern id={pid} width="60" height="60" patternUnits="userSpaceOnUse">
            <rect width="60" height="60" fill="#EFE7DC" />
            <circle cx="12" cy="12" r="4.5" fill="#B9011F" />
            <circle cx="46" cy="14" r="4.5" fill="#616841" />
            <circle cx="14" cy="46" r="4.5" fill="#4A0E0F" />
            <circle cx="48" cy="48" r="4.5" fill="#D98FA0" />
            <circle cx="30" cy="10" r="3.2" fill="#D98FA0" />
            <circle cx="10" cy="30" r="3.2" fill="#616841" />
            <g stroke="#7CBAD2" strokeWidth="1.8" strokeLinecap="round">
              <line x1="30" y1="22" x2="30" y2="38" />
              <line x1="22" y1="30" x2="38" y2="30" />
              <line x1="24" y1="24" x2="36" y2="36" />
              <line x1="36" y1="24" x2="24" y2="36" />
            </g>
          </pattern>
        );

      // 11: Olive sage botanical leaf garlands with vertical stripes
      case 11:
        return (
          <pattern id={pid} width="48" height="48" patternUnits="userSpaceOnUse">
            <rect width="48" height="48" fill="#A5AB89" />
            <line x1="6" y1="0" x2="6" y2="48" stroke="#616841" strokeWidth="1.6" />
            <line x1="42" y1="0" x2="42" y2="48" stroke="#616841" strokeWidth="1.6" />
            <line x1="24" y1="0" x2="24" y2="48" stroke="#616841" strokeWidth="2" />
            <ellipse cx="18" cy="12" rx="5.5" ry="2.8" transform="rotate(-32 18 12)" fill="#616841" />
            <ellipse cx="30" cy="18" rx="5.5" ry="2.8" transform="rotate(32 30 18)" fill="#616841" />
            <ellipse cx="18" cy="30" rx="5.5" ry="2.8" transform="rotate(-32 18 30)" fill="#616841" />
            <ellipse cx="30" cy="36" rx="5.5" ry="2.8" transform="rotate(32 30 36)" fill="#616841" />
          </pattern>
        );

      // 12: Winter-blue windowpane plaid with deep pine double lines
      default:
        return (
          <pattern id={pid} width="52" height="52" patternUnits="userSpaceOnUse">
            <rect width="52" height="52" fill="#89C2D9" />
            <line x1="14" y1="0" x2="14" y2="52" stroke="#474931" strokeWidth="1.4" />
            <line x1="18" y1="0" x2="18" y2="52" stroke="#474931" strokeWidth="1.4" />
            <line x1="0" y1="14" x2="52" y2="14" stroke="#474931" strokeWidth="1.4" />
            <line x1="0" y1="18" x2="52" y2="18" stroke="#474931" strokeWidth="1.4" />
            <line x1="40" y1="0" x2="40" y2="52" stroke="#474931" strokeWidth="1" opacity="0.6" />
            <line x1="0" y1="40" x2="52" y2="40" stroke="#474931" strokeWidth="1" opacity="0.6" />
          </pattern>
        );
    }
  };

  return (
    <svg
      className={className}
      viewBox="0 0 200 240"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
    >
      <defs>{renderPatternDef()}</defs>
      <rect width="200" height="240" fill={`url(#${pid})`} />
    </svg>
  );
}

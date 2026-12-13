import { ArrowRight, BookOpen, CheckCircle2, Code2, Sparkles, Terminal } from 'lucide-react';
import type { CalendarDay, ProgressSummary } from '../types/api';

interface HeroSectionProps {
  days: CalendarDay[];
  progress: ProgressSummary | null;
  onOpenDay: (dayId: number) => void;
  onScrollToCalendar: () => void;
}

export function HeroSection({
  days,
  progress,
  onOpenDay,
  onScrollToCalendar,
}: HeroSectionProps) {
  const completedLessons = new Set(progress?.lessons_completed ?? []);
  const nextDay = days.find((d) => !completedLessons.has(d.id)) ?? days[0];
  const overallPercent = progress?.overall_percent ?? 0;
  const lessonsCount = progress?.lessons_completed_count ?? 0;
  const challengesCount = progress?.challenges_completed_count ?? 0;
  const totalDays = progress?.total_days ?? (days.length || 12);

  return (
    <header className="hero">
      <div className="hero-bg-grid" aria-hidden="true" />
      <div className="container hero-inner">
        <div className="hero-copy">
          <div className="hero-eyebrow">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path
                d="M12 1L14.3 9.7L23 12L14.3 14.3L12 23L9.7 14.3L1 12L9.7 9.7L12 1Z"
                fill="currentColor"
              />
            </svg>
            <span>SELF-PACED AI ENGINEERING CURRICULUM</span>
          </div>

          <h1 className="hero-title">12 Days of AI</h1>
          <p className="hero-tagline">Beyond Prompts. Into Engineering.</p>

          <p className="hero-lead">
            Move past surface-level prompting and master the systems architecture behind modern AI.
            Twelve self-paced chapters covering context budgets, tool execution, multi-agent
            orchestration, evaluations, observability, MCP, and sandboxed execution—each paired
            with a runnable Python experiment and engineering challenge.
          </p>

          <div className="hero-actions">
            <button type="button" className="btn btn-primary" onClick={onScrollToCalendar}>
              <span>Explore the 12 Doors</span>
              <ArrowRight size={17} />
            </button>
            {nextDay && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => onOpenDay(nextDay.id)}
              >
                <BookOpen size={16} />
                <span>
                  {lessonsCount > 0 && lessonsCount < totalDays
                    ? `Continue Day ${String(nextDay.id).padStart(2, '0')}`
                    : `Start Day 01: ${days[0]?.title ?? 'Context Engineering'}`}
                </span>
              </button>
            )}
          </div>

          <div className="hero-pillars" aria-label="Curriculum overview">
            <div className="pillar">
              <BookOpen size={16} />
              <span>12 Deep-Dive Chapters</span>
            </div>
            <div className="pillar">
              <Terminal size={16} />
              <span>12 Runnable Python Labs</span>
            </div>
            <div className="pillar">
              <Code2 size={16} />
              <span>12 Build &amp; Break Challenges</span>
            </div>
          </div>
        </div>

        <aside className="hero-progress-card" aria-label="Learning progress">
          <div className="progress-card-header">
            <div>
              <span className="progress-kicker">YOUR PROGRESS</span>
              <h2 className="progress-heading">Engineering Almanac</h2>
            </div>
            <div className="progress-percent-badge">{Math.round(overallPercent)}%</div>
          </div>

          <div
            className="progress-bar-track"
            role="progressbar"
            aria-valuenow={Math.round(overallPercent)}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <div className="progress-bar-fill" style={{ width: `${overallPercent}%` }} />
          </div>

          <div className="progress-metrics">
            <div className="metric-box">
              <div className="metric-icon">
                <CheckCircle2 size={16} />
              </div>
              <div>
                <div className="metric-value">
                  {lessonsCount} <span>/ {totalDays}</span>
                </div>
                <div className="metric-label">Lessons Completed</div>
              </div>
            </div>

            <div className="metric-box">
              <div className="metric-icon metric-icon-gold">
                <Sparkles size={16} />
              </div>
              <div>
                <div className="metric-value">
                  {challengesCount} <span>/ {totalDays}</span>
                </div>
                <div className="metric-label">Challenges Solved</div>
              </div>
            </div>
          </div>

          <div className="progress-mini-grid" aria-label="12-day completion map">
            {Array.from({ length: 12 }, (_, idx) => {
              const id = idx + 1;
              const lessonDone = completedLessons.has(id);
              const challengeDone = (progress?.challenges_completed ?? []).includes(id);
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => onOpenDay(id)}
                  className={`mini-day-pill ${lessonDone ? 'is-lesson-done' : ''} ${
                    challengeDone ? 'is-challenge-done' : ''
                  }`}
                  title={`Day ${id}${lessonDone ? ' · Lesson complete' : ''}${
                    challengeDone ? ' · Challenge complete' : ''
                  }`}
                >
                  {String(id).padStart(2, '0')}
                </button>
              );
            })}
          </div>

          <p className="progress-footnote">
            All 12 days are permanently unlocked for self-paced study. Progress is saved
            automatically.
          </p>
        </aside>
      </div>
    </header>
  );
}

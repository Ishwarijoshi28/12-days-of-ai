import { useMemo, useState } from 'react';
import { ArrowUpRight, Award, Check, Sparkles } from 'lucide-react';
import type { CalendarDay, Difficulty, ProgressSummary } from '../types/api';
import { DayPattern } from './DayPattern';

interface CalendarGridProps {
  days: CalendarDay[];
  progress: ProgressSummary | null;
  onSelectDay: (dayId: number) => void;
}

type FilterValue = 'all' | 'remaining' | 'completed' | Difficulty;

const FILTERS: { value: FilterValue; label: string }[] = [
  { value: 'all', label: 'All 12 Days' },
  { value: 'remaining', label: 'Remaining' },
  { value: 'completed', label: 'Completed' },
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
];

export function CalendarGrid({ days, progress, onSelectDay }: CalendarGridProps) {
  const [filter, setFilter] = useState<FilterValue>('all');

  const lessonDoneSet = useMemo(
    () => new Set(progress?.lessons_completed ?? []),
    [progress],
  );
  const challengeDoneSet = useMemo(
    () => new Set(progress?.challenges_completed ?? []),
    [progress],
  );

  const filteredDays = useMemo(() => {
    return days.filter((day) => {
      const isDone = lessonDoneSet.has(day.id);
      if (filter === 'remaining') return !isDone;
      if (filter === 'completed') return isDone;
      if (filter === 'beginner' || filter === 'intermediate' || filter === 'advanced') {
        return day.difficulty === filter;
      }
      return true;
    });
  }, [days, filter, lessonDoneSet]);

  return (
    <section id="calendar-section" className="calendar-section">
      <div className="container">
        <div className="section-header">
          <div>
            <span className="section-kicker">THE 12-DAY CURRICULUM</span>
            <h2 className="section-title">Open Any Door to Begin</h2>
            <p className="section-subtitle">
              Each door reveals a structured engineering chapter, a runnable Python experiment,
              failure modes to watch for, and an implementation challenge.
            </p>
          </div>

          <div className="filter-bar" role="tablist" aria-label="Filter calendar days">
            {FILTERS.map((item) => (
              <button
                key={item.value}
                type="button"
                role="tab"
                aria-selected={filter === item.value}
                className={`filter-pill ${filter === item.value ? 'is-active' : ''}`}
                onClick={() => setFilter(item.value)}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>

        {filteredDays.length === 0 ? (
          <div className="empty-filter-state">
            <Sparkles size={20} />
            <p>No days match this filter yet.</p>
            <button type="button" className="btn btn-secondary" onClick={() => setFilter('all')}>
              Show All 12 Days
            </button>
          </div>
        ) : (
          <div className="advent-grid">
            {filteredDays.map((day) => {
              const lessonDone = lessonDoneSet.has(day.id);
              const challengeDone = challengeDoneSet.has(day.id);
              const dayNum = String(day.id).padStart(2, '0');

              return (
                <article
                  key={day.id}
                  className={`advent-door ${lessonDone ? 'is-completed' : ''}`}
                >
                  <button
                    type="button"
                    className="advent-door-btn"
                    onClick={() => onSelectDay(day.id)}
                    aria-label={`Open Day ${day.id}: ${day.title}`}
                  >
                    <div className="door-visual">
                      <div className="door-interior" aria-hidden="true">
                        <span>OPEN CHAPTER {dayNum}</span>
                      </div>
                      <div className="door-shutter">
                        <DayPattern dayId={day.id} className="door-pattern-svg" />
                        <div className="door-shutter-overlay" />
                        <div className="door-top-row">
                          <span className="door-number-plate">DAY {dayNum}</span>
                          <span className={`difficulty-badge diff-${day.difficulty}`}>
                            {day.difficulty}
                          </span>
                        </div>
                        {lessonDone && (
                          <div className="door-seal" title="Lesson completed">
                            <Check size={14} strokeWidth={2.6} />
                            <span>Done</span>
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="door-body">
                      <h3 className="door-title">{day.title}</h3>
                      <p className="door-description">{day.description}</p>

                      <div className="door-footer">
                        <div className="door-status-pills">
                          <span className={`status-dot ${lessonDone ? 'is-done' : ''}`}>
                            {lessonDone ? 'Lesson ✓' : '8 Sections'}
                          </span>
                          {challengeDone && (
                            <span className="status-dot is-gold">
                              <Award size={12} /> Challenge
                            </span>
                          )}
                        </div>
                        <span className="door-cta">
                          <span>{lessonDone ? 'Revisit' : 'Open'}</span>
                          <ArrowUpRight size={15} />
                        </span>
                      </div>
                    </div>
                  </button>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}

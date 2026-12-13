import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Award,
  BookOpen,
  Check,
  CheckCircle2,
  Compass,
  Copy,
  Cpu,
  ExternalLink,
  Flame,
  Hammer,
  Lightbulb,
  Loader2,
  Play,
  Sparkles,
  Terminal,
  Trophy,
} from 'lucide-react';
import { api, ApiClientError } from '../api/client';
import type {
  ExperimentRunResult,
  LessonResponse,
  LessonSection,
  ProgressSummary,
} from '../types/api';
import { DayPattern } from './DayPattern';
import { MarkdownRenderer } from './MarkdownRenderer';

interface LessonViewProps {
  dayId: number;
  totalDays: number;
  runnerEnabled: boolean;
  progress: ProgressSummary | null;
  onProgressUpdate: (next: ProgressSummary) => void;
  onBack: () => void;
  onNavigateDay: (dayId: number) => void;
}

const SECTION_ICONS: Record<LessonSection['key'], React.ReactNode> = {
  big_idea: <Lightbulb size={18} />,
  why_it_matters: <Flame size={18} />,
  under_the_hood: <Cpu size={18} />,
  real_world_applications: <Compass size={18} />,
  build_it: <Hammer size={18} />,
  break_it: <AlertTriangle size={18} />,
  challenge: <Trophy size={18} />,
  go_deeper: <BookOpen size={18} />,
};

function getCriteriaStorageKey(dayId: number) {
  return `tdai_criteria_day_${dayId}`;
}

export function LessonView({
  dayId,
  totalDays,
  runnerEnabled,
  progress,
  onProgressUpdate,
  onBack,
  onNavigateDay,
}: LessonViewProps) {
  const [data, setData] = useState<LessonResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [copiedCmd, setCopiedCmd] = useState(false);
  const [copiedCode, setCopiedCode] = useState(false);

  const [running, setRunning] = useState(false);
  const [runResult, setRunResult] = useState<ExperimentRunResult | null>(null);
  const [runError, setRunError] = useState<string | null>(null);

  const [submittingLesson, setSubmittingLesson] = useState(false);
  const [submittingChallenge, setSubmittingChallenge] = useState(false);
  const [actionMessage, setActionMessage] = useState<string | null>(null);

  const [checkedCriteria, setCheckedCriteria] = useState<Record<number, boolean>>({});

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    setRunResult(null);
    setRunError(null);
    setActionMessage(null);
    window.scrollTo({ top: 0, behavior: 'smooth' });

    try {
      const saved = localStorage.getItem(getCriteriaStorageKey(dayId));
      setCheckedCriteria(saved ? JSON.parse(saved) : {});
    } catch {
      setCheckedCriteria({});
    }

    api
      .getLesson(dayId)
      .then((res) => {
        if (active) {
          setData(res);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof ApiClientError
              ? err.message
              : 'Failed to load this lesson. Please try again.',
          );
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [dayId]);

  const lessonCompleted = (progress?.lessons_completed ?? []).includes(dayId);
  const challengeCompleted = (progress?.challenges_completed ?? []).includes(dayId);

  const handleCopy = async (text: string, which: 'cmd' | 'code') => {
    try {
      await navigator.clipboard.writeText(text);
      if (which === 'cmd') {
        setCopiedCmd(true);
        setTimeout(() => setCopiedCmd(false), 1800);
      } else {
        setCopiedCode(true);
        setTimeout(() => setCopiedCode(false), 1800);
      }
    } catch {
      // Clipboard API unavailable
    }
  };

  const handleRunExperiment = async () => {
    setRunning(true);
    setRunError(null);
    try {
      const result = await api.runExperiment(dayId);
      setRunResult(result);
    } catch (err) {
      setRunError(
        err instanceof ApiClientError ? err.message : 'Could not execute the experiment.',
      );
    } finally {
      setRunning(false);
    }
  };

  const handleCompleteLesson = async () => {
    setSubmittingLesson(true);
    setActionMessage(null);
    try {
      const res = await api.completeLesson(dayId);
      onProgressUpdate(res.progress);
      setActionMessage(
        res.already_completed
          ? 'Lesson was already marked complete.'
          : 'Lesson marked complete! Great engineering progress.',
      );
    } catch (err) {
      setActionMessage(err instanceof ApiClientError ? err.message : 'Failed to save progress.');
    } finally {
      setSubmittingLesson(false);
    }
  };

  const handleCompleteChallenge = async () => {
    setSubmittingChallenge(true);
    setActionMessage(null);
    try {
      const res = await api.completeChallenge(dayId);
      onProgressUpdate(res.progress);
      setActionMessage(
        res.already_completed
          ? 'Challenge was already marked complete.'
          : 'Challenge marked complete!',
      );
    } catch (err) {
      setActionMessage(err instanceof ApiClientError ? err.message : 'Failed to save progress.');
    } finally {
      setSubmittingChallenge(false);
    }
  };

  const toggleCriterion = (idx: number) => {
    setCheckedCriteria((prev) => {
      const next = { ...prev, [idx]: !prev[idx] };
      try {
        localStorage.setItem(getCriteriaStorageKey(dayId), JSON.stringify(next));
      } catch {
        // ignore storage quota errors
      }
      return next;
    });
  };

  if (loading) {
    return (
      <main className="lesson-shell">
        <div className="container lesson-loading">
          <Loader2 size={28} className="spin" />
          <p>Opening Day {String(dayId).padStart(2, '0')}...</p>
        </div>
      </main>
    );
  }

  if (error || !data) {
    return (
      <main className="lesson-shell">
        <div className="container lesson-error-box">
          <AlertTriangle size={28} />
          <h2>Could not open Day {dayId}</h2>
          <p>{error ?? 'Lesson data is unavailable.'}</p>
          <div className="lesson-error-actions">
            <button type="button" className="btn btn-secondary" onClick={onBack}>
              <ArrowLeft size={16} /> Back to Calendar
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => onNavigateDay(dayId)}
            >
              Retry
            </button>
          </div>
        </div>
      </main>
    );
  }

  const { day, lesson } = data;
  const dayNum = String(day.id).padStart(2, '0');

  return (
    <main className="lesson-shell">
      <div className="lesson-topbar">
        <div className="container lesson-topbar-inner">
          <button type="button" className="back-link" onClick={onBack}>
            <ArrowLeft size={16} />
            <span>All 12 Days</span>
          </button>

          <div className="topbar-center">
            <span className="topbar-day-label">
              DAY {dayNum} OF {totalDays}
            </span>
            <span className="topbar-title-truncate">{day.title}</span>
          </div>

          <div className="topbar-nav-btns">
            <button
              type="button"
              className="icon-nav-btn"
              disabled={dayId <= 1}
              onClick={() => onNavigateDay(dayId - 1)}
              aria-label="Previous day"
            >
              <ArrowLeft size={16} />
              <span className="hide-sm">Prev</span>
            </button>
            <button
              type="button"
              className="icon-nav-btn"
              disabled={dayId >= totalDays}
              onClick={() => onNavigateDay(dayId + 1)}
              aria-label="Next day"
            >
              <span className="hide-sm">Next</span>
              <ArrowRight size={16} />
            </button>
          </div>
        </div>
      </div>

      <header className="lesson-banner">
        <div className="container lesson-banner-inner">
          <div className="lesson-banner-pattern">
            <DayPattern dayId={day.id} className="banner-pattern-svg" />
            <div className="banner-number">DAY {dayNum}</div>
          </div>

          <div className="lesson-banner-content">
            <div className="lesson-meta-row">
              <span className={`difficulty-badge diff-${day.difficulty}`}>{day.difficulty}</span>
              {lessonCompleted && (
                <span className="status-pill is-done">
                  <CheckCircle2 size={14} /> Lesson Complete
                </span>
              )}
              {challengeCompleted && (
                <span className="status-pill is-gold">
                  <Award size={14} /> Challenge Complete
                </span>
              )}
            </div>

            <h1 className="lesson-title">{day.title}</h1>
            <p className="lesson-description">{day.description}</p>
          </div>
        </div>
      </header>

      <div className="container lesson-layout">
        <aside className="lesson-sidebar" aria-label="Lesson sections">
          <div className="sidebar-sticky">
            <div className="sidebar-heading">CHAPTER SECTIONS</div>
            <nav className="section-nav">
              {lesson.sections.map((sec, idx) => (
                <a key={sec.key} href={`#section-${sec.key}`} className="section-nav-link">
                  <span className="section-nav-num">{String(idx + 1).padStart(2, '0')}</span>
                  <span>{sec.title}</span>
                </a>
              ))}
            </nav>

            <div className="sidebar-progress-box">
              <button
                type="button"
                className={`btn btn-full ${lessonCompleted ? 'btn-completed' : 'btn-primary'}`}
                onClick={handleCompleteLesson}
                disabled={submittingLesson}
              >
                {submittingLesson ? (
                  <Loader2 size={16} className="spin" />
                ) : (
                  <CheckCircle2 size={16} />
                )}
                <span>{lessonCompleted ? 'Lesson Completed' : 'Mark Lesson Complete'}</span>
              </button>

              {actionMessage && <p className="action-feedback">{actionMessage}</p>}
            </div>
          </div>
        </aside>

        <div className="lesson-sections">
          {lesson.sections.map((section, idx) => (
            <section
              key={section.key}
              id={`section-${section.key}`}
              className={`lesson-section-card section-${section.key}`}
            >
              <div className="section-card-header">
                <div className="section-icon-wrap">{SECTION_ICONS[section.key]}</div>
                <div>
                  <span className="section-step-num">
                    PART {String(idx + 1).padStart(2, '0')}
                  </span>
                  <h2 className="section-card-title">{section.title}</h2>
                </div>
              </div>

              <MarkdownRenderer content={section.body} />

              {section.key === 'build_it' && section.code && (
                <div className="lab-container">
                  <div className="lab-toolbar">
                    <div className="lab-file-info">
                      <Terminal size={15} />
                      <span className="lab-filename">{section.code.filename}</span>
                      <span className="lab-lang-badge">{section.code.language}</span>
                    </div>

                    <div className="lab-actions">
                      <div className="run-cmd-pill">
                        <code>{section.code.run}</code>
                        <button
                          type="button"
                          className="copy-mini-btn"
                          onClick={() => handleCopy(section.code!.run, 'cmd')}
                          title="Copy run command"
                        >
                          {copiedCmd ? <Check size={13} /> : <Copy size={13} />}
                        </button>
                      </div>

                      <button
                        type="button"
                        className="btn btn-sm btn-secondary"
                        onClick={() => handleCopy(section.code!.source, 'code')}
                      >
                        {copiedCode ? <Check size={14} /> : <Copy size={14} />}
                        <span>{copiedCode ? 'Copied' : 'Copy Code'}</span>
                      </button>

                      {runnerEnabled ? (
                        <button
                          type="button"
                          className="btn btn-sm btn-primary"
                          onClick={handleRunExperiment}
                          disabled={running}
                        >
                          {running ? (
                            <Loader2 size={14} className="spin" />
                          ) : (
                            <Play size={14} />
                          )}
                          <span>{running ? 'Running...' : 'Run Experiment'}</span>
                        </button>
                      ) : (
                        <span className="lab-local-note">Run locally in Python 3.10+</span>
                      )}
                    </div>
                  </div>

                  <div className="code-viewer">
                    <pre>
                      <code>
                        {section.code.source.split('\n').map((line, lineIdx) => (
                          <div key={lineIdx} className="code-line">
                            <span className="code-line-num">{lineIdx + 1}</span>
                            <span className="code-line-text">{line || ' '}</span>
                          </div>
                        ))}
                      </code>
                    </pre>
                  </div>

                  {runError && (
                    <div className="lab-output lab-output-error">
                      <div className="lab-output-header">
                        <span>Execution Error</span>
                      </div>
                      <pre>{runError}</pre>
                    </div>
                  )}

                  {runResult && (
                    <div
                      className={`lab-output ${
                        runResult.exit_code === 0 ? 'lab-output-ok' : 'lab-output-error'
                      }`}
                    >
                      <div className="lab-output-header">
                        <span>
                          Live Output · {runResult.filename} (exit {runResult.exit_code})
                        </span>
                        <span className="lab-duration">{runResult.duration_ms} ms</span>
                      </div>
                      {runResult.stdout && <pre className="lab-stdout">{runResult.stdout}</pre>}
                      {runResult.stderr && <pre className="lab-stderr">{runResult.stderr}</pre>}
                      {!runResult.stdout && !runResult.stderr && (
                        <pre className="lab-stdout">(no output)</pre>
                      )}
                    </div>
                  )}

                  {section.expected_output && (
                    <details className="expected-output-box" open={!runResult}>
                      <summary>Expected Output Reference</summary>
                      <pre>{section.expected_output}</pre>
                    </details>
                  )}
                </div>
              )}

              {section.key === 'challenge' && section.acceptance_criteria && (
                <div className="challenge-workbench">
                  <div className="challenge-workbench-header">
                    <Sparkles size={16} />
                    <span>Acceptance Criteria Checklist</span>
                  </div>
                  <ul className="criteria-list">
                    {section.acceptance_criteria.map((criterion, cIdx) => {
                      const checked = Boolean(checkedCriteria[cIdx]);
                      return (
                        <li key={cIdx}>
                          <label className={`criteria-item ${checked ? 'is-checked' : ''}`}>
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={() => toggleCriterion(cIdx)}
                            />
                            <span className="criteria-box">
                              {checked && <Check size={12} strokeWidth={3} />}
                            </span>
                            <span className="criteria-text">
                              <MarkdownRenderer content={criterion} />
                            </span>
                          </label>
                        </li>
                      );
                    })}
                  </ul>

                  <div className="challenge-footer">
                    <button
                      type="button"
                      className={`btn ${challengeCompleted ? 'btn-completed' : 'btn-gold'}`}
                      onClick={handleCompleteChallenge}
                      disabled={submittingChallenge}
                    >
                      {submittingChallenge ? (
                        <Loader2 size={16} className="spin" />
                      ) : (
                        <Award size={16} />
                      )}
                      <span>
                        {challengeCompleted ? 'Challenge Completed' : 'Mark Challenge Complete'}
                      </span>
                    </button>
                  </div>
                </div>
              )}

              {section.key === 'go_deeper' && section.resources && (
                <div className="resources-grid">
                  {section.resources.map((res, rIdx) => (
                    <a
                      key={rIdx}
                      href={res.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="resource-card"
                    >
                      <div className="resource-top">
                        <span className={`resource-kind kind-${res.kind}`}>{res.kind}</span>
                        <ExternalLink size={14} className="resource-ext-icon" />
                      </div>
                      <h3 className="resource-title">{res.title}</h3>
                      {res.author && <p className="resource-author">{res.author}</p>}
                    </a>
                  ))}
                </div>
              )}
            </section>
          ))}

          <div className="lesson-bottom-cta">
            <div className="bottom-cta-status">
              <h3>Finished Day {dayNum}?</h3>
              <p>
                Record your completion to update your Engineering Almanac, then continue to the
                next chapter.
              </p>
            </div>
            <div className="bottom-cta-buttons">
              <button
                type="button"
                className={`btn ${lessonCompleted ? 'btn-completed' : 'btn-primary'}`}
                onClick={handleCompleteLesson}
                disabled={submittingLesson}
              >
                <CheckCircle2 size={16} />
                <span>{lessonCompleted ? 'Lesson Completed' : 'Mark Lesson Complete'}</span>
              </button>
              {dayId < totalDays ? (
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => onNavigateDay(dayId + 1)}
                >
                  <span>Next: Day {String(dayId + 1).padStart(2, '0')}</span>
                  <ArrowRight size={16} />
                </button>
              ) : (
                <button type="button" className="btn btn-secondary" onClick={onBack}>
                  <span>Return to Calendar</span>
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}

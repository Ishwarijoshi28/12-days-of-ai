import { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';
import { api, ApiClientError } from './api/client';
import { CalendarGrid } from './components/CalendarGrid';
import { HeroSection } from './components/HeroSection';
import { LessonView } from './components/LessonView';
import type { CalendarDay, ProgressSummary } from './types/api';

function parseDayFromHash(): number | null {
  const match = /^#\/day\/(\d+)$/.exec(window.location.hash);
  if (!match) return null;
  const num = Number(match[1]);
  return Number.isInteger(num) && num >= 1 && num <= 12 ? num : null;
}

export function App() {
  const [days, setDays] = useState<CalendarDay[]>([]);
  const [progress, setProgress] = useState<ProgressSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedDayId, setSelectedDayId] = useState<number | null>(() => parseDayFromHash());

  const loadInitialData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [daysData, progressData] = await Promise.all([api.listDays(), api.getProgress()]);
      setDays(daysData);
      setProgress(progressData);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : 'Could not connect to the 12 Days of AI backend.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  useEffect(() => {
    const onHashChange = () => {
      setSelectedDayId(parseDayFromHash());
    };
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const openDay = useCallback((dayId: number) => {
    window.location.hash = `#/day/${dayId}`;
    setSelectedDayId(dayId);
  }, []);

  const goHome = useCallback(() => {
    window.location.hash = '#/';
    setSelectedDayId(null);
  }, []);

  const scrollToCalendar = useCallback(() => {
    const el = document.getElementById('calendar-section');
    el?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  if (loading && days.length === 0) {
    return (
      <div className="app-shell">
        <div className="container boot-state">
          <div className="boot-star" aria-hidden="true">
            ✦
          </div>
          <p>Loading 12 Days of AI...</p>
        </div>
      </div>
    );
  }

  if (error && days.length === 0) {
    return (
      <div className="app-shell">
        <div className="container boot-state boot-error">
          <AlertTriangle size={28} />
          <h1>Backend Connection Needed</h1>
          <p>{error}</p>
          <button type="button" className="btn btn-primary" onClick={loadInitialData}>
            <RefreshCw size={16} />
            <span>Retry Connection</span>
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <nav className="site-nav" aria-label="Primary navigation">
        <div className="container site-nav-inner">
          <button type="button" className="brand-mark" onClick={goHome}>
            <span className="brand-star" aria-hidden="true">
              ✦
            </span>
            <span className="brand-text">12 DAYS OF AI</span>
          </button>

          <div className="nav-right">
            <span className="nav-tagline hide-sm">Beyond Prompts. Into Engineering.</span>
            {progress && (
              <button
                type="button"
                className="nav-progress-pill"
                onClick={selectedDayId ? goHome : scrollToCalendar}
              >
                <span>
                  {progress.lessons_completed_count}/{progress.total_days} Lessons
                </span>
                <span className="nav-dot">·</span>
                <span>{Math.round(progress.overall_percent)}%</span>
              </button>
            )}
          </div>
        </div>
      </nav>

      {selectedDayId !== null ? (
        <LessonView
          dayId={selectedDayId}
          totalDays={days.length || 12}
          progress={progress}
          onProgressUpdate={setProgress}
          onBack={goHome}
          onNavigateDay={openDay}
        />
      ) : (
        <>
          <HeroSection
            days={days}
            progress={progress}
            onOpenDay={openDay}
            onScrollToCalendar={scrollToCalendar}
          />
          <CalendarGrid days={days} progress={progress} onSelectDay={openDay} />
        </>
      )}

      <footer className="site-footer">
        <div className="container footer-inner">
          <div>
            <strong>12 Days of AI</strong> — Beyond Prompts. Into Engineering.
          </div>
          <div className="footer-note">
            12 Concepts · 12 Python Experiments · 12 Engineering Challenges
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;

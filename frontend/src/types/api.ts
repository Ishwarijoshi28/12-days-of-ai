export type Difficulty = 'beginner' | 'intermediate' | 'advanced';

export interface CalendarDay {
  id: number;
  date: string;
  title: string;
  description: string;
  difficulty: Difficulty;
  unlocked: boolean;
  status: 'unlocked' | 'locked';
  unlocks_at: string;
}

export interface BuildItCode {
  language: string;
  filename: string;
  run: string;
  source: string;
}

export interface GoDeeperResource {
  title: string;
  url: string;
  kind: 'documentation' | 'paper' | 'article' | 'repository' | 'tool';
  author?: string;
}

export interface LessonSection {
  key:
    | 'big_idea'
    | 'why_it_matters'
    | 'under_the_hood'
    | 'real_world_applications'
    | 'build_it'
    | 'break_it'
    | 'challenge'
    | 'go_deeper';
  title: string;
  body: string;
  code?: BuildItCode;
  expected_output?: string;
  acceptance_criteria?: string[];
  resources?: GoDeeperResource[];
}

export interface LessonData {
  day_id: number;
  sections: LessonSection[];
}

export interface LessonResponse {
  day: CalendarDay;
  lesson: LessonData;
}

export interface DayProgressEntry {
  day_id: number;
  unlocked: boolean;
  lesson_completed_at: string | null;
  challenge_completed_at: string | null;
}

export interface ProgressSummary {
  client_id: string;
  total_days: number;
  lessons_completed: number[];
  challenges_completed: number[];
  lessons_completed_count: number;
  challenges_completed_count: number;
  lessons_percent: number;
  challenges_percent: number;
  overall_percent: number;
  days: DayProgressEntry[];
}

export interface CompletionResponse {
  day_id: number;
  type: 'lesson' | 'challenge';
  completed_at: string;
  already_completed: boolean;
  progress: ProgressSummary;
}

export interface ExperimentRunResult {
  day_id: number;
  filename: string;
  exit_code: number;
  stdout: string;
  stderr: string;
  timed_out: boolean;
  duration_ms: number;
}

export interface HealthResponse {
  status: string;
  service: string;
  timezone: string;
  server_time: string;
  simulated_clock: boolean;
  experiment_runner_enabled: boolean;
  calendar_days: number;
}

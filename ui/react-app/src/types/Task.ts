export interface Task {
  task_id: string;
  title: string;
  description: string | null;
  assignee: string | null;
  priority: string | null;
  story_points: number | null;
  dependencies: string[];
  reasoning_summary: string | null;
  confidence_score: number | null;
}
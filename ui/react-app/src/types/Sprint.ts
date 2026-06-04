import type { Task } from './Task'

export interface Sprint {
  sprint_id: string;
  title: string;
  goal: string | null;
  start_date: string | null;
  end_date: string | null;
  tasks: Task[];
}
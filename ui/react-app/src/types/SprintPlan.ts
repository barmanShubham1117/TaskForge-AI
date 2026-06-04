import type { Sprint } from './Sprint'

export interface SprintPlan {
  project_name: string;
  sprints: Sprint[];
}
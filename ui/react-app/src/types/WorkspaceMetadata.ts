import type { ExportHistoryRecord } from './export'

export interface WorkspaceMetadata {
  workspace_id: string;
  workspace_name: string | null;
  owner: string | null;
  created_at: string | null;
  updated_at: string | null;
  exports: ExportHistoryRecord[];
}

export interface Operation {
  operation_id: string;
  operation_type: string;
  payload: Record<string, unknown>;
  timestamp: string;
}

export interface Operation {
  operation_id: string;
  operation_type: string;
  payload: Record<string, any>;
  timestamp: string;
}
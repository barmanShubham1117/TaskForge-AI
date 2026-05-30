export interface Warning {
  warning_id: string;
  code: string;
  severity: string;
  message: string;
  affected_entities: string[];
}
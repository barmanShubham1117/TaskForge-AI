export interface RepairAction {
  repair_id: string;
  action_type: string;
  reason: string;
  affected_entities: string[];
}
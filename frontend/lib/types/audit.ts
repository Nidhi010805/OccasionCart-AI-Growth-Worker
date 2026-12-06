export interface AuditEvent {
  id: string;
  session_id: string;

  event_type: string;
  actor_type: string;

  message?: string | null;

  metadata_json: Record<
    string,
    unknown
  >;

  created_at: string;
}

export interface AuditTrail {
  session_id: string;
  events: AuditEvent[];
  total: number;
}
import type {
  AuditEvent,
} from "@/lib/types/audit";

export function AuditTimeline({
  events,
}: {
  events: AuditEvent[];
}) {
  return (
    <div
      style={{
        display: "grid",
        gap: 12,
      }}
    >
      {events.map(
        (event) => (
          <article
            key={event.id}
            className="oc-card"
            style={{
              padding: 18,
            }}
          >
            <strong>
              {event.event_type.replaceAll(
                "_",
                " "
              )}
            </strong>

            <p
              style={{
                color:
                  "var(--muted)",
              }}
            >
              {event.message ??
                "Recorded event"}
            </p>
          </article>
        )
      )}
    </div>
  );
}
import type {
  ShoppingIntent,
} from "@/lib/types/agent";

export function IntentSummary({
  intent,
}: {
  intent: ShoppingIntent;
}) {
  const chips = [
    intent.occasion,
    intent.event_time,
    intent.existing_outfit_color,
    intent.existing_outfit_type,
    ...intent.style_preferences,
  ].filter(Boolean) as string[];

  return (
    <div
      className="oc-card"
      style={{ padding: 22 }}
    >
      <div
        style={{
          fontSize: 11,
          fontWeight: 800,
          letterSpacing: "0.1em",
          color: "var(--brand)",
          marginBottom: 10,
        }}
      >
        AI UNDERSTOOD
      </div>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: 8,
        }}
      >
        {chips.map((chip) => (
          <span
            key={chip}
            className="oc-chip"
          >
            {chip}
          </span>
        ))}
      </div>
    </div>
  );
}
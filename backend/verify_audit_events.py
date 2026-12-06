#!/usr/bin/env python
"""Quick verification that audit events are correctly defined."""

from app.models.audit_event import AuditEventType

events = list(AuditEventType)
event_names = [e.name for e in events]

print(f"✓ Total audit event types: {len(events)}")
print(f"✓ INTENT_PARSED exists: {'INTENT_PARSED' in event_names}")
print(f"✓ PLAN_CREATED exists: {'PLAN_CREATED' in event_names}")

# Print all events
print("\nAll event types:")
for name in sorted(event_names):
    print(f"  - {name}")

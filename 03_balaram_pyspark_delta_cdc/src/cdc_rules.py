def should_apply(incoming_sequence, stored_sequence):
    """Reject stale/out-of-order CDC events; accept only strictly newer sequence."""
    return int(incoming_sequence) > int(stored_sequence)

def apply_event(current_record, event):
    op=event["operation"].upper()
    if op=="INSERT":
        return dict(event["payload"])
    if op=="UPDATE":
        if current_record is None:
            return dict(event["payload"])
        return {**current_record, **event["payload"]}
    if op=="DELETE":
        # Soft-delete/tombstone preserves auditability and history.
        return {**(current_record or {}), "is_deleted": True}
    raise ValueError(f"Unsupported CDC operation: {op}")

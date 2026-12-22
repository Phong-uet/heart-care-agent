from collections.abc import Iterable

from app.models.alert import AlertSeverity

# Từ nghiêm trọng nhất đến nhẹ nhất
SEVERITY_ORDER = [AlertSeverity.emergency, AlertSeverity.urgent, AlertSeverity.warning]


def top_severity(severities: Iterable[AlertSeverity]) -> AlertSeverity | None:
    present = set(severities)
    for severity in SEVERITY_ORDER:
        if severity in present:
            return severity
    return None


def priority_rank(severity: AlertSeverity | None) -> int:
    """Số nhỏ hơn thì được xếp trước. Bệnh nhân không có cảnh báo xếp cuối."""
    if severity in SEVERITY_ORDER:
        return SEVERITY_ORDER.index(severity)
    return len(SEVERITY_ORDER)
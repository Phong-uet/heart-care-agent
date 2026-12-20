from app.agent import rules
from app.agent.state import BPAgentState
from app.models.bp_classification import ClassificationLevel

LEVEL_MESSAGES = {
    ClassificationLevel.normal: (
        "Huyết áp của bạn đang ở mức bình thường theo ngưỡng hiện tại. "
        "Hãy tiếp tục đo đều đặn."
    ),
    ClassificationLevel.elevated: (
        "Huyết áp của bạn hơi cao so với mức bình thường. "
        "Hãy tiếp tục theo dõi đều đặn."
    ),
    ClassificationLevel.stage1: (
        "Huyết áp của bạn đang ở mức tăng huyết áp độ 1 theo ngưỡng hiện tại. "
        "Hãy tiếp tục đo đều đặn và trao đổi với bác sĩ ở lần khám tới."
    ),
    ClassificationLevel.stage2: (
        "Huyết áp của bạn đang ở mức tăng huyết áp độ 2 theo ngưỡng hiện tại. "
        "Hãy liên hệ bác sĩ sớm để được hướng dẫn."
    ),
}


def collect(state: BPAgentState) -> dict:
    """Chuẩn hóa đầu vào: tránh None, bỏ trùng triệu chứng."""
    return {
        "context": state.get("context") or {},
        "symptoms": sorted(set(state.get("symptoms") or [])),
        "recent_readings": state.get("recent_readings") or [],
        "repeat_confirmed": bool(state.get("repeat_confirmed")),
    }


def validate_quality_node(state: BPAgentState) -> dict:
    result = rules.validate_quality(
        state["context"],
        state["systolic"],
        state["diastolic"],
        state["recent_readings"],
        state["thresholds"],
        repeat_confirmed=state["repeat_confirmed"],
    )
    return {
        "quality_flags": result.flags,
        "guidance": result.guidance,
        "needs_recheck": result.needs_recheck,
    }


def classify(state: BPAgentState) -> dict:
    level = rules.classify_bp(
        state["systolic"], state["diastolic"], state["thresholds"]
    )
    return {
        "classification": level,
        "is_emergency": rules.has_emergency_symptoms(state["symptoms"], level),
    }


def route_after_classify(state: BPAgentState) -> str:
    """Thứ tự ưu tiên: cấp cứu > đo lại > tư vấn."""
    if (
        state["is_emergency"]
        or state["classification"] == ClassificationLevel.hypertensive_crisis
    ):
        return "escalate"
    if state["needs_recheck"]:
        return "request_recheck"
    return "educate"


def escalate(state: BPAgentState) -> dict:
    s, d = state["systolic"], state["diastolic"]
    symptoms = ", ".join(state["symptoms"]) or "không có"
    flags = state.get("quality_flags") or []
    quality_note = f" Lưu ý chất lượng đo: {', '.join(flags)}." if flags else ""

    if state["is_emergency"]:
        return {
            "outcome": "emergency",
            "alert": {
                "severity": "emergency",
                "message": f"KHẨN CẤP: huyết áp {s}/{d}, triệu chứng khai báo: {symptoms}.{quality_note}",
            },
            "patient_message": (
                "Bạn có dấu hiệu cần được cấp cứu. Hãy gọi 115 hoặc đến cơ sở "
                "cấp cứu gần nhất ngay, không tự lái xe. Đừng chờ đo lại."
            ),
        }

    return {
        "outcome": "urgent",
        "alert": {
            "severity": "urgent",
            "message": (
                f"Huyết áp rất cao {s}/{d} (mức cơn tăng huyết áp), "
                f"chưa khai báo triệu chứng nguy hiểm.{quality_note}"
            ),
        },
        "patient_message": (
            "Huyết áp của bạn đang ở mức rất cao. Hãy ngồi nghỉ yên tĩnh vài phút "
            "rồi đo lại, và liên hệ bác sĩ ngay trong hôm nay. Nếu xuất hiện đau "
            "ngực, khó thở, yếu hoặc liệt một bên, nói khó, hãy gọi 115 ngay."
        ),
    }


def request_recheck(state: BPAgentState) -> dict:
    steps = " ".join(state["guidance"])
    return {
        "outcome": "recheck_required",
        "classification": None,  # số đo chưa đáng tin nên không phân loại
        "alert": None,
        "patient_message": (
            "Kết quả đo này chưa đủ tin cậy nên chưa được phân loại. " + steps
        ),
    }


def educate(state: BPAgentState) -> dict:
    # Giai đoạn 5 sẽ thay thông điệp cố định này bằng tư vấn RAG có trích nguồn
    return {
        "outcome": "classified",
        "alert": None,
        "patient_message": LEVEL_MESSAGES[state["classification"]],
    }
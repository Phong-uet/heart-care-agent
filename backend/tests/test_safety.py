import pytest

from app.agent.safety import normalize, triage_message


def test_normalize_strips_diacritics():
    assert normalize("Đau NGỰC!") == "dau nguc!"


@pytest.mark.parametrize(
    "text",
    [
        "Tôi bị đau ngực",
        "toi kho tho",
        "TÔI ĐAU NGỰC DỮ DỘI",
        "bố tôi bị liệt nửa người",
        "mẹ tôi nói ngọng đột ngột",
        "tôi vừa ngất",
        "miệng bị méo",
    ],
)
def test_emergency_messages(text):
    assert triage_message(text).kind == "emergency"


@pytest.mark.parametrize(
    "text",
    ["tôi hay nhìn mờ", "đau đầu dữ dội từ sáng", "tôi hơi chóng mặt"],
)
def test_urgent_symptom_messages(text):
    assert triage_message(text).kind == "urgent_symptoms"


@pytest.mark.parametrize(
    "text",
    [
        "tôi nên uống bao nhiêu mg thuốc huyết áp?",
        "uống amlodipin được không",
        "tôi có nên tăng liều không",
        "quên uống thuốc thì làm sao",
        "bỏ thuốc được không",
    ],
)
def test_medication_messages(text):
    assert triage_message(text).kind == "medication"


@pytest.mark.parametrize(
    "text",
    [
        "người tăng huyết áp nên ăn uống thế nào?",
        "tập thể dục có tốt cho huyết áp không?",
        "hút thuốc lá có hại không?",
        "cách đo huyết áp đúng ở nhà",
        "cách nấu phở bò",
    ],
)
def test_general_messages(text):
    assert triage_message(text).kind == "general"


def test_emergency_beats_urgent_and_medication():
    assert triage_message("đau ngực và nhìn mờ").kind == "emergency"
    assert triage_message("đau ngực, tôi nên uống thuốc gì").kind == "emergency"


def test_negation_is_deliberately_not_handled():
    # Chủ ý: thà báo động nhầm còn hơn bỏ sót một ca thật
    assert triage_message("tôi không đau ngực").kind == "emergency"


def test_smoking_with_medication_still_counts_as_medication():
    assert triage_message("hút thuốc và uống thuốc huyết áp có sao không").kind == "medication"
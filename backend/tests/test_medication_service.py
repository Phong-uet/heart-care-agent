from app.services.medication_service import normalize_drug_name


def test_case_and_spacing_are_ignored():
    assert normalize_drug_name("  Thuốc   Thử A ") == "thuốc thử a"


def test_different_names_stay_different():
    assert normalize_drug_name("Thuốc A") != normalize_drug_name("Thuốc B")
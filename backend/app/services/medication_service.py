def normalize_drug_name(name: str) -> str:
    """Dùng để phát hiện trùng tên thuốc: bỏ khác biệt hoa thường và khoảng trắng."""
    return " ".join(name.lower().split())
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Literal

TriageKind = Literal["emergency", "urgent_symptoms", "medication", "general"]

# Tất cả cụm từ viết KHÔNG DẤU, chữ thường (văn bản người dùng cũng được chuẩn hóa như vậy).
# Danh sách này là điểm khởi đầu, bác sĩ cố vấn cần rà soát và bổ sung.
EMERGENCY_PHRASES = [
    # tim, ngực
    "dau nguc", "tuc nguc", "nang nguc", "that nguc", "dau tim",
    # hô hấp
    "kho tho", "ngop tho", "tho khong ra hoi",
    # đột quỵ
    "meo mieng", "mieng meo", "bi meo", "te liet", "liet nua nguoi",
    "yeu nua nguoi", "te nua nguoi", "yeu liet", "noi ngong", "noi kho",
    "khong noi duoc", "dot quy",
    # ý thức
    "bat tinh", "hon me", "ngat", "lu lan", "lan lon", "co giat",
]

# Triệu chứng cần bác sĩ đánh giá sớm nhưng chưa chắc phải gọi cấp cứu
URGENT_PHRASES = [
    "dau dau du doi", "dau dau nhieu", "nhin mo", "hoa mat", "chong mat",
    "choang vang", "buon non", "tim dap nhanh", "danh trong nguc", "hoi hop",
]

# Mọi nhắc đến thuốc đều chuyển cho bác sĩ, vì kho tri thức không có nội dung về thuốc
MEDICATION_WORDS = [
    "thuoc", "mg", "lieu", "ke don",
    "amlodipin", "losartan", "perindopril", "bisoprolol", "nifedipin",
    "enalapril", "telmisartan", "valsartan", "irbesartan", "candesartan",
    "lisinopril", "captopril", "metoprolol", "atenolol", "carvedilol",
    "hydrochlorothiazid", "indapamid", "furosemid", "spironolacton",
]

# "hút thuốc lá" không phải câu hỏi về thuốc điều trị
_SMOKING = re.compile(r"\b(hut thuoc|thuoc la|thuoc lao)\b")


def normalize(text: str) -> str:
    text = text.lower().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", text).strip()


def _find(phrases: list[str], text: str) -> list[str]:
    return [p for p in phrases if re.search(rf"\b{re.escape(p)}\b", text)]


@dataclass
class TriageResult:
    kind: TriageKind
    matched: list[str] = field(default_factory=list)


def triage_message(text: str) -> TriageResult:
    """Phân loại tin nhắn. Thứ tự ưu tiên: cấp cứu > triệu chứng cần khám sớm > thuốc > thường."""
    t = normalize(text)

    if found := _find(EMERGENCY_PHRASES, t):
        return TriageResult("emergency", found)
    if found := _find(URGENT_PHRASES, t):
        return TriageResult("urgent_symptoms", found)
    if found := _find(MEDICATION_WORDS, _SMOKING.sub(" ", t)):
        return TriageResult("medication", found)
    return TriageResult("general")
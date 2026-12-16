
from pathlib import Path

from content_classifier import classify_document


file_path = Path(
    "datasets/cleaned_text/CPP_Portal/Tendernotice_1 (9).txt"
)

text = file_path.read_text(
    encoding="utf-8",
    errors="replace"
)

result = classify_document(text)

print("\nDOCUMENT CLASSIFICATION")
print("=======================")

for key, value in result.items():
    print(f"{key}: {value}")

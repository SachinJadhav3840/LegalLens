import cv2
import os
from app.services.ocr_service import OCRService

# Auto-pick the newest uploaded image
uploads_dir = "uploads"
images = sorted(
    [f for f in os.listdir(uploads_dir)
     if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
     and not f.startswith("annotated_")],
    key=lambda f: os.path.getmtime(os.path.join(uploads_dir, f)),
    reverse=True,
)

if not images:
    print("No images found in uploads/")
    raise SystemExit

image_path = os.path.join(uploads_dir, images[0])
print("Testing image:", image_path)

img = cv2.imread(image_path)
if img is None:
    print("Could not read image")
    raise SystemExit

print("Image size:", img.shape)

svc = OCRService()
svc._initialize_engine()
print("OCR engine:", svc.engine)

results = svc.extract_text(image_path)
print(f"\nDetected {len(results)} text blocks:")
for r in results:
    text = r["text"]
    conf = r["confidence"]
    print(f"  [{conf:.2f}] {text}")
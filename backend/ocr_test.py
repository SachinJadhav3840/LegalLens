import cv2
import numpy as np

# 1. Create a large, clear test image
img = np.ones((400, 900, 3), dtype=np.uint8) * 255
font = cv2.FONT_HERSHEY_SIMPLEX
cv2.putText(img, 'MRP 120', (50, 150), font, 3.0, (0,0,0), 6)
cv2.putText(img, 'NET QTY 500g', (50, 300), font, 2.5, (0,0,0), 5)
cv2.imwrite('ocr_test.jpg', img)
print('Created ocr_test.jpg')

# 2. Test OCR directly
print('Loading OCR...')
from app.services.ocr_service import OCRService
svc = OCRService()
svc._initialize_engine()
print('Engine:', svc.engine)
print('OCR object:', type(svc.ocr).__name__ if svc.ocr else 'None')

if svc.ocr is None:
    print('ERROR: OCR object is None')
else:
    print('Running OCR on ocr_test.jpg...')
    results = svc.extract_text('ocr_test.jpg')
    print('Total detected:', len(results))
    for r in results:
        print('  -', r['text'], '| confidence:', r['confidence'])

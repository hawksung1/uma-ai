# Capture / input findings (Korean Kakao client, 2026-12-18)
- Client is portrait ~408x725; runs elevated (launcher manifest requireAdministrator) -> input needs an elevated bridge (tools/bridge.py).
- PrintWindow = black. mss screen grab needs the window in front. **Windows Graphics Capture (windows-capture) works in the background**, frame is 410x757 incl. title bar (vision.client_crop strips it).
- Posting WM_LBUTTON* via PostMessage/SendMessage (+WM_ACTIVATE/SETFOCUS/SETCURSOR) to the UnityWndClass window is ignored: the game reads the real cursor. True background input therefore needs the game in a separate desktop/VM/machine.
- OCR: rapidocr default models lack Korean; use PP-OCRv5 Korean recognizer (HF monkt/paddleocr-onnx) as models/ko_rec.onnx + ko_dict.txt (gitignored, re-download on fresh clone).

import cv2
import sys

def test_camera_backends():
    print("--- เริ่มการทดสอบเชื่อมต่อกล้อง ---")
    
    # 0 คือ Index กล้องปกติ, cv2.CAP_DSHOW คือการบังคับใช้ Driver Windows ตัวเก่าที่เสถียรกว่า
    backends = [
        ("Default", cv2.CAP_ANY),
        ("DirectShow (DSHOW)", cv2.CAP_DSHOW),
        ("MediaFoundation", cv2.CAP_MSMF)
    ]
    
    for name, backend in backends:
        print(f"กำลังลอง Backend: {name} ...")
        cap = cv2.VideoCapture(0 + backend)
        
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                print(f"✅ สำเร็จ! เปิดกล้องได้ผ่าน {name}")
                cap.release()
                return backend # คืนค่า backend ที่ใช้งานได้
            else:
                print(f"⚠️ เปิดได้แต่ถ่ายภาพไม่ได้ผ่าน {name}")
        else:
            print(f"❌ เปิดผ่าน {name} ไม่ได้")
        cap.release()
    
    return None

if __name__ == "__main__":
    result = test_camera_backends()
    if result:
        print(f"\n💡 แนะนำ: ให้แก้โค้ดโดยใช้ Backend ID: {result}")
    else:
        print("\n🚫 ไม่สามารถเปิดกล้องได้ด้วยวิธีใดเลย (อาจติด Permission หรือ Driver มีปัญหา)")
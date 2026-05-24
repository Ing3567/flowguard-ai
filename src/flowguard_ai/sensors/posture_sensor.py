"""
📷 Posture Sensor - ตรวจจับท่าทางนั่งด้วย MediaPipe
"""

import time
import threading
import numpy as np
from dataclasses import dataclass
from typing import Optional, Tuple

try:
    import cv2
    import mediapipe as mp
    
    # ใช้วิธี Import แบบตรงตัว (Direct Import) แทนการผ่านตัวแปรกลางที่มักจะมีปัญหา
    from mediapipe.python.solutions import pose as mp_pose
    from mediapipe.python.solutions import drawing_utils as mp_drawing
    
    VISION_AVAILABLE = True
    print("[PostureSensor] ✅ โหลด MediaPipe สำเร็จ")
except ImportError as e:
    print(f"❌ โหลด Library พัง! Error คือ: {e}")
    VISION_AVAILABLE = False


@dataclass
class PostureData:
    is_slouching: bool
    slouch_angle: float
    consecutive_slouch_minutes: float
    shoulder_alignment: str
    face_detected: bool
    confidence: float


class PostureSensor:

    def __init__(
        self,
        camera_index: int = 0,
        slouch_threshold: float = 25.0,
    ):
        self.camera_index = camera_index
        self.slouch_threshold = slouch_threshold
        self._slouch_start: Optional[float] = None
        self._last_data: Optional[PostureData] = None
        self._lock = threading.Lock()
        self._cap = cv2.VideoCapture(self.camera_index + cv2.CAP_DSHOW) # บังคับใช้ DirectShow (Driver มาตรฐาน Windows)
        self._pose = None
        self._running = False

        if not self._cap.isOpened():
            self._cap = cv2.VideoCapture(self.camera_index)

        if not VISION_AVAILABLE:
            print("[PostureSensor] ⚠️ opencv/mediapipe ไม่พร้อม ใช้โหมดจำลอง")

    def start(self):
        if not VISION_AVAILABLE:
            return

        self._cap = cv2.VideoCapture(self.camera_index)
        if not self._cap.isOpened():
            print(f"[PostureSensor] ⚠️ เปิดกล้อง {self.camera_index} ไม่ได้")
            self._cap = None
            return

        # ✅ จุดที่ 1: แก้จาก mp.solutions.pose.Pose เป็น mp_pose.Pose
        self._pose = mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5,
        )
        self._running = True
        print("[PostureSensor] ✅ เริ่มทำงาน")

    def stop(self):
        self._running = False
        if self._cap:
            self._cap.release()
        if self._pose:
            self._pose.close()
        print("[PostureSensor] 🔴 หยุดทำงาน")

    def _calc_angle(self, landmarks) -> Tuple[float, str]:
        """คำนวณมุมเอียงศีรษะเทียบกับไหล่"""
        # ✅ จุดที่ 2: แก้จาก mp.solutions.pose.PoseLandmark เป็น mp_pose.PoseLandmark
        PL = mp_pose.PoseLandmark

        ls = landmarks[PL.LEFT_SHOULDER]
        rs = landmarks[PL.RIGHT_SHOULDER]
        le = landmarks[PL.LEFT_EAR]
        re = landmarks[PL.RIGHT_EAR]

        mid_sh_x = (ls.x + rs.x) / 2
        mid_sh_y = (ls.y + rs.y) / 2
        mid_ear_x = (le.x + re.x) / 2
        mid_ear_y = (le.y + re.y) / 2

        dx = mid_ear_x - mid_sh_x
        dy = mid_ear_y - mid_sh_y

        angle = np.degrees(np.arctan2(abs(dx), abs(dy)))

        diff = abs(ls.y - rs.y)
        if diff < 0.02:
            align = "balanced"
        elif ls.y > rs.y:
            align = "left_lean"
        else:
            align = "right_lean"

        return angle, align

    def read(self) -> PostureData:
        """อ่านค่า 1 ครั้ง"""
        if not VISION_AVAILABLE or not self._cap or not self._cap.isOpened():
            data = PostureData(
                is_slouching=False,
                slouch_angle=0.0,
                consecutive_slouch_minutes=0.0,
                shoulder_alignment="unknown",
                face_detected=False,
                confidence=0.0,
            )
            with self._lock:
                self._last_data = data
            return data

        ret, frame = self._cap.read()
        now = time.time()

        if not ret:
            return self._last_data or PostureData(
                False, 0, 0, "unknown", False, 0
            )

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self._pose.process(rgb)

        if not results.pose_landmarks:
            self._slouch_start = None
            data = PostureData(
                is_slouching=False,
                slouch_angle=0.0,
                consecutive_slouch_minutes=0.0,
                shoulder_alignment="unknown",
                face_detected=False,
                confidence=0.0,
            )
        else:
            lm = results.pose_landmarks.landmark
            angle, align = self._calc_angle(lm)

            # ✅ จุดที่ 3: แก้จาก mp.solutions.pose.PoseLandmark เป็น mp_pose.PoseLandmark
            PL = mp_pose.PoseLandmark
            conf = np.mean([
                lm[PL.LEFT_SHOULDER].visibility,
                lm[PL.RIGHT_SHOULDER].visibility,
                lm[PL.LEFT_EAR].visibility,
                lm[PL.RIGHT_EAR].visibility,
            ])

            is_slouch = angle > self.slouch_threshold

            if is_slouch:
                if self._slouch_start is None:
                    self._slouch_start = now
                mins = (now - self._slouch_start) / 60
            else:
                self._slouch_start = None
                mins = 0.0

            data = PostureData(
                is_slouching=is_slouch,
                slouch_angle=round(angle, 2),
                consecutive_slouch_minutes=round(mins, 2),
                shoulder_alignment=align,
                face_detected=True,
                confidence=round(conf, 3),
            )

        with self._lock:
            self._last_data = data
        return data

    @property
    def last(self) -> Optional[PostureData]:
        with self._lock:
            return self._last_data
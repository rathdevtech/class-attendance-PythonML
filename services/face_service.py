from __future__ import annotations

import json
import logging
import math
import shutil
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from models.entities import FaceMatchResult
from utils.paths import FACE_IMAGES_DIR, ensure_directories

LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class DetectedFace:
    bbox: tuple[int, int, int, int]
    confidence: float
    embedding: np.ndarray | None
    crop: np.ndarray
    quality_score: float


class FaceRecognitionService:
    def __init__(self, confidence_threshold: float = 0.72) -> None:
        self.confidence_threshold = confidence_threshold
        self.mode = "opencv"
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self._insight_app = None
        self._try_initialize_insightface()

    def _try_initialize_insightface(self) -> None:
        try:
            from insightface.app import FaceAnalysis  # type: ignore

            self._insight_app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
            self._insight_app.prepare(ctx_id=-1, det_size=(640, 640))
            self.mode = "insightface"
        except Exception as exc:
            LOGGER.info("InsightFace unavailable, using OpenCV fallback engine: %s", exc)
            self._insight_app = None
            self.mode = "opencv"

    @property
    def embedding_dimension(self) -> int:
        return 512 if self.mode == "insightface" else 1056

    def update_threshold(self, value: float) -> None:
        self.confidence_threshold = value

    def detect_faces(self, frame: np.ndarray) -> list[DetectedFace]:
        if self._insight_app is not None:
            return self._detect_with_insightface(frame)
        return self._detect_with_opencv(frame)

    def _detect_with_insightface(self, frame: np.ndarray) -> list[DetectedFace]:
        faces = self._insight_app.get(frame)
        detected: list[DetectedFace] = []
        for face in faces:
            x1, y1, x2, y2 = [max(0, int(value)) for value in face.bbox]
            crop = frame[y1:y2, x1:x2].copy()
            if crop.size == 0:
                continue
            quality = self._image_quality_score(crop)
            detected.append(
                DetectedFace(
                    bbox=(x1, y1, x2 - x1, y2 - y1),
                    confidence=float(face.det_score),
                    embedding=np.asarray(face.normed_embedding, dtype=np.float32),
                    crop=crop,
                    quality_score=quality,
                )
            )
        return detected

    def _detect_with_opencv(self, frame: np.ndarray) -> list[DetectedFace]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(80, 80))
        detected: list[DetectedFace] = []
        for x, y, w, h in faces:
            crop = frame[y : y + h, x : x + w].copy()
            if crop.size == 0:
                continue
            embedding = self._fallback_embedding(crop)
            quality = self._image_quality_score(crop)
            detected.append(
                DetectedFace(
                    bbox=(int(x), int(y), int(w), int(h)),
                    confidence=0.85,
                    embedding=embedding,
                    crop=crop,
                    quality_score=quality,
                )
            )
        return detected

    def _fallback_embedding(self, face_crop: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
        normalized = cv2.equalizeHist(gray)
        resized = cv2.resize(normalized, (32, 32), interpolation=cv2.INTER_AREA)
        hist = cv2.calcHist([normalized], [0], None, [32], [0, 256]).flatten()
        vector = np.concatenate([resized.flatten().astype(np.float32), hist.astype(np.float32)])
        norm = np.linalg.norm(vector)
        return vector / norm if norm else vector

    def _image_quality_score(self, face_crop: np.ndarray) -> float:
        gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
        sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
        brightness = float(np.mean(gray))
        size_factor = math.sqrt(face_crop.shape[0] * face_crop.shape[1]) / 100.0
        return round(float(min(1.0, (sharpness / 250.0) * 0.5 + (brightness / 255.0) * 0.3 + size_factor * 0.2)), 3)

    def validate_registration_image(self, image: np.ndarray) -> tuple[bool, str, DetectedFace | None]:
        faces = self.detect_faces(image)
        if not faces:
            return False, "No face detected in the image.", None
        if len(faces) > 1:
            faces = sorted(faces, key=lambda item: item.bbox[2] * item.bbox[3], reverse=True)

        best_face = faces[0]
        if best_face.bbox[2] < 80 or best_face.bbox[3] < 80:
            return False, "Detected face is too small. Move closer to the camera.", None
        if best_face.quality_score < 0.35:
            return False, "Image quality is too low. Try better lighting or a sharper photo.", None
        if best_face.embedding is None:
            return False, "Could not build a face embedding for this image.", None
        return True, "Face image accepted.", best_face

    def find_best_match(
        self,
        embedding: np.ndarray | None,
        registered_profiles: list[dict[str, object]],
    ) -> FaceMatchResult:
        if embedding is None or not registered_profiles:
            return FaceMatchResult(None, 0.0, "Unknown", "")

        best_score = -1.0
        best_profile: dict[str, object] | None = None
        for profile in registered_profiles:
            sample_embeddings = [
                np.asarray(sample_embedding, dtype=np.float32)
                for sample_embedding in profile.get("sample_embeddings", [])
                if len(sample_embedding) == len(embedding)
            ]
            if not sample_embeddings:
                continue

            sample_scores = [self._cosine_similarity(embedding, known) for known in sample_embeddings]
            best_sample_score = max(sample_scores)
            prototype_embedding = np.asarray(profile["prototype_embedding"], dtype=np.float32)
            
            if len(prototype_embedding) == len(embedding):
                prototype_score = self._cosine_similarity(embedding, prototype_embedding)
                # Blend the strongest uploaded sample with the student reference centroid.
                score = max(best_sample_score, (best_sample_score * 0.7) + (prototype_score * 0.3))
            else:
                score = best_sample_score
                
            if score > best_score:
                best_score = score
                best_profile = profile

        if best_profile is None or best_score < self.confidence_threshold:
            closest_name = str(best_profile["student_name"]) if best_profile else "None"
            return FaceMatchResult(
                student_db_id=None,
                score=max(best_score, 0.0),
                student_name=f"Unknown (closest: {closest_name})",
                student_code="",
            )

        return FaceMatchResult(
            student_db_id=int(best_profile["student_db_id"]),
            score=float(best_score),
            student_name=str(best_profile["student_name"]),
            student_code=str(best_profile["student_code"]),
        )

    def has_duplicate_face(
        self,
        embedding: np.ndarray,
        registered_embeddings: list[dict[str, object]],
        duplicate_threshold: float = 0.90,
    ) -> bool:
        for record in registered_embeddings:
            known = np.asarray(record["embedding"], dtype=np.float32)
            if len(known) != len(embedding):
                continue
            if self._cosine_similarity(embedding, known) >= duplicate_threshold:
                return True
        return False

    def save_face_crop(self, source_image_path: str, face_crop: np.ndarray) -> str:
        ensure_directories()
        source_name = Path(source_image_path).stem or "face"
        target_path = FACE_IMAGES_DIR / f"{source_name}_{len(list(FACE_IMAGES_DIR.glob('*'))):05d}.jpg"
        cv2.imwrite(str(target_path), face_crop)
        return str(target_path)

    def save_face_capture(self, face_crop: np.ndarray, label_prefix: str) -> str:
        ensure_directories()
        target_path = FACE_IMAGES_DIR / f"{label_prefix}_{len(list(FACE_IMAGES_DIR.glob('*'))):05d}.jpg"
        cv2.imwrite(str(target_path), face_crop)
        return str(target_path)

    def prepare_face_samples(
        self,
        image_paths: list[str],
        registered_embeddings: list[dict[str, object]],
    ) -> tuple[list[dict[str, object]], list[str]]:
        samples: list[dict[str, object]] = []
        errors: list[str] = []
        comparison_embeddings = list(registered_embeddings)

        for image_path in image_paths:
            image = cv2.imread(image_path)
            if image is None:
                errors.append(f"Could not open image: {image_path}")
                continue

            valid, message, face = self.validate_registration_image(image)
            if not valid or face is None or face.embedding is None:
                errors.append(f"{Path(image_path).name}: {message}")
                continue
            if self.has_duplicate_face(face.embedding, comparison_embeddings):
                errors.append(f"{Path(image_path).name}: duplicate face detected.")
                continue

            stored_path = self.save_face_crop(image_path, face.crop)
            sample = {
                "image_path": stored_path,
                "embedding": face.embedding.tolist(),
                "quality_score": face.quality_score,
            }
            samples.append(sample)
            comparison_embeddings.append({"embedding": sample["embedding"]})
        return samples, errors

    def capture_faces_from_camera(
        self,
        camera_index: int,
        target_count: int = 5,
    ) -> tuple[list[dict[str, object]], str | None]:
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            return [], "Could not open the selected webcam."

        captured_samples: list[dict[str, object]] = []
        window_name = "Capture Face Images"
        try:
            while len(captured_samples) < target_count:
                ok, frame = cap.read()
                if not ok:
                    return [], "Failed to read frames from the webcam."

                faces = self.detect_faces(frame)
                preview = frame.copy()
                if faces:
                    largest = max(faces, key=lambda item: item.bbox[2] * item.bbox[3])
                    x, y, w, h = largest.bbox
                    cv2.rectangle(preview, (x, y), (x + w, y + h), (0, 180, 255), 2)
                    cv2.putText(
                        preview,
                        f"Faces captured: {len(captured_samples)}/{target_count}  Press C",
                        (20, 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.75,
                        (255, 255, 255),
                        2,
                    )
                else:
                    cv2.putText(
                        preview,
                        "No face detected. Press Esc to cancel.",
                        (20, 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.75,
                        (255, 255, 255),
                        2,
                    )

                cv2.imshow(window_name, preview)
                key = cv2.waitKey(1) & 0xFF
                if key == 27:
                    return [], "Capture cancelled."
                if key == ord("c") and faces:
                    largest = max(faces, key=lambda item: item.bbox[2] * item.bbox[3])
                    if largest.embedding is None:
                        continue
                    stored_path = self.save_face_capture(largest.crop, "capture")
                    captured_samples.append(
                        {
                            "image_path": stored_path,
                            "embedding": largest.embedding.tolist(),
                            "quality_score": largest.quality_score,
                        }
                    )
            return captured_samples, None
        finally:
            cap.release()
            cv2.destroyWindow(window_name)

    def _cosine_similarity(self, vector_a: np.ndarray, vector_b: np.ndarray) -> float:
        denom = float(np.linalg.norm(vector_a) * np.linalg.norm(vector_b))
        if denom == 0:
            return 0.0
        return float(np.dot(vector_a, vector_b) / denom)

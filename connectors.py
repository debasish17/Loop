import math
import random
from abc import ABC, abstractmethod
from typing import Dict, Any


class PlatformConnector(ABC):
    platform: str

    @abstractmethod
    def connect(self, handle: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    def upload(self, video_url: str, duration_sec: int, aspect_ratio: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    def publish(self, caption: str, hashtags: list, scheduled_for: str = "") -> Dict[str, Any]:
        pass

    @abstractmethod
    def fetch_metrics(
        self,
        platform_post_id: str,
        minutes_since_publish: float,
        hook_score: float,
        publish_hour: int,
        duration_sec: int,
    ) -> Dict[str, Any]:
        pass


class MockPlatformConnector(PlatformConnector):
    def __init__(self, platform: str, base_multiplier: float, max_duration_sec: int):
        self.platform = platform
        self.base_multiplier = base_multiplier
        self.max_duration_sec = max_duration_sec

    def connect(self, handle: str) -> Dict[str, Any]:
        return {"connected": True, "platform": self.platform, "handle": handle}

    def upload(self, video_url: str, duration_sec: int, aspect_ratio: str) -> Dict[str, Any]:
        if duration_sec > self.max_duration_sec:
            return {
                "ok": False,
                "status": "needs_action",
                "reason": f"Video is {duration_sec}s, exceeding {self.platform} limit of {self.max_duration_sec}s.",
            }
        return {"ok": True, "status": "processing", "asset_id": f"asset_{self.platform}_{abs(hash(video_url)) % 10000}"}

    def publish(self, caption: str, hashtags: list, scheduled_for: str = "") -> Dict[str, Any]:
        status = "scheduled" if scheduled_for else "published"
        return {
            "ok": True,
            "status": status,
            "platform_post_id": f"{self.platform}_{abs(hash(caption)) % 100000}",
            "reason": "Scheduled for later" if scheduled_for else "Published successfully",
        }

    def fetch_metrics(
        self,
        platform_post_id: str,
        minutes_since_publish: float,
        hook_score: float,
        publish_hour: int,
        duration_sec: int,
    ) -> Dict[str, Any]:
        # Rises fast for 30-60 minutes, then decays toward 24h asymptote
        t = max(0.2, minutes_since_publish)
        # Prime posting hours (8-11, 17-20) boost velocity
        time_boost = 1.25 if (8 <= publish_hour <= 11 or 17 <= publish_hour <= 20) else 0.92
        hook_boost = 0.5 + (hook_score * 1.4)
        ceiling = 1800 * self.base_multiplier * time_boost * hook_boost

        # Fast-rise logistic-like curve: reaches ~50% by 45 min, ~95% by 24h (1440m)
        progress = 1.0 - math.exp(-t / 45.0) * 0.65 - math.exp(-t / 420.0) * 0.35
        rng = random.Random(f"{platform_post_id}_{int(t * 10)}")
        jitter = rng.uniform(0.96, 1.04)

        views = max(12, int(ceiling * progress * jitter))
        eng_rate = 0.045 + (hook_score * 0.03)
        likes = max(1, int(views * eng_rate * 0.65))
        comments = max(0, int(views * eng_rate * 0.12))
        saves = max(0, int(views * eng_rate * 0.15))
        shares = max(0, int(views * eng_rate * 0.08))
        watch_ratio = min(0.88, 0.35 + hook_score * 0.42)
        watch_time_sec = round(views * duration_sec * watch_ratio, 1)
        followers_gained = max(0, int(views * 0.003))

        return {
            "views": views,
            "likes": likes,
            "comments": comments,
            "saves": saves,
            "shares": shares,
            "watch_time_sec": watch_time_sec,
            "followers_gained": followers_gained,
        }


CONNECTORS: Dict[str, PlatformConnector] = {
    "instagram": MockPlatformConnector("instagram", base_multiplier=1.0, max_duration_sec=90),
    "youtube": MockPlatformConnector("youtube", base_multiplier=0.9, max_duration_sec=60),
    "tiktok": MockPlatformConnector("tiktok", base_multiplier=1.25, max_duration_sec=180),
    "linkedin": MockPlatformConnector("linkedin", base_multiplier=0.55, max_duration_sec=600),
}


def get_connector(platform: str) -> PlatformConnector:
    return CONNECTORS[platform]

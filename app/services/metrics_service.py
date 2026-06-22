import json
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
METRICS_FILE = DATA_DIR / "metrics.json"


class MetricsService:
    def __init__(self):
        self._total_requests: int = 0
        self._by_category: dict[str, int] = {}
        self._by_sentiment: dict[str, int] = {}
        self._load()

    def _load(self):
        if METRICS_FILE.exists():
            try:
                data = json.loads(METRICS_FILE.read_text())
                self._total_requests = data.get("total_requests", 0)
                self._by_category = data.get("by_category", {})
                self._by_sentiment = data.get("by_sentiment", {})
            except (json.JSONDecodeError, OSError):
                pass

    def save(self):
        METRICS_FILE.parent.mkdir(exist_ok=True)
        data = {
            "total_requests": self._total_requests,
            "by_category": self._by_category,
            "by_sentiment": self._by_sentiment,
            "updated_at": datetime.utcnow().isoformat(),
        }
        METRICS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2))

    def record(self, sentiment: str, category: str):
        self._total_requests += 1
        self._by_category[category] = self._by_category.get(category, 0) + 1
        self._by_sentiment[sentiment] = self._by_sentiment.get(sentiment, 0) + 1

    @property
    def stats(self) -> dict:
        return {
            "total_requests": self._total_requests,
            "by_category": dict(self._by_category),
            "by_sentiment": dict(self._by_sentiment),
        }


metrics_service = MetricsService()

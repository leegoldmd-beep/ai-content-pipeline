"""Metadata generation engine for YouTube Shorts and TikTok."""
import re
import json
from typing import List, Optional
from datetime import datetime


# Industry-relevant base tags
BASE_TAGS = {
    "dry_ice": [
        "dry ice blasting", "dry ice cleaning", "CO2 blasting",
        "industrial cleaning", "surface preparation", "non-abrasive cleaning"
    ],
    "industrial": [
        "industrial services", "commercial cleaning", "facility maintenance",
        "equipment cleaning", "plant maintenance"
    ],
    "diesel": [
        "diesel mechanic", "diesel repair", "heavy equipment",
        "fleet maintenance", "truck repair"
    ],
    "business": [
        "small business", "entrepreneur", "blue collar business",
        "service business", "scaling business"
    ]
}

# Hashtag sets per niche
HASHTAG_SETS = {
    "dry_ice": "#dryiceblasting #industrialcleaning #dryice #co2blasting #surfaceprep",
    "industrial": "#industrialservices #facilitymaintenance #commercialcleaning",
    "diesel": "#dieselmechanic #dieselrepair #heavyequipment #trucklife",
    "business": "#entrepreneur #smallbusiness #bluecollar #hustle #scaling",
    "general": "#shorts #viral #trending"
}


class MetadataEngine:
    """Generates platform-optimized metadata from script content."""

    def __init__(self):
        self.base_tags = BASE_TAGS
        self.hashtag_sets = HASHTAG_SETS

    def extract_keywords(self, text: str, top_n: int = 10) -> List[str]:
        """Extract relevant keywords from script text."""
        # Strip common filler words
        stop_words = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "have", "has", "had", "do", "does", "did", "will", "would",
            "could", "should", "may", "might", "can", "shall", "to",
            "of", "in", "for", "on", "with", "at", "by", "from", "it",
            "this", "that", "these", "those", "i", "you", "he", "she",
            "we", "they", "my", "your", "his", "her", "its", "our",
            "their", "and", "or", "but", "so", "if", "than", "then",
            "not", "no", "just", "about", "up", "out", "what", "when",
            "where", "how", "why", "who", "all", "each", "every",
            "here", "there", "now", "also", "very", "really", "like",
            "don't", "doesn't", "didn", "won't", "can't", "heres",
            "here's", "that's", "it's", "what's", "let's", "nobody",
            "tells", "going", "get", "got", "into", "over", "even"
        }

        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        word_freq = {}
        for w in words:
            if w not in stop_words:
                word_freq[w] = word_freq.get(w, 0) + 1

        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [w for w, _ in sorted_words[:top_n]]

    def detect_niche(self, text: str, tags_seed: Optional[List[str]] = None) -> List[str]:
        """Detect which niche(s) the content belongs to."""
        text_lower = text.lower()
        seed_text = " ".join(tags_seed or []).lower()
        combined = f"{text_lower} {seed_text}"

        niches = []
        niche_signals = {
            "dry_ice": ["dry ice", "co2 blast", "blasting", "sublim"],
            "industrial": ["industrial", "facility", "plant", "commercial clean"],
            "diesel": ["diesel", "truck", "fleet", "engine", "mechanic"],
            "business": ["business", "revenue", "scale", "client", "contract"]
        }

        for niche, signals in niche_signals.items():
            if any(sig in combined for sig in signals):
                niches.append(niche)

        return niches or ["general"]

    def generate_tags(
        self, text: str, tags_seed: Optional[List[str]] = None, max_tags: int = 20
    ) -> List[str]:
        """Generate a combined tag list from seed + extracted + niche base tags."""
        tags = list(tags_seed or [])
        niches = self.detect_niche(text, tags_seed)

        # Add niche base tags
        for niche in niches:
            tags.extend(self.base_tags.get(niche, []))

        # Add extracted keywords
        keywords = self.extract_keywords(text, top_n=8)
        tags.extend(keywords)

        # Deduplicate, preserve order
        seen = set()
        unique_tags = []
        for t in tags:
            t_lower = t.lower().strip()
            if t_lower and t_lower not in seen:
                seen.add(t_lower)
                unique_tags.append(t_lower)

        return unique_tags[:max_tags]

    def generate_description_youtube(
        self, title_hint: str, script: str, tags: List[str]
    ) -> str:
        """Generate YouTube Shorts description."""
        # First 2 sentences of script as hook
        sentences = re.split(r'[.!?]+', script.strip())
        hook = ". ".join(s.strip() for s in sentences[:2] if s.strip())
        if hook and not hook.endswith('.'):
            hook += "."

        tag_line = " ".join(f"#{t.replace(' ', '')}" for t in tags[:8])

        description = f"""{hook}

🔥 {title_hint}

{tag_line}

---
Content Factory — Industrial cleaning, dry ice blasting, and real-world business systems.

👉 Follow for more breakdowns on industrial services and scaling blue-collar businesses.
"""
        return description.strip()

    def generate_caption_tiktok(
        self, title_hint: str, script: str, tags: List[str]
    ) -> str:
        """Generate TikTok caption (max ~2200 chars)."""
        sentences = re.split(r'[.!?]+', script.strip())
        hook = sentences[0].strip() if sentences else title_hint

        niches = self.detect_niche(script, tags)
        hashtags = []
        for niche in niches:
            hashtags.append(self.hashtag_sets.get(niche, ""))
        hashtags.append(self.hashtag_sets["general"])
        hashtag_str = " ".join(hashtags).strip()

        caption = f"{hook} 🔥 {hashtag_str}"
        return caption[:2200]

    def generate_metadata(
        self,
        title_hint: str,
        script: str,
        tags_seed: Optional[List[str]] = None,
        platforms: Optional[List[str]] = None,
    ) -> dict:
        """
        Generate complete metadata package for all target platforms.

        Returns:
            {
                "tags": [...],
                "niches": [...],
                "youtube": { ... },
                "tiktok": { ... }
            }
        """
        platforms = platforms or ["youtube_shorts", "tiktok"]
        tags = self.generate_tags(script, tags_seed)
        niches = self.detect_niche(script, tags_seed)

        metadata = {
            "generated_at": datetime.utcnow().isoformat(),
            "tags": tags,
            "niches": niches,
        }

        if "youtube_shorts" in platforms:
            yt_title = title_hint.strip()
            if not yt_title.startswith("#") and "#Shorts" not in yt_title:
                yt_title += " #Shorts"
            if len(yt_title) > 100:
                yt_title = yt_title[:97] + "..."

            metadata["youtube"] = {
                "title": yt_title,
                "description": self.generate_description_youtube(title_hint, script, tags),
                "tags": tags[:15],  # YouTube limit ~500 chars total
                "categoryId": "28",  # Science & Technology
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": False,
                "defaultLanguage": "en"
            }

        if "tiktok" in platforms:
            metadata["tiktok"] = {
                "title": self.generate_caption_tiktok(title_hint, script, tags),
                "privacy_level": "PUBLIC_TO_EVERYONE",
                "disable_duet": False,
                "disable_comment": False,
                "disable_stitch": False,
                "video_cover_timestamp_ms": 1000
            }

        return metadata

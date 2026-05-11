"""AI-powered SEO suggestions and analysis."""
from typing import Dict, List
from app.utils.helpers import generate_excerpt, truncate_text


class SEOService:
    """Analyze content and generate SEO improvement suggestions."""

    @staticmethod
    def analyze_post(title: str, content: str, meta_description: str = "", keywords: str = "") -> Dict:
        """
        Analyze a blog post for SEO quality and return a score with suggestions.
        """
        score = 0
        suggestions = []

        # Title analysis (max 60 chars for SERP)
        title_len = len(title)
        if 30 <= title_len <= 60:
            score += 20
        elif title_len > 0:
            score += 10
            if title_len > 60:
                suggestions.append("Title is too long for search results. Keep it under 60 characters.")
            elif title_len < 30:
                suggestions.append("Title is too short. Aim for 30-60 characters for best visibility.")

        # Content length
        word_count = len(content.split()) if content else 0
        if word_count >= 1500:
            score += 25
        elif word_count >= 800:
            score += 15
            suggestions.append("Consider adding more content. Posts over 1,500 words tend to rank better.")
        elif word_count >= 300:
            score += 8
            suggestions.append("Your post is quite short. Aim for at least 800 words for better SEO.")
        else:
            suggestions.append("Content is very thin. Search engines prefer comprehensive content (800+ words).")

        # Meta description
        if meta_description:
            if 120 <= len(meta_description) <= 160:
                score += 20
            elif len(meta_description) > 160:
                score += 10
                suggestions.append("Meta description is too long. Keep it between 120-160 characters.")
            else:
                score += 10
                suggestions.append("Meta description is short. Aim for 120-160 characters.")
        else:
            suggestions.append("Add a meta description. It's critical for click-through rates from search results.")

        # Keywords
        if keywords:
            score += 15
            keyword_list = [k.strip().lower() for k in keywords.split(",")]
            for kw in keyword_list:
                if kw in content.lower():
                    score += 2
                else:
                    suggestions.append(f"Keyword '{kw}' not found in content. Make sure to include it naturally.")
        else:
            suggestions.append("Add focus keywords to help search engines understand your content's topic.")

        # Heading structure
        if content:
            h2_count = content.lower().count("<h2") + content.lower().count("## ")
            if h2_count >= 2:
                score += 10
            elif h2_count == 0:
                suggestions.append("Add subheadings (H2, H3) to break up your content for readability and SEO.")

        # Image alt text suggestion
        if content and "<img" in content and 'alt="' not in content:
            suggestions.append("Add alt text to your images. This helps with accessibility and image SEO.")

        # Internal linking suggestion
        if word_count > 500 and content.count("<a") < 2:
            suggestions.append("Consider adding internal links to other posts on your blog.")

        score = min(score, 100)
        grade = "A" if score >= 80 else "B" if score >= 60 else "C" if score >= 40 else "D"

        return {
            "score": score,
            "grade": grade,
            "word_count": word_count,
            "title_length": title_len,
            "suggestions": suggestions,
        }

    @staticmethod
    def auto_generate_meta_description(content: str, max_length: int = 160) -> str:
        """Auto-generate a meta description from content."""
        excerpt = generate_excerpt(content, max_length)
        return excerpt

    @staticmethod
    def suggest_keywords(title: str, content: str) -> List[str]:
        """Simple keyword suggestion based on frequency analysis."""
        from collections import Counter
        import re

        # Combine title and content
        text = f"{title} {content}".lower()
        # Remove common stop words
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
            "of", "with", "by", "from", "is", "it", "that", "this", "was", "are",
            "be", "have", "has", "had", "not", "they", "you", "we", "can", "will",
            "would", "could", "should", "may", "might", "shall", "do", "does", "did",
        }
        words = re.findall(r"\b[a-z]{3,}\b", text)
        filtered = [w for w in words if w not in stop_words]
        most_common = Counter(filtered).most_common(10)
        return [word for word, count in most_common if count >= 2]
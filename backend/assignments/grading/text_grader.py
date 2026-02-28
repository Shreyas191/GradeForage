"""
Text-based grading engine for .txt and .pdf assignments.

Compares a student's text submission against the reference file using
three complementary metrics:

1. TF-IDF Cosine Similarity (weight: 50%)
   - Converts both texts into TF-IDF vectors and measures the cosine
     of the angle between them. Captures semantic/topical similarity.

2. Levenshtein Distance Similarity (weight: 30%)
   - Measures character-level edit distance between the two texts,
     normalized to a 0-1 ratio. Captures structural fidelity.

3. Keyword Coverage (weight: 20%)
   - Extracts important keywords from the reference text (using TF-IDF
     feature names) and checks how many appear in the student text.
     Ensures key concepts are covered.

The weighted combination produces a final similarity score (0-100),
which is converted to a letter grade and checked against the plagiarism
threshold (>95% triggers a flag).
"""
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from rapidfuzz.distance import Levenshtein
# rapidfuzz is a drop-in replacement for python-Levenshtein with better compatibility
levenshtein_ratio = lambda a, b: Levenshtein.normalized_similarity(a, b)
from django.conf import settings
from .utils import extract_text_from_file, compute_letter_grade


def grade_text_submission(student_file_path: str, reference_file_path: str) -> dict:
    """
    Grade a text-based submission by comparing it against the reference file.

    Args:
        student_file_path: Absolute path to the student's uploaded file.
        reference_file_path: Absolute path to the reference/answer file.

    Returns:
        dict with keys: similarity_score, plagiarism_flag, final_grade,
        letter_grade, feedback (detailed breakdown).
    """
    # Extract text content from both files
    student_text = extract_text_from_file(student_file_path)
    reference_text = extract_text_from_file(reference_file_path)

    # Handle edge cases
    if not student_text.strip():
        return _empty_submission_result("Student submission is empty.")
    if not reference_text.strip():
        return _empty_submission_result("Reference file is empty or unreadable.")

    # --- Metric 1: TF-IDF Cosine Similarity (50% weight) ---
    tfidf_score = _compute_tfidf_similarity(student_text, reference_text)

    # --- Metric 2: Levenshtein Distance Similarity (30% weight) ---
    # We truncate to first 5000 chars for performance on large documents
    lev_score = levenshtein_ratio(
        student_text[:5000],
        reference_text[:5000]
    )

    # --- Metric 3: Keyword Coverage (20% weight) ---
    keyword_result = _compute_keyword_coverage(student_text, reference_text)
    keyword_score = keyword_result['coverage_ratio']

    # --- Weighted Final Score ---
    final_score = (
        tfidf_score * 0.50 +
        lev_score * 0.30 +
        keyword_score * 0.20
    ) * 100  # Convert to percentage

    # Clamp to 0-100 range
    final_score = max(0.0, min(100.0, round(final_score, 2)))

    # Determine letter grade and plagiarism flag
    config = settings.GRADING
    letter_grade = compute_letter_grade(final_score)
    plagiarism_flag = final_score >= config['PLAGIARISM_THRESHOLD']

    return {
        'similarity_score': round(final_score, 2),
        'plagiarism_flag': plagiarism_flag,
        'final_grade': round(final_score, 2),
        'letter_grade': letter_grade,
        'test_case_score': 0.0,      # Not applicable for text
        'structural_score': 0.0,     # Not applicable for text
        'feedback': {
            'type': 'text_analysis',
            'tfidf_cosine_similarity': round(tfidf_score * 100, 2),
            'levenshtein_similarity': round(lev_score * 100, 2),
            'keyword_coverage': round(keyword_score * 100, 2),
            'missing_keywords': keyword_result['missing_keywords'][:20],  # Limit for readability
            'total_reference_keywords': keyword_result['total_keywords'],
            'matched_keywords': keyword_result['matched_count'],
            'plagiarism_warning': (
                'HIGH SIMILARITY DETECTED: This submission closely matches '
                'the reference file and has been flagged for review.'
                if plagiarism_flag else None
            ),
            'grade_explanation': (
                f"Final score: {final_score}% = "
                f"TF-IDF({round(tfidf_score * 100, 1)}%) × 50% + "
                f"Levenshtein({round(lev_score * 100, 1)}%) × 30% + "
                f"Keywords({round(keyword_score * 100, 1)}%) × 20%"
            ),
        },
    }


def _compute_tfidf_similarity(text_a: str, text_b: str) -> float:
    """
    Compute TF-IDF cosine similarity between two text documents.
    Returns a float between 0.0 (completely different) and 1.0 (identical).
    """
    try:
        vectorizer = TfidfVectorizer(
            stop_words='english',
            max_features=10000,
            ngram_range=(1, 2)  # Unigrams and bigrams for better accuracy
        )
        tfidf_matrix = vectorizer.fit_transform([text_a, text_b])
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return float(similarity)
    except ValueError:
        # If both texts are empty or only contain stop words
        return 0.0


def _compute_keyword_coverage(student_text: str, reference_text: str) -> dict:
    """
    Extract important keywords from the reference text and check how many
    appear in the student's submission. Returns coverage ratio and details.
    """
    # Use TF-IDF to identify important keywords in the reference
    try:
        vectorizer = TfidfVectorizer(
            stop_words='english',
            max_features=50,  # Top 50 keywords
            ngram_range=(1, 1)
        )
        vectorizer.fit_transform([reference_text])
        keywords = set(vectorizer.get_feature_names_out())
    except ValueError:
        return {'coverage_ratio': 0.0, 'missing_keywords': [], 'total_keywords': 0, 'matched_count': 0}

    if not keywords:
        return {'coverage_ratio': 1.0, 'missing_keywords': [], 'total_keywords': 0, 'matched_count': 0}

    # Normalize student text for matching
    student_lower = student_text.lower()
    student_words = set(re.findall(r'\b\w+\b', student_lower))

    # Check which reference keywords appear in student text
    matched = keywords.intersection(student_words)
    missing = sorted(keywords - student_words)

    coverage = len(matched) / len(keywords) if keywords else 0.0

    return {
        'coverage_ratio': coverage,
        'missing_keywords': list(missing),
        'total_keywords': len(keywords),
        'matched_count': len(matched),
    }


def _empty_submission_result(message: str) -> dict:
    """Return a zero-score result for empty or unreadable submissions."""
    return {
        'similarity_score': 0.0,
        'plagiarism_flag': False,
        'final_grade': 0.0,
        'letter_grade': 'D',
        'test_case_score': 0.0,
        'structural_score': 0.0,
        'feedback': {
            'type': 'text_analysis',
            'error': message,
            'tfidf_cosine_similarity': 0.0,
            'levenshtein_similarity': 0.0,
            'keyword_coverage': 0.0,
            'missing_keywords': [],
        },
    }

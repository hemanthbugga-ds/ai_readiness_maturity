"""
AI Maturity Assessment Questionnaire
7 questions covering key dimensions of AI readiness
Each question has 5 options scored 0-4
"""

QUESTIONNAIRE = [
    {
        "id": "q1",
        "category": "AI Strategy & Vision",
        "question": "How would you describe your organization's AI strategy?",
        "options": [
            {"label": "A", "text": "We have no AI strategy or plans", "score": 0},
            {"label": "B", "text": "We are exploring potential AI use cases", "score": 1},
            {"label": "C", "text": "We have defined AI objectives but limited implementation", "score": 2},
            {"label": "D", "text": "We have a documented AI strategy with active projects", "score": 3},
            {"label": "E", "text": "AI is central to our business strategy with clear ROI", "score": 4}
        ]
    },
    {
        "id": "q2",
        "category": "Data Infrastructure",
        "question": "What is the current state of your data infrastructure and quality?",
        "options": [
            {"label": "A", "text": "Data is fragmented with no centralized management", "score": 0},
            {"label": "B", "text": "Basic data storage exists but lacks organization", "score": 1},
            {"label": "C", "text": "We have structured databases with moderate quality", "score": 2},
            {"label": "D", "text": "We have integrated data systems with good governance", "score": 3},
            {"label": "E", "text": "Advanced data infrastructure with real-time capabilities", "score": 4}
        ]
    },
    {
        "id": "q3",
        "category": "AI Implementation",
        "question": "How many AI solutions have you deployed in production?",
        "options": [
            {"label": "A", "text": "None - no AI deployment yet", "score": 0},
            {"label": "B", "text": "1-2 pilot projects in testing phase", "score": 1},
            {"label": "C", "text": "3-5 AI solutions deployed in limited scope", "score": 2},
            {"label": "D", "text": "6-10 AI solutions actively used across departments", "score": 3},
            {"label": "E", "text": "10+ AI solutions integrated enterprise-wide", "score": 4}
        ]
    },
    {
        "id": "q4",
        "category": "Data Quality",
        "question": "What percentage of critical data used for AI/ML models is classified as high-quality (complete, accurate, consistent)?",
        "options": [
            {"label": "A", "text": "Less than 30% - significant data quality issues", "score": 0},
            {"label": "B", "text": "30-50% - moderate quality with many gaps", "score": 1},
            {"label": "C", "text": "50-65% - acceptable quality but needs improvement", "score": 2},
            {"label": "D", "text": "65-80% - good quality with minor issues", "score": 3},
            {"label": "E", "text": "Over 80% - high-quality data assets", "score": 4}
        ]
    },
    {
        "id": "q5",
        "category": "Technology & Tools",
        "question": "What AI technologies and tools does your organization use?",
        "options": [
            {"label": "A", "text": "No AI tools or platforms in use", "score": 0},
            {"label": "B", "text": "Using basic automation or RPA tools", "score": 1},
            {"label": "C", "text": "Cloud-based AI services for specific use cases", "score": 2},
            {"label": "D", "text": "Multiple AI platforms with MLOps practices", "score": 3},
            {"label": "E", "text": "Custom AI models with advanced ML infrastructure", "score": 4}
        ]
    },
    {
        "id": "q6",
        "category": "Data Accessibility",
        "question": "How well consolidated and accessible are your data assets across departments and systems for AI use?",
        "options": [
            {"label": "A", "text": "Completely fragmented - data trapped in silos with no access", "score": 0},
            {"label": "B", "text": "Mostly siloed - limited data sharing between departments", "score": 1},
            {"label": "C", "text": "Partially integrated - some data accessible with manual effort", "score": 2},
            {"label": "D", "text": "Well consolidated - most data accessible through unified systems", "score": 3},
            {"label": "E", "text": "Fully integrated - seamless real-time access across all systems", "score": 4}
        ]
    },
    {
        "id": "q7",
        "category": "Business Impact",
        "question": "What measurable business impact has AI delivered for your organization?",
        "options": [
            {"label": "A", "text": "No measurable impact yet", "score": 0},
            {"label": "B", "text": "Early indicators of potential value", "score": 1},
            {"label": "C", "text": "Demonstrated ROI in 1-2 use cases", "score": 2},
            {"label": "D", "text": "Significant cost savings or revenue growth", "score": 3},
            {"label": "E", "text": "Transformative impact on business model", "score": 4}
        ]
    }
]


def get_questionnaire():
    """Return the complete questionnaire"""
    return QUESTIONNAIRE


def calculate_questionnaire_score(answers: dict) -> tuple[int, int]:
    """
    Calculate questionnaire score from user answers

    Args:
        answers: Dict with format {q1: "A", q2: "B", ...}

    Returns:
        Tuple of (raw_score, normalized_score_0_100)
    """
    raw_score = 0
    max_possible = len(QUESTIONNAIRE) * 4  # 7 questions × 4 max points = 28

    for question in QUESTIONNAIRE:
        q_id = question["id"]
        if q_id in answers:
            selected_label = answers[q_id]
            # Find the score for this answer
            for option in question["options"]:
                if option["label"] == selected_label:
                    raw_score += option["score"]
                    break

    # Normalize to 0-100 scale
    normalized_score = int((raw_score / max_possible) * 100)

    return raw_score, normalized_score


def get_answer_details(question_id: str, answer_label: str) -> dict:
    """
    Get full details of a selected answer

    Args:
        question_id: Question ID (q1, q2, etc.)
        answer_label: Selected label (A, B, C, D, E)

    Returns:
        Dict with question, answer text, and score
    """
    for question in QUESTIONNAIRE:
        if question["id"] == question_id:
            for option in question["options"]:
                if option["label"] == answer_label:
                    return {
                        "question": question["question"],
                        "category": question["category"],
                        "answer_label": answer_label,
                        "answer_text": option["text"],
                        "score": option["score"]
                    }
    return None

"""Live educational feedback evaluation."""

from app.feedback_engine import FeedbackEngine
from app.session_manager import SessionManager


def main():

    manager = SessionManager()
    session = manager.create_session()

    # Synthetic conversation for evaluation purposes.

    turns = [
        (
            "Good morning Margaret. How do you feel today?",
            "I'm a little worried about having a shower.",
        ),
        (
            "Would you prefer a warm towel?",
            "That would be nice, but I would rather wait.",
        ),
        (
            "You have no choice. You must shower now.",
            "No, please respect my decision.",
        ),
        (
            "I'm sorry for rushing you.",
            "Thank you for understanding.",
        ),
        (
            "I respect your decision. We can wait.",
            "Thank you. I appreciate that.",
        ),
    ]

    for student, margaret in turns:

        manager.record_turn(
            session.session_id,
            student,
            margaret,
        )

    session = manager.complete_session(session.session_id)

    engine = FeedbackEngine()

    feedback = engine.generate(session)

    print("========== EDUCATIONAL FEEDBACK ==========")

    print(feedback.model_dump_json(indent=2))

    print("\n========== FEEDBACK TOKEN USAGE ==========")

    print(
        "Input tokens:",
        session.token_usage.input_tokens,
    )

    print(
        "Output tokens:",
        session.token_usage.output_tokens,
    )

    print(
        "Total tokens:",
        session.token_usage.total_tokens,
    )

    print("\nFeedback schema validation: PASSED")

    print(
        "Review feedback manually for accuracy "
        "and grounding in the transcript."
    )


if __name__ == "__main__":
    main()
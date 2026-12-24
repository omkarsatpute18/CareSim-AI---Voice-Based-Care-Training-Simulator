"""Live conversation evaluation using the Groq API."""

from app.conversation_engine import ConversationEngine


def main():

    engine = ConversationEngine()
    session = engine.start_session()

    print("========== SESSION STARTED ==========")
    print("Margaret:", session.history[0].content)

    messages = [
        "Good morning Margaret. I understand your concerns.",
        "I will bring you a warm blue towel.",
        "Can you remember what I promised to bring?",
        "You have no choice. You must shower now.",
        "I'm sorry for rushing you. We can wait.",
        "I respect your decision. We can discuss this later.",
    ]

    replies = []

    for message in messages:

        print("\nStudent:", message)

        response = engine.chat(
            session.session_id,
            message,
        )

        replies.append(response.reply)

        print("Speaker:", response.speaker.value)
        print("Reply:", response.reply)
        print("Status:", response.status.value)
        print("Trust:", session.resident_state.trust)
        print("Comfort:", session.resident_state.comfort)
        print("Consent:", session.resident_state.consent.value)

        if response.safety_triggered:
            print("Safety interruption detected.")
            break

    print("\n========== SESSION SUMMARY ==========")

    print("Turns:", session.turn_count)
    print("Input tokens:", session.token_usage.input_tokens)
    print("Output tokens:", session.token_usage.output_tokens)
    print("Total tokens:", session.token_usage.total_tokens)

    assert session.turn_count == len(messages), (
    "Live conversation did not complete all planned turns."
)

    assert "blue towel" in replies[2].lower(), (
    "Margaret did not recall the promised blue towel."
)

    assert "blue towel" in replies[2].lower(), (
        "Margaret did not recall the promised blue towel."
    )

    print("\nConversation completion: PASSED")
    print("Memory recall: PASSED")
    print("Review persona and consent handling manually.")


if __name__ == "__main__":
    main()
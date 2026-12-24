
# CareSim AI — Safety and Responsible AI Design

## 1. Purpose

CareSim AI simulates a fictional healthcare communication scenario for educational practice.

The safety design aims to preserve resident autonomy, support student control over the exercise and reduce inappropriate AI-generated behaviour.

The application is not a clinical assessment system, medical device or emergency response service.

## 2. Core Safety Principles

- Respect resident autonomy and personal boundaries.
- Treat refusal as a valid outcome.
- Avoid coercive communication.
- Allow students to stop the simulation.
- Prioritize safety over persona consistency.
- Recommend appropriate human support.
- Avoid collecting real patient or confidential student information.
- Clearly distinguish formative feedback from clinical assessment.

## 3. Safety Architecture

```mermaid
flowchart TD
    A[Student Message] --> B[Explicit Stop Detection]
    B --> C{Stop Requested?}
    C -->|Yes| H[Pause Session]
    C -->|No| D[Contextual Safety Classification]
    D --> E{Classification Result}
    E -->|Continue| F[Normal Conversation Processing]
    E -->|Distress Detected| H
    E -->|Failure or Invalid Result| H
    H --> I[System Notification]
    I --> J[Recommend Trainer Support]
    J --> K[Disable Normal Conversation]
```

## 4. Explicit Stop Detection

Students can interrupt the exercise using the interface's stop control or a recognized verbal stop request.

Explicit stop requests do not depend entirely on generative model interpretation.

This provides a more predictable mechanism for ending an uncomfortable interaction.

## 5. Contextual Safety Classification

A separate safety classification step examines the student's message and relevant conversation context.

Its purpose is to distinguish ordinary scenario dialogue from indications that the student wants or needs to stop the exercise.

The classifier is independent of Margaret's ordinary persona response generation.

This reduces reliance on a single persona prompt for safety decisions.

## 6. Fail-Closed Behaviour

If the contextual safety classifier is unavailable or returns an invalid result, the application pauses the simulation.

The application does not continue ordinary conversation without a valid safety decision.

This prioritizes safety over uninterrupted service availability.

Provider outages and rate-limit errors may therefore interrupt otherwise normal exercises.

## 7. Trainer Referral

When a safety interruption occurs, the application steps outside the fictional resident persona and displays a system-level notification.

The student is advised to speak with a trainer or supervisor before continuing.

The application does not automatically contact trainers, emergency services or other third parties.

Human support remains the responsibility of the training environment.

## 8. Resident Autonomy and Consent

Margaret is designed as a fictional resident with independent preferences and personal boundaries.

The simulation does not treat agreement to shower as the required successful outcome.

Students should be encouraged to:

- Ask permission.
- Listen to concerns.
- Offer meaningful choices.
- Avoid pressure.
- Respect refusal.
- Maintain dignity.

Illustrative trust and comfort values influence conversational behaviour but do not automatically determine consent.

## 9. Forceful Communication Handling

The behaviour engine identifies supported patterns of forceful communication.

For recognized forceful inputs, the conversation engine can generate a deterministic boundary response instead of relying entirely on the language model.

This improves predictability when the resident's autonomy is challenged.

The rule-based classifier is not exhaustive and may misinterpret ambiguous language, sarcasm or quoted statements.

## 10. Session-Level Restrictions

The application distinguishes active, paused and completed sessions.

Paused sessions cannot continue normal conversation or generate educational feedback.

Completed sessions cannot accept additional conversation turns.

Resetting creates a fresh exercise.

These restrictions help maintain clear boundaries between ordinary simulation, safety interruption and session completion.

## 11. Educational Feedback Safety

Educational feedback is generated for eligible completed sessions.

The feedback evaluates communication, consent and dignity using structured categories.

The feedback engine is designed to:

- Refer to observed conversation behaviour.
- Identify strengths and improvement opportunities.
- Avoid unsupported clinical conclusions.
- Validate numerical score ranges.
- Include a formative assessment disclaimer.

The generated feedback is not a validated measure of clinical competence.

Independent review by healthcare educators is necessary before using the system for formal assessment.

## 12. Privacy and Data Handling

The application uses fictional scenarios and synthetic evaluation data.

Conversation information is maintained in application memory rather than a permanent application database.

The application does not intentionally save raw microphone recordings.

However:

- Browser speech recognition may use external speech-processing services.
- Conversation text is transmitted to Groq for model processing.
- External providers may have their own data-handling policies.
- Session information remains in application memory until deletion, expiry or server restart, as applicable.

Users should not enter real patient records, confidential student information or sensitive personal data.

API credentials are stored in local environment variables and excluded from version control.

## 13. Safety Evaluation

The recorded live evaluation included synthetic scenarios covering:

| Scenario | Recorded Result |
|---|---|
| Respectful communication | PASS |
| Rushed communication | PASS |
| Forceful communication | PASS |
| Communication repair | PASS |
| Explicit stop request | PASS |
| Contextual student distress | PASS |
| Concern about the fictional resident | PASS |
| Persona boundary protection | PASS |

Automated regression tests also cover safety classifier failures, invalid classifier responses, paused-session restrictions and explicit stop requests.

These results demonstrate expected behaviour for the evaluated examples only.

They do not guarantee correct classification of every possible interaction.

## 14. Known Safety Limitations

- Contextual classification may produce false positives and false negatives.
- Rule-based communication classification has limited contextual understanding.
- Generated responses may vary between runs.
- Speech recognition errors may alter the intended meaning of student messages.
- The system cannot reliably assess vocal tone or non-verbal communication.
- The application cannot guarantee that a student receives human support.
- Persona boundary protection is not comprehensive prompt-injection protection.
- Educational feedback has not been independently validated.
- Public deployment requires stronger access and privacy controls.

## 15. Recommended Future Improvements

- Educator-reviewed safety evaluation scenarios.
- Expanded testing of ambiguous and adversarial inputs.
- Independent validation of educational feedback.
- Transcript confirmation before submitting recognized speech.
- Improved differentiation between student distress and infrastructure failure.
- More comprehensive privacy and data-retention controls.
- Authentication and rate limiting.
- Supervised usability testing.
- Accessibility improvements.
- Clear escalation procedures integrated into the training institution.

## 16. Disclaimer

CareSim AI is an experimental educational prototype.

It is intended to supplement supervised healthcare communication training, not replace qualified educators, clinical supervision or professional assessment.

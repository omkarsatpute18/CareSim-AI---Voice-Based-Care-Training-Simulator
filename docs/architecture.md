
# CareSim AI — System Architecture

## 1. Architecture Overview

CareSim AI is a modular, voice-enabled conversational simulation prototype designed to support healthcare communication training.

The application separates frontend interaction, API management, conversation memory, adaptive behaviour, safety classification and educational feedback into independent components.

This separation improves maintainability, testability and control over AI-generated behaviour.

## 2. High-Level Architecture

```mermaid
flowchart TD
    A[Student] --> B[Browser Interface]
    B --> C[Voice Recognition or Text Input]
    C --> D[FastAPI Backend]
    D --> E[Conversation Engine]
    E --> F[Safety Guardrail]
    F --> G{Safe to Continue?}
    G -->|No| H[Pause and Trainer Referral]
    G -->|Yes| I[Behaviour Engine]
    I --> J{Forceful Communication?}
    J -->|Yes| K[Deterministic Boundary Response]
    J -->|No| L[Persona and Conversation Memory]
    L --> M[Groq GPT-OSS 120B]
    M --> N[Resident Response]
    K --> N
    N --> O[Update Session History]
    O --> B
    H --> B
    B --> P[Browser Speech Synthesis]
    B -->|End Session| Q[Feedback Engine]
    Q --> R[Groq LLM]
    R --> S[Validated Educational Feedback]
    S --> B
```

## 3. Application Layers

### Presentation Layer

Files:

- `templates/index.html`
- `static/css/style.css`
- `static/js/app.js`
- `static/js/voice.js`
- `static/images/margaret.svg`

Responsibilities:

- Display the resident profile and conversation interface.
- Capture spoken or typed student messages.
- Convert recognized speech into text.
- Display and speak resident responses.
- Manage session controls.
- Present educational feedback and safety notifications.

The frontend uses native browser speech capabilities without requiring a separate speech API integration.

### API Layer

File: `app/main.py`

Responsibilities:

- Expose REST API endpoints.
- Validate incoming requests.
- Serve frontend templates and static assets.
- Manage session lifecycle operations.
- Return structured responses and appropriate HTTP errors.

FastAPI provides the interface between the browser and the application logic.

### Configuration and Validation Layer

Files:

- `app/config.py`
- `app/schemas.py`

Responsibilities:

- Load environment variables.
- Configure model selection and application limits.
- Define structured request and response models.
- Validate conversation messages, resident state and educational feedback.

Pydantic provides structured data validation.

### Conversation Orchestration Layer

File: `app/conversation_engine.py`

The conversation engine coordinates the major application components.

Processing sequence:

1. Retrieve and validate the active session.
2. Validate the incoming message.
3. Perform safety classification.
4. Evaluate the student's communication style.
5. Apply appropriate resident-state changes.
6. Generate a deterministic boundary response or request an LLM response.
7. Record the completed conversation turn.
8. Return the response to the frontend.

Safety checks take priority over normal resident response generation.

### Persona Layer

File: `app/persona.py`

Defines Margaret's fictional background, communication characteristics, preferences and behavioural boundaries.

The persona represents an elderly resident with mild memory loss who is reluctant to shower.

The instructions emphasize:

- Resident autonomy.
- Consistent characterization.
- Contextual memory.
- Respect for personal boundaries.
- Natural conversational responses.
- Avoidance of automatic consent.

### Language Model Integration

File: `app/llm_client.py`

The LLM client provides a centralized interface to the Groq API.

Responsibilities:

- Submit model requests.
- Handle response generation.
- Manage request failures.
- Track available token usage.
- Apply response-generation configuration.

The evaluated model is `openai/gpt-oss-120b`.

Centralizing model access makes future provider or model changes easier.

### Session Memory Layer

File: `app/session_manager.py`

Each session maintains:

- Unique session identifier.
- Conversation history.
- Resident state.
- Session status.
- Completed turn count.
- Recorded token usage.
- Creation and update timestamps.
- Generated feedback, when available.

Sessions are stored in application memory.

This avoids introducing a persistent database during prototype development.

Session information is lost when the server restarts.

### Adaptive Behaviour Layer

File: `app/behaviour_engine.py`

The behaviour engine identifies communication patterns using deterministic rules.

Supported communication categories include:

- Respectful.
- Neutral.
- Rushed.
- Forceful.
- Apologetic.

Communication patterns influence illustrative trust and comfort values.

These values support conversational adaptation but are not clinical measurements.

Consent is not automatically inferred from trust or comfort.

### Safety Layer

File: `app/safety_guardrail.py`

The safety layer combines explicit stop detection with contextual classification.

It operates before ordinary persona response generation.

When a safety interruption is required, the session is paused and the student is directed to a trainer or supervisor.

If contextual safety classification fails, the application pauses rather than continuing without a safety decision.

### Educational Feedback Layer

File: `app/feedback_engine.py`

The feedback engine evaluates eligible completed conversations across three categories:

1. Communication.
2. Consent.
3. Dignity.

It generates category scores, explanations, strengths, improvement suggestions and an overall summary.

Structured output validation helps maintain consistent feedback formatting.

Feedback is formative and has not been clinically validated.

## 4. Session Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Active: Start session
    Active --> Active: Conversation turn
    Active --> Paused: Stop or safety interruption
    Active --> Completed: End session
    Paused --> Active: Reset exercise
    Completed --> Active: Reset exercise
    Active --> [*]: Delete or expire
    Paused --> [*]: Delete or expire
    Completed --> [*]: Delete or expire
```

Paused sessions cannot continue ordinary conversation or generate educational feedback.

Resetting begins a fresh exercise rather than continuing the previous conversation.

## 5. Data Flow

1. The student speaks or enters a text message.
2. Browser speech recognition converts spoken input into text.
3. The frontend submits the text and session identifier to FastAPI.
4. The backend performs safety and behaviour evaluation.
5. Relevant conversation context is supplied to the language model when required.
6. The response is recorded in session memory.
7. The frontend displays the response and optionally speaks it aloud.
8. Eligible completed sessions receive structured educational feedback.

## 6. Evaluation Architecture

The evaluation framework is located in the `evaluation/` directory.

- `scenarios.json`: Synthetic evaluation scenarios.
- `run_evaluation.py`: Live scenario execution and validation.
- `analyze_results.py`: Offline performance and cost analysis.
- `evaluation_report.json`: Recorded live evaluation results.
- `evaluation_analysis.json`: Recorded cost and performance analysis.

Automated regression tests are maintained separately in the `tests/` directory.

The successful recorded live evaluation passed all ten synthetic scenarios.

This result does not establish universal reliability or clinical effectiveness.

## 7. Design Trade-offs

| Decision | Benefit | Limitation |
|---|---|---|
| Browser-based speech | Simple integration | Browser-dependent recognition quality |
| In-memory sessions | Minimal infrastructure | No persistent session recovery |
| Rule-based behaviour | Predictable boundaries | Limited contextual interpretation |
| LLM-based conversation | Flexible responses | Output variability |
| Independent safety classification | Separates safety from persona generation | Additional API calls and possible classification errors |
| Structured feedback | Consistent output format | Requires educator validation |

## 8. Deployment Considerations

The prototype is designed primarily for local demonstration and single-process execution.

A production deployment would require:

- Authentication and authorization.
- HTTPS.
- Request rate limiting.
- Secure session management.
- Privacy and retention policies.
- Infrastructure monitoring.
- Educator-reviewed safety and feedback evaluation.

## 9. Architectural Limitations

The current implementation does not provide persistent session storage, distributed session management, clinical validation or guaranteed safety classification accuracy.

The application evaluates recognized conversation text rather than acoustic tone or non-verbal communication.

CareSim AI is an educational prototype intended to supplement supervised training.

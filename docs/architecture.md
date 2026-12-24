# CareSim AI — System Architecture

## 1. Architecture Overview

CareSim AI is a modular, voice-enabled conversational simulation prototype designed to support healthcare communication training.

The application separates frontend interaction, API management, conversation memory, adaptive behaviour, safety classification, educational feedback, session persistence and deployment security into independent components.

This separation improves maintainability, testability and control over AI-generated behaviour.

The application supports two execution environments:

- Local development using in-memory session storage.
- Hosted deployment using Vercel and Upstash Redis.

Live application:

https://caresimai-three.vercel.app/

The hosted demonstration requires authentication. Access credentials are provided privately to authorized reviewers.

## 2. High-Level Architecture

```mermaid
flowchart TD
    A[Student or Reviewer] --> B[Browser Interface]
    B --> C[Voice Recognition or Text Input]
    C --> D[FastAPI Backend]
    D --> E[Security Middleware]
    E --> F{Request Authorized?}
    F -->|No| G[HTTP Error Response]
    F -->|Yes| H[Request Validation]
    H --> I[Distributed Rate Limiting]
    I -->|Allowed| J[Conversation Engine]
    I -->|Limit Exceeded| K[HTTP 429]
    J --> L[Session Manager]
    L <--> M[(Redis or Local Memory)]
    J --> N[Safety Guardrail]
    N --> O{Safe to Continue?}
    O -->|No| P[Pause and Trainer Referral]
    O -->|Yes| Q[Behaviour Engine]
    Q --> R{Forceful Communication?}
    R -->|Yes| S[Deterministic Boundary Response]
    R -->|No| T[Persona and Conversation Memory]
    T --> U[Groq GPT-OSS 120B]
    U --> V[Resident Response]
    S --> V
    V --> W[Atomic Session Update]
    W --> M
    W --> B
    P --> L
    P --> B
    B --> X[Browser Speech Synthesis]
```

The diagram represents ordinary conversation processing.

Session creation, dedicated Stop requests, session deletion and other non-AI operations follow their respective API routes without consuming the ordinary AI request quota.

## 3. Application Layers

### 3.1 Presentation Layer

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
- Present educational feedback.
- Display safety notifications.
- Handle application errors and request states.
- Provide text input when voice recognition is unavailable.

The frontend uses native browser speech capabilities without requiring a separate speech API integration.

Speech recognition availability and quality depend on the browser, operating system and microphone.

Browser speech recognition may use an external speech-processing service.

### 3.2 API Layer

File:

- `app/main.py`

Responsibilities:

- Expose REST API endpoints.
- Validate incoming requests.
- Serve frontend templates and static assets.
- Manage session lifecycle operations.
- Coordinate feedback generation.
- Return structured responses and appropriate HTTP errors.
- Register security middleware.
- Validate hosted security configuration.

FastAPI provides the interface between the browser and application logic.

### 3.3 Configuration and Validation Layer

Files:

- `app/config.py`
- `app/schemas.py`

Responsibilities:

- Load environment variables.
- Configure language model selection.
- Configure application and session limits.
- Configure the session storage backend.
- Configure hosted authentication.
- Configure distributed rate limiting.
- Define structured request and response models.
- Validate conversation messages.
- Validate resident state and educational feedback.
- Maintain session revision metadata.

Pydantic provides structured data validation.

Hosted security configuration is validated before the application accepts normal requests.

### 3.4 Conversation Orchestration Layer

File:

- `app/conversation_engine.py`

The conversation engine coordinates the major application components.

Processing sequence:

1. Retrieve and validate the active session.
2. Validate the incoming message.
3. Capture the current session revision.
4. Retrieve the relevant conversation history.
5. Perform safety classification.
6. Verify that the session remains active.
7. Evaluate the student's communication style.
8. Apply appropriate resident-state changes.
9. Generate a deterministic boundary response or request an LLM response.
10. Commit the completed conversation turn using revision-based validation.
11. Return the response to the frontend.

Safety checks take priority over ordinary resident response generation.

If the session changes while an AI request is in progress, outdated responses cannot overwrite the newer session state.

### 3.5 Persona Layer

File:

- `app/persona.py`

Defines Margaret's fictional background, communication characteristics, preferences and behavioural boundaries.

Margaret represents an 82-year-old fictional resident with mild memory loss who is reluctant to shower.

The persona instructions emphasize:

- Resident autonomy.
- Consistent characterization.
- Contextual memory.
- Respect for personal boundaries.
- Natural conversational responses.
- Avoidance of automatic consent.
- Preservation of dignity and independence.

The persona is designed for a specific educational scenario rather than general-purpose medical assistance.

### 3.6 Language Model Integration

File:

- `app/llm_client.py`

The LLM client provides a centralized interface to the Groq API.

Responsibilities:

- Submit model requests.
- Handle response generation.
- Manage request failures.
- Apply response-generation configuration.
- Track available token usage.
- Handle supported retry conditions.

The evaluated model is:

`openai/gpt-oss-120b`

The language model supports:

- Contextual resident conversations.
- Independent safety classification.
- Structured educational feedback.

Centralizing model access makes future provider or model changes easier.

### 3.7 Session Management Layer

File:

- `app/session_manager.py`

Each session maintains:

- Unique session identifier.
- Conversation history.
- Resident state.
- Session status.
- Completed turn count.
- Recorded token usage.
- Session revision.
- Creation and update timestamps.
- Generated feedback, when available.

Responsibilities:

- Create isolated training sessions.
- Retrieve and validate sessions.
- Enforce session expiry.
- Record completed conversation turns.
- Pause active sessions.
- Complete eligible sessions.
- Delete session information.
- Reject outdated session updates.

The session manager interacts with a storage abstraction rather than depending directly on a specific database.

### 3.8 Session Storage Layer

File:

- `app/session_storage.py`

The storage layer provides interchangeable session storage implementations.

Supported operations include:

- Retrieve a session.
- Save a newly created session.
- Atomically compare and update an existing session.
- Delete a session.

#### In-Memory Storage

Used by default during local development.

Advantages:

- Simple setup.
- No external database dependency.
- Fast local testing.
- Isolated session snapshots.

Limitations:

- Sessions are not shared across application processes.
- Sessions are lost when the application restarts.
- Expired sessions may remain in process memory until cleanup or restart, although they are no longer accessible through normal session retrieval.

#### Redis Storage

Used by the hosted Vercel application.

Advantages:

- Session persistence across serverless instances.
- Distributed conversation memory.
- Automatic key expiration.
- Atomic revision-based updates.
- Explicit session deletion.

The application uses Upstash Redis through its REST-based Python client.

Session data is temporary operational state rather than permanent clinical information.

### 3.9 Adaptive Behaviour Layer

File:

- `app/behaviour_engine.py`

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

Recognized forceful communication can trigger a deterministic refusal response, reducing dependence on unrestricted generative behaviour when resident autonomy is challenged.

### 3.10 Safety Layer

File:

- `app/safety_guardrail.py`

The safety layer combines explicit stop detection with contextual classification.

It operates before ordinary persona response generation.

When a safety interruption is required:

1. The session is paused.
2. Ordinary resident conversation stops.
3. A system-level notification is returned.
4. The student is directed to a trainer or supervisor.

If contextual safety classification fails, the application pauses rather than continuing without a safety decision.

The dedicated Stop endpoint does not require an LLM classification request.

### 3.11 Educational Feedback Layer

File:

- `app/feedback_engine.py`

The feedback engine evaluates eligible completed conversations across three categories:

1. Communication.
2. Consent.
3. Dignity.

It generates:

- Category scores between one and five.
- Category explanations.
- Communication strengths.
- Suggested improvements.
- An overall summary.
- A formative assessment disclaimer.

Structured output validation helps maintain consistent feedback formatting.

Generated feedback is stored within the completed session.

Ordinary sequential requests can reuse previously generated feedback rather than generating it again.

Feedback is formative and has not been independently validated by healthcare educators.

### 3.12 Security Layer

Files:

- `app/security.py`
- `app/security_middleware.py`
- `app/rate_limiter.py`

Responsibilities:

- Authenticate hosted demonstration requests.
- Reject unauthorized access.
- Validate request body sizes.
- Enforce shared AI request limits.
- Add browser security response headers.
- Reject AI requests when rate-limit enforcement is unavailable.

The hosted application uses HTTP Basic Authentication over HTTPS.

Authentication credentials are configured through environment variables.

Redis-backed rate limiting provides shared request counters across application instances.

## 4. Session Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Active: Start session
    Active --> Active: Conversation turn
    Active --> Paused: Stop or safety interruption
    Active --> Completed: End session
    Active --> [*]: Delete or expire
    Paused --> [*]: Delete or expire
    Completed --> [*]: Delete or expire
```

### Active Session

An active session accepts ordinary conversation requests until the configured turn limit is reached.

### Paused Session

A paused session cannot continue ordinary conversation or generate ordinary completion feedback.

### Completed Session

A completed session cannot accept additional conversation turns.

Eligible completed sessions can generate and retrieve educational feedback.

### Reset Operation

Resetting removes the previous session and creates a new active session with a new identifier.

It does not resume the previous conversation.

### Session Expiry

The default inactivity expiry is 1,800 seconds.

Hosted Redis keys are assigned an expiration period that is refreshed when session updates are committed.

## 5. Distributed Session Management

Vercel may execute application requests across different serverless instances.

Process-local memory alone cannot reliably preserve session history across these instances.

Redis provides a shared session storage backend.

```mermaid
flowchart LR
    A[Browser] --> B[Vercel Instance A]
    A --> C[Vercel Instance B]
    B <--> D[(Upstash Redis)]
    C <--> D
    B --> E[Groq API]
    C --> E
```

Both application instances can retrieve the same session information from Redis.

This allows conversation memory, session status and feedback to remain available across separate requests.

## 6. Atomic Concurrency Protection

Concurrent requests may otherwise overwrite newer session information with outdated data.

CareSim AI uses optimistic concurrency control.

Each session contains a revision number.

When a request retrieves a session, it also retrieves the current revision.

Before committing an update, the storage layer verifies that the stored revision matches the expected revision.

```mermaid
flowchart TD
    A[Retrieve Session Snapshot] --> B[Read Current Revision]
    B --> C[Process Request]
    C --> D{Stored Revision Matches?}
    D -->|Yes| E[Increment Revision]
    E --> F[Atomically Save Updated Session]
    D -->|No| G[Reject Outdated Update]
```

Redis Lua scripts perform revision comparison and replacement atomically.

This protects against:

- Lost conversation updates.
- Outdated resident responses.
- Updates after session deletion.
- Stale session-state replacement.
- Conversation responses committed after a successful safety pause.

An external AI request already in progress may still complete after a session is paused or deleted.

The outdated response cannot overwrite the newer session state.

The implementation does not guarantee cancellation of the external provider request.

## 7. Conversation Data Flow

1. The student speaks or enters a text message.
2. Browser speech recognition converts spoken input into text.
3. The frontend submits the text and session identifier to FastAPI.
4. Security middleware validates the request.
5. Applicable shared AI request limits are enforced.
6. The conversation engine retrieves the session snapshot.
7. Safety classification is performed.
8. The behaviour engine evaluates communication style.
9. Relevant conversation context is supplied to the language model when required.
10. The response and updated resident state are committed atomically.
11. The frontend displays the response.
12. Browser speech synthesis optionally reads the response aloud.

## 8. Feedback Generation Architecture

```mermaid
flowchart TD
    A[End Session Request] --> B[Security Middleware]
    B --> C[Session Manager]
    C --> D{Eligible Session?}
    D -->|No| E[Return Session Status]
    D -->|Yes| F{Feedback Already Available?}
    F -->|Yes| G[Return Cached Feedback]
    F -->|No| H[Feedback Engine]
    H --> I[Conversation History]
    I --> J[Groq GPT-OSS 120B]
    J --> K[Structured Output Validation]
    K --> L[Atomic Session Update]
    L --> M[(Session Storage)]
    L --> N[Educational Feedback Interface]
```

The feedback engine uses recorded conversation evidence to generate formative observations.

Paused sessions are excluded from ordinary completion feedback.

Sessions without completed conversation turns do not contain sufficient evidence for feedback generation.

## 9. Deployment Architecture

```mermaid
flowchart TD
    A[Reviewer Browser] -->|HTTPS| B[Vercel]
    B --> C[FastAPI Application]
    C --> D[Authentication and Security Middleware]
    D --> E[Conversation and Feedback Engines]
    E --> F[Groq GPT-OSS 120B]
    E --> G[(Upstash Redis)]
    D --> G
    E --> C
    C --> A
```

### Deployment Configuration

| Component | Configuration |
|---|---|
| Hosting provider | Vercel |
| Application preset | FastAPI |
| Application entry point | app/main.py |
| Root directory | Repository root |
| Python runtime | Python 3.12 |
| Dependencies | requirements.txt |
| Session persistence | Upstash Redis |
| Language model provider | Groq |
| Language model | GPT-OSS 120B |
| Authentication | HTTP Basic Authentication |
| Transport security | HTTPS |
| Secret management | Environment variables |

### Hosted Configuration Requirements

The hosted environment requires:

- `SESSION_STORAGE=redis`
- `DEMO_AUTH_REQUIRED=true`
- A valid demonstration username.
- A demonstration password of at least 16 characters.
- Valid Redis REST credentials.
- Valid Groq API credentials.

Invalid hosted security configuration prevents normal application startup.

Actual credentials must not be committed to the repository.

## 10. Request Limits and Security

| Parameter | Configured Limit |
|---|---:|
| Conversation turns | 30 per session |
| Session inactivity expiry | 30 minutes |
| Shared AI requests per minute | 3 |
| Shared AI requests per day | 30 |
| Maximum message length | 2,000 characters |
| Maximum request body | 16 KB |

Shared AI request limits apply to ordinary chat and feedback requests.

Dedicated Stop requests are exempt from AI rate limiting.

Rate-limit counters are maintained in Redis and updated atomically.

The limits apply to application requests rather than individual language model calls.

A single application request may require multiple provider calls.

## 11. API Architecture

| Method | Endpoint | Responsibility |
|---|---|---|
| GET | `/` | Serve training interface |
| GET | `/api/health` | Application health |
| POST | `/api/session/start` | Create session |
| POST | `/api/chat` | Process conversation message |
| GET | `/api/session/{session_id}` | Retrieve session metadata |
| POST | `/api/session/{session_id}/end` | Complete session and generate feedback |
| POST | `/api/session/{session_id}/stop` | Pause simulation |
| POST | `/api/session/{session_id}/reset` | Create a fresh exercise |
| DELETE | `/api/session/{session_id}` | Delete session data |

Hosted API requests require authentication.

## 12. Evaluation Architecture

The evaluation framework is located in the `evaluation/` directory.

| File | Responsibility |
|---|---|
| scenarios.json | Synthetic evaluation scenarios |
| run_evaluation.py | Live scenario execution and validation |
| analyze_results.py | Offline performance and cost analysis |
| evaluation_report.json | Recorded live evaluation results |
| evaluation_analysis.json | Recorded cost and performance analysis |
| test_live_conversation.py | Live conversation verification |
| test_live_feedback.py | Live feedback verification |
| test_redis_connection.py | Redis connectivity checks |
| test_redis_persistence.py | Cross-instance session persistence |
| test_redis_concurrency.py | Atomic storage update verification |
| test_redis_application.py | Distributed application behaviour |
| test_redis_rate_limit.py | Distributed rate-limit verification |

Automated regression tests are maintained separately in the `tests/` directory.

### Recorded Evaluation Results

| Metric | Result |
|---|---:|
| Automated regression tests | 116/116 passed |
| Live AI evaluation scenarios | 10/10 passed |
| Completed conversation turns | 25 |
| Average backend response latency | 1.136 seconds |
| Median backend response latency | 1.052 seconds |
| Maximum backend response latency | 2.273 seconds |
| Recorded token usage | 36,559 tokens |

The recorded AI evaluation was conducted before final hosted infrastructure integration.

The latency measurements are not production Vercel benchmarks.

The evaluation results do not establish universal reliability or clinical effectiveness.

## 13. Design Trade-offs

| Decision | Benefit | Limitation |
|---|---|---|
| Browser-based speech | Simple voice integration | Browser-dependent recognition quality |
| In-memory storage | Minimal local infrastructure | No persistence across restarts |
| Redis storage | Distributed session persistence | External infrastructure dependency |
| Rule-based behaviour | Predictable resident boundaries | Limited contextual interpretation |
| LLM-based conversation | Flexible responses | Output variability |
| Independent safety classification | Separates safety from persona generation | Additional API calls and classification errors |
| Structured feedback | Consistent output format | Requires educator validation |
| Atomic revision-based updates | Prevents stale session writes | Conflicting requests may need retrying |
| HTTP Basic Authentication | Simple restricted demo access | No individual user identity |
| Distributed rate limiting | Protects shared application quota | Does not guarantee provider quota compliance |
| Vercel hosting | Accessible HTTPS demonstration | Serverless and provider constraints |

## 14. Architectural Limitations

The current implementation has the following limitations:

- Conversation memory is restricted to the current session.
- Language model responses may vary.
- Safety classification may produce false positives or false negatives.
- Rule-based communication classification has limited contextual understanding.
- The application evaluates recognized text rather than acoustic tone or non-verbal communication.
- Browser speech recognition may introduce transcription errors.
- Hosted availability depends on Redis and Groq connectivity.
- Comprehensive infrastructure outage testing remains future work.
- Concurrent feedback requests may initiate duplicate model generation.
- External AI requests cannot always be cancelled after a session is paused.
- Shared authentication does not provide individual user identity or institutional authorization.
- Comprehensive hosted load testing has not been completed.
- Educational feedback has not been independently validated.

## 15. Future Architecture Improvements

Potential improvements include:

- Individual user authentication.
- Role-based authorization.
- Stronger session ownership controls.
- Educator-reviewed feedback rubrics.
- Improved contextual communication classification.
- Expanded resident personas and training scenarios.
- Optional transcript review before submission.
- Improved accessibility and multilingual support.
- Comprehensive infrastructure monitoring.
- Better provider usage accounting.
- Request cancellation and feedback deduplication.
- Expanded safety and adversarial testing.
- More comprehensive privacy and data-retention controls.

## 16. Related Documentation

- [Project README](../README.md)
- [Safety and Responsible AI Design](safety_design.md)
- [Evaluation Scenarios](../evaluation/scenarios.json)
- [Live Evaluation Report](../evaluation/evaluation_report.json)
- [Cost and Performance Analysis](../evaluation/evaluation_analysis.json)

## 17. Conclusion

CareSim AI combines modular application architecture, browser-based voice interaction, deterministic behaviour rules, contextual AI responses, independent safety classification and structured educational feedback.

The hosted implementation extends the local prototype with distributed Redis persistence, atomic concurrency protection, authentication and shared request limits.

The system demonstrates the feasibility of an accessible AI-assisted healthcare communication training prototype.

It remains an experimental educational application intended to supplement supervised training rather than replace qualified healthcare educators or clinical assessment.
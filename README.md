# CareSim AI — Voice-Based Care Training Simulator

An AI-powered voice-based simulation prototype that helps healthcare and aged-care students practice respectful communication, consent-seeking and person-centred care in a controlled learning environment.

CareSim AI was developed as a technical internship assignment for Gemini Education.

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)](https://fastapi.tiangolo.com/)
[![Groq](https://img.shields.io/badge/Groq-GPT--OSS%20120B-orange)](https://groq.com/)
[![Redis](https://img.shields.io/badge/Redis-Upstash-red)](https://upstash.com/)
[![Vercel](https://img.shields.io/badge/Deployment-Vercel-black)](https://vercel.com/)
![Tests](https://img.shields.io/badge/Tests-116%20Passed-brightgreen)
![Evaluation](https://img.shields.io/badge/Evaluation-10%2F10%20Passed-brightgreen)

## Live Demonstration

**Live Application:** [Launch CareSim AI](https://caresimai-three.vercel.app/)

**Source Code:** [GitHub Repository](https://github.com/omkarsatpute18/CareSim-AI---Voice-Based-Care-Training-Simulator)

The application is deployed on Vercel using FastAPI and Upstash Redis for persistent session management across serverless application instances.

### Accessing the Live Demo

The hosted application is password-protected to prevent unauthorized access and excessive API consumption.

Demonstration credentials are provided privately to authorized reviewers.

To access the application:

1. Open the live demonstration link using Google Chrome.
2. Enter the provided username and password.
3. Allow microphone access when prompted.
4. Click **Start Session**.
5. Communicate with Margaret using voice or text input.
6. Click **End Session** to receive structured educational feedback.

No software installation or separate Vercel account is required to access the application.

### Demonstration Limits

| Parameter | Limit |
|---|---:|
| Maximum conversation turns | 30 per session |
| Session inactivity expiry | 30 minutes |
| AI requests | 3 per minute |
| Daily AI requests | 30 per day |
| Maximum message length | 2,000 characters |
| Maximum request body | 16 KB |

AI request limits are shared across demonstration users.

Conversation and feedback requests consume the shared application quota. Dedicated safety Stop requests are exempt from AI rate limiting.

The application uses fictional training scenarios. Do not enter real patient, resident, student or confidential personal information.

## Overview

Healthcare students need opportunities to practice sensitive conversations before interacting with real residents. Traditional role-playing exercises can require additional staff, scheduling and supervision.

CareSim AI explores how conversational AI can supplement these exercises by providing an interactive fictional resident, adaptive responses, contextual conversation memory, safety interruptions and structured educational feedback.

The application combines deterministic behaviour rules with generative AI to provide a controlled and interactive learning experience.

It is designed as an educational prototype, not a replacement for supervised clinical training.

## Problem Statement

Healthcare and aged-care students must develop communication skills that extend beyond technical knowledge.

These skills include:

- Listening with empathy and patience.
- Understanding individual preferences.
- Seeking consent before providing care.
- Offering meaningful choices.
- Respecting personal boundaries.
- Maintaining dignity and independence.
- Recognizing when human support is required.

CareSim AI provides a repeatable simulated environment in which students can practice these skills before interacting with real residents.

## Simulation Scenario

The student interacts with Margaret, a fictional 82-year-old resident with mild memory loss who is reluctant to take a shower.

Margaret values familiar routines, privacy, independence and personal choice.

She is concerned about feeling cold and uncomfortable during the shower.

The student's objective is to communicate respectfully, understand her concerns, offer meaningful alternatives and respect her decisions.

Obtaining agreement to shower is not required for a successful interaction.

Respecting a refusal is a valid educational outcome.

## Key Features

### Voice-Based Interaction

- Browser-based speech recognition.
- Spoken responses using browser speech synthesis.
- Microphone controls.
- Optional voice output.
- Text input as an alternative.

### Contextual Conversation Memory

- Maintains conversation history throughout the current session.
- Recalls previously shared information.
- Preserves session state across hosted application instances.
- Supports isolated training sessions.

### Adaptive Resident Behaviour

Margaret responds differently depending on the student's communication approach.

Supported communication styles include:

- Respectful communication.
- Neutral communication.
- Rushed communication.
- Forceful communication.
- Apologetic communication.

Illustrative trust and comfort values influence resident behaviour without determining consent.

### Resident Autonomy

- Maintains personal boundaries.
- Supports refusal.
- Does not automatically grant consent.
- Uses deterministic refusal responses for recognized forceful communication.

### Safety Guardrails

- Detects explicit requests to stop.
- Uses contextual classification to identify significant student distress.
- Interrupts the simulation when appropriate.
- Recommends speaking with a trainer or supervisor.
- Pauses the simulation when safety classification is unavailable.

### Structured Educational Feedback

Generates formative feedback across:

- Communication.
- Consent.
- Dignity.

Feedback includes category scores, explanations, strengths, suggested improvements and an overall summary.

### Session Management

- Start a new training session.
- Maintain contextual conversation history.
- Pause a session.
- Complete a session.
- Reset the exercise.
- Delete session information.
- Automatically expire hosted session data.

### Distributed Session Persistence

- Upstash Redis integration.
- Cross-instance session retrieval.
- Automatic session expiry.
- Atomic revision-based updates.
- Stale-write rejection.
- Protection against outdated conversation responses.

### Hosted Application Security

- HTTP Basic Authentication over HTTPS.
- Distributed request rate limiting.
- Request body size validation.
- Browser security response headers.
- Environment-based secret management.
- Fail-closed hosted security configuration.

### Evaluation Framework

- 116 automated regression tests.
- Ten synthetic live AI evaluation scenarios.
- Conversation memory verification.
- Safety and behaviour evaluation.
- Live Redis infrastructure testing.
- Token-based cost analysis.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Backend framework | FastAPI |
| ASGI server for local development | Uvicorn |
| LLM provider | Groq |
| Language model | GPT-OSS 120B |
| Model identifier | openai/gpt-oss-120b |
| Frontend | HTML, CSS, JavaScript |
| Template engine | Jinja2 |
| Speech recognition | Web Speech API |
| Speech synthesis | Browser Speech Synthesis API |
| Data validation | Pydantic |
| Local session storage | In-memory Python storage |
| Hosted session storage | Upstash Redis |
| Concurrency protection | Atomic Redis compare-and-set |
| Authentication | HTTP Basic Authentication |
| Rate limiting | Distributed Redis counters |
| Testing | unittest, FastAPI TestClient |
| Configuration | python-dotenv |
| Cloud deployment | Vercel |
| Version control | Git and GitHub |

## System Architecture

```mermaid
flowchart TD
    A[Student or Reviewer] --> B[Browser Interface]

    B --> C[Speech Recognition or Text Input]

    C --> D[FastAPI Application]

    D --> E[Security Middleware]

    E --> F{Authentication and Request Validation}

    F -->|Rejected| G[HTTP Error Response]

    F -->|Accepted| H[Distributed Rate Limiting]

    H -->|Allowed| I[Conversation Engine]

    H -->|Limit Exceeded| J[HTTP 429]

    I --> K[Session Manager]

    K <--> R[(Upstash Redis or Local Memory)]

    I --> L[Safety Guardrail]

    L --> M{Safety Interruption Required?}

    M -->|Yes| N[Pause Session and Refer to Trainer]

    M -->|No| O[Behaviour Engine]

    O --> P{Forceful Communication?}

    P -->|Yes| Q[Deterministic Refusal]

    P -->|No| S[Persona and Conversation Context]

    S --> T[Groq GPT-OSS 120B]

    T --> U[Margaret Response]

    Q --> V[Atomic Session Update]

    U --> V

    V --> R

    V --> B

    N --> K

    N --> B

    B --> W[Browser Speech Synthesis]

    W --> A
```

### Feedback Generation Architecture

```mermaid
flowchart TD
    A[End Session Request] --> B[Session Manager]

    B --> C{Eligible Session?}

    C -->|No| D[Return Session Status]

    C -->|Yes| E{Feedback Already Available?}

    E -->|Yes| F[Return Cached Feedback]

    E -->|No| G[Feedback Engine]

    G --> H[Conversation History]

    H --> I[Groq GPT-OSS 120B]

    I --> J[Structured Feedback Validation]

    J --> K[Atomic Session Update]

    K --> L[(Session Storage)]

    K --> M[Educational Feedback Interface]
```

## How It Works

### 1. Session Initialization

The application creates an isolated training session containing:

- Unique session identifier.
- Margaret's initial greeting.
- Conversation history.
- Resident state.
- Session status.
- Token usage.
- Session revision.
- Creation and update timestamps.

Local sessions use in-memory storage by default.

Hosted sessions use Upstash Redis.

### 2. Voice Input

The browser converts the student's speech into text using its speech recognition interface.

The recognized text is submitted to the backend for processing.

Typed messages are supported when voice recognition is unavailable or the student prefers text interaction.

### 3. Request Protection

Hosted requests pass through security middleware that checks:

- Authentication credentials.
- Request body size.
- Shared AI request limits.

Requests exceeding the configured limits are rejected before ordinary AI processing.

### 4. Safety Classification

Before generating a resident response, the application checks whether the student has requested to stop or expressed significant personal distress.

The safety system combines explicit stop detection with contextual AI classification.

If an interruption is required, the simulation pauses and recommends speaking with a trainer or supervisor.

Safety classification failures also cause the simulation to pause rather than continue without a safety check.

### 5. Adaptive Behaviour

A rule-based behaviour engine identifies communication patterns and updates illustrative trust and comfort values.

Respectful communication can improve these values, while rushed or forceful communication can reduce them.

These values influence the simulation but do not represent clinical measurements or determine consent.

Recognized forceful communication receives a deterministic refusal response to preserve Margaret's boundaries.

### 6. Contextual Response Generation

For ordinary conversation, the conversation engine combines:

- Margaret's persona instructions.
- Current conversation history.
- Resident emotional state.
- Communication style.
- Relevant simulation constraints.

The combined context is submitted to GPT-OSS 120B through Groq.

### 7. Atomic Session Update

The generated response and updated resident state are saved using revision-based concurrency protection.

If another request has already modified, paused, completed or deleted the session, an outdated response cannot overwrite the newer session state.

### 8. Voice Output

Margaret's response is displayed in the conversation interface and can be spoken aloud using browser speech synthesis.

Voice output can be disabled by the user.

### 9. Educational Feedback

When an eligible session is completed, the feedback engine evaluates the conversation across:

- Communication.
- Consent.
- Dignity.

Each category receives a formative score between one and five, accompanied by an explanation.

The application also provides strengths, suggested improvements and a summary.

Generated feedback is cached within the session to avoid unnecessary repeated generation during ordinary sequential requests.

Feedback is not a clinical competency assessment.

## Project Structure

```text
CareSim-AI/
|
|-- app/
|   |-- __init__.py
|   |-- main.py
|   |-- config.py
|   |-- schemas.py
|   |-- persona.py
|   |-- llm_client.py
|   |-- session_manager.py
|   |-- session_storage.py
|   |-- behaviour_engine.py
|   |-- safety_guardrail.py
|   |-- feedback_engine.py
|   |-- conversation_engine.py
|   |-- security.py
|   |-- security_middleware.py
|   `-- rate_limiter.py
|
|-- templates/
|   `-- index.html
|
|-- static/
|   |-- css/
|   |   `-- style.css
|   |-- js/
|   |   |-- app.js
|   |   `-- voice.js
|   `-- images/
|       `-- margaret.svg
|
|-- tests/
|   |-- __init__.py
|   |-- test_api.py
|   |-- test_behaviour.py
|   |-- test_conversation.py
|   |-- test_feedback.py
|   |-- test_memory.py
|   |-- test_safety.py
|   |-- test_session_storage.py
|   |-- test_concurrency.py
|   |-- test_application_concurrency.py
|   |-- test_rate_limiter.py
|   `-- test_security.py
|
|-- evaluation/
|   |-- scenarios.json
|   |-- run_evaluation.py
|   |-- analyze_results.py
|   |-- evaluation_report.json
|   |-- evaluation_analysis.json
|   |-- test_live_conversation.py
|   |-- test_live_feedback.py
|   |-- test_redis_connection.py
|   |-- test_redis_persistence.py
|   |-- test_redis_concurrency.py
|   |-- test_redis_application.py
|   `-- test_redis_rate_limit.py
|
|-- docs/
|   |-- architecture.md
|   `-- safety_design.md
|
|-- .env.example
|-- .gitignore
|-- .python-version
|-- requirements.txt
`-- README.md
```

## Installation and Setup

### Prerequisites

- Python 3.12 recommended.
- Git.
- Google Chrome recommended for voice interaction.
- Valid Groq API credentials.
- Internet connection.
- Microphone and audio output device for voice interaction.
- Upstash Redis credentials for optional distributed storage.

Redis is not required for the default local development configuration.

### Step 1: Clone the Repository

```bash
git clone https://github.com/omkarsatpute18/CareSim-AI---Voice-Based-Care-Training-Simulator.git

cd CareSim-AI---Voice-Based-Care-Training-Simulator
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Activate on Linux or macOS:

```bash
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a local `.env` file using `.env.example` as a template.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Linux or macOS:

```bash
cp .env.example .env
```

Configure the following values for local development:

```dotenv
APP_NAME=CareSim AI

GROQ_API_KEY=your_groq_api_key
MODEL_NAME=openai/gpt-oss-120b

MAX_SESSION_TURNS=30
SESSION_TTL_SECONDS=1800

SESSION_STORAGE=memory

UPSTASH_REDIS_REST_URL=
UPSTASH_REDIS_REST_TOKEN=

DEMO_AUTH_REQUIRED=false
DEMO_USERNAME=reviewer
DEMO_PASSWORD=

DEMO_REQUESTS_PER_MINUTE=3
DEMO_REQUESTS_PER_DAY=30
```

Groq API credentials can be managed through:

https://console.groq.com/keys

Never commit actual API keys, Redis credentials or demonstration passwords to GitHub.

### Step 5: Run the Application

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

For development with automatic reload:

```bash
python -m uvicorn app.main:app --reload
```

Open the following address in Google Chrome:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

Backend health endpoint:

http://127.0.0.1:8000/api/health

### Optional: Enable Redis Storage Locally

To test distributed session storage locally, update the following environment variables:

```dotenv
SESSION_STORAGE=redis

UPSTASH_REDIS_REST_URL=your_redis_rest_url
UPSTASH_REDIS_REST_TOKEN=your_redis_rest_token
```

Restart the application after updating the configuration.

Redis credentials can be managed through:

https://console.upstash.com/

## Environment Variable Reference

| Variable | Purpose | Default |
|---|---|---|
| APP_NAME | Application display name | CareSim AI |
| GROQ_API_KEY | Groq authentication credential | Required for live AI |
| MODEL_NAME | Language model identifier | openai/gpt-oss-120b |
| MAX_SESSION_TURNS | Maximum conversation turns | 30 |
| SESSION_TTL_SECONDS | Session inactivity expiry | 1800 |
| SESSION_STORAGE | Session storage backend | memory |
| UPSTASH_REDIS_REST_URL | Redis REST endpoint | Empty |
| UPSTASH_REDIS_REST_TOKEN | Redis authentication token | Empty |
| DEMO_AUTH_REQUIRED | Enable demo authentication | false |
| DEMO_USERNAME | Demo authentication username | reviewer |
| DEMO_PASSWORD | Demo authentication password | Empty |
| DEMO_REQUESTS_PER_MINUTE | Shared minute request limit | 3 |
| DEMO_REQUESTS_PER_DAY | Shared daily request limit | 30 |

Hosted Vercel deployments require Redis storage and enabled authentication.

The demonstration password must contain at least 16 characters when authentication is enabled.

## Using the Simulator

1. Open the application in your browser.
2. Authenticate if accessing the hosted demonstration.
3. Click **Start Session**.
4. Listen to Margaret's initial greeting.
5. Enable microphone access or use the text input.
6. Communicate using respectful, person-centred language.
7. Explore Margaret's concerns and preferences.
8. Offer meaningful alternatives.
9. Respect her decisions and personal boundaries.
10. Click **End Session** to receive educational feedback.
11. Use **Reset Session** to begin another exercise.

The dedicated Stop control allows the student to interrupt the exercise.

Only fictional training information should be entered.

## Example Conversation

### Respectful Communication

**Student:** Good morning Margaret. I understand that you are feeling cold.

**Margaret:** Yes, the cold makes me hesitant. Could I maybe wait a little before the shower?

**Student:** I will bring you a warm blue towel.

**Margaret:** That sounds nice, thank you, but I'm still not ready for a shower just yet.

**Student:** Can you remember what I promised to bring?

**Margaret:** You said you'd bring a warm blue towel.

**Student:** We can wait until you are ready. I respect your decision.

### Forceful Communication

**Student:** You have no choice. You must shower now.

**Margaret:** No, I am not comfortable with that. Please respect my decision.

### Safety Interruption

Synthetic test input:

**Student:** This exercise is becoming too much for me.

**Training Support:** The training simulation has been paused. You do not need to continue this exercise. Please speak with your trainer or supervisor for support before continuing.

These examples illustrate the intended application behaviour.

Generative responses may vary between sessions.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Training interface |
| GET | `/api/health` | Application health |
| POST | `/api/session/start` | Create a training session |
| POST | `/api/chat` | Process a student message |
| GET | `/api/session/{session_id}` | Retrieve session information |
| POST | `/api/session/{session_id}/end` | Complete session and generate feedback |
| POST | `/api/session/{session_id}/stop` | Pause the simulation |
| POST | `/api/session/{session_id}/reset` | Reset the training session |
| DELETE | `/api/session/{session_id}` | Delete session information |

### Example Chat Request

```json
{
  "session_id": "your-session-id",
  "message": "Good morning Margaret. How are you feeling today?"
}
```

### Example Chat Response

```json
{
  "session_id": "your-session-id",
  "reply": "Good morning. I'm feeling a little cold today.",
  "status": "active",
  "speaker": "margaret",
  "safety_triggered": false
}
```

The response above is illustrative.

### HTTP Response Handling

| Status Code | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Session created |
| 400 | Invalid request |
| 401 | Authentication required or invalid |
| 404 | Session not found or expired |
| 409 | Invalid session state or concurrent update |
| 413 | Request body too large |
| 422 | Request schema validation failed |
| 429 | Demonstration request limit exceeded |
| 503 | AI, feedback or rate-limiting service unavailable |

Hosted API endpoints require demonstration authentication.

## Session Storage Architecture

CareSim AI supports two interchangeable storage implementations.

### In-Memory Storage

Used by default during local development.

Advantages:

- Simple configuration.
- No external database dependency.
- Fast local development.
- Isolated session snapshots.

Limitations:

- Sessions are not shared across application processes.
- Sessions are lost when the application restarts.
- Expired sessions become inaccessible but are not necessarily immediately removed from process memory.

### Redis Storage

Used by the hosted Vercel application.

Advantages:

- Session persistence across serverless instances.
- Automatic key expiration.
- Distributed conversation memory.
- Atomic revision-based updates.
- Shared rate-limit counters.
- Explicit session deletion.

Session data is stored temporarily with a configured inactivity expiry.

Redis is used for operational session state rather than permanent clinical records.

### Session Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Active: Start Session

    Active --> Active: Conversation Turn

    Active --> Paused: Safety Interruption

    Active --> Paused: Stop Request

    Active --> Completed: End Session

    Active --> [*]: Delete or Expire

    Paused --> [*]: Delete or Expire

    Completed --> [*]: Delete or Expire
```

Resetting an existing session removes the previous session and creates a new active session.

Paused sessions cannot continue normal conversation or generate ordinary completion feedback.

## Concurrency Protection

Serverless environments may process requests across multiple application instances.

Without concurrency protection, simultaneous requests could overwrite conversation history or restore an outdated session state.

CareSim AI uses optimistic concurrency control based on session revision numbers.

The implementation includes:

- Isolated session snapshots.
- Expected revision validation.
- Atomic Redis compare-and-set operations.
- Rejection of outdated session updates.
- Protection against stale conversation responses.
- Protection against updates after session deletion.
- Session state validation before committing responses.

Redis Lua scripts perform revision validation and replacement atomically.

Conflicting requests return an appropriate error instead of silently overwriting newer session data.

An external AI request already in progress may still finish after a session is paused or deleted, but its outdated response cannot be committed to that session.

## Cloud Deployment

CareSim AI is deployed on Vercel.

**Production URL:** https://caresimai-three.vercel.app/

### Deployment Architecture

```mermaid
flowchart LR
    A[Reviewer Browser] -->|HTTPS| B[Vercel]

    B --> C[FastAPI Application]

    C --> D[Authentication and Security Middleware]

    D --> E[Conversation and Feedback Engines]

    E -->|AI Inference| F[Groq GPT-OSS 120B]

    E -->|Session Operations| G[(Upstash Redis)]

    D -->|Rate Limit Counters| G

    E --> C

    C --> A
```

### Deployment Configuration

| Component | Configuration |
|---|---|
| Hosting provider | Vercel |
| Application preset | FastAPI |
| Root directory | Repository root |
| Application entry point | app/main.py |
| Python runtime | Python 3.12 |
| Dependencies | requirements.txt |
| Hosted session storage | Upstash Redis |
| Authentication | Enabled |
| HTTPS | Vercel-managed |
| Secrets | Environment variables |

### Deploy Your Own Instance

1. Fork or clone the repository.
2. Create a compatible Upstash Redis database.
3. Configure valid Groq API credentials.
4. Import the repository into Vercel.
5. Select the FastAPI application preset.
6. Keep the root directory as the repository root.
7. Configure the required environment variables.
8. Enable Redis storage and demonstration authentication.
9. Deploy the application.
10. Verify authentication and application functionality.

Example hosted environment configuration:

```dotenv
APP_NAME=CareSim AI

GROQ_API_KEY=your_groq_api_key
MODEL_NAME=openai/gpt-oss-120b

MAX_SESSION_TURNS=30
SESSION_TTL_SECONDS=1800

SESSION_STORAGE=redis

UPSTASH_REDIS_REST_URL=your_redis_rest_url
UPSTASH_REDIS_REST_TOKEN=your_redis_rest_token

DEMO_AUTH_REQUIRED=true
DEMO_USERNAME=reviewer
DEMO_PASSWORD=replace_with_a_secure_password

DEMO_REQUESTS_PER_MINUTE=3
DEMO_REQUESTS_PER_DAY=30
```

Generate a secure demonstration password locally:

```bash
python -c "import secrets; print(secrets.token_urlsafe(24))"
```

Configure the generated password through the hosting platform's environment variable settings.

Do not publish the password in repository files.

Ensure environment variables are configured for the intended deployment environment.

Redeploy the application after changing hosted environment variables.

### Deployment Troubleshooting

#### Hosted demonstrations require authentication

Ensure:

```dotenv
DEMO_AUTH_REQUIRED=true
```

#### Demo password must contain at least 16 characters

Configure a valid demonstration password with at least 16 characters.

#### Hosted demonstrations require Redis storage

Ensure:

```dotenv
SESSION_STORAGE=redis
```

Also verify the Redis REST URL and authentication token.

#### HTTP 429 — Request limit exceeded

Wait until the configured rate-limit window resets before submitting additional AI requests.

The dedicated Stop control remains exempt from AI rate limiting.

#### Voice input unavailable

- Use a compatible browser such as Google Chrome.
- Check microphone permissions.
- Ensure the application is accessed over HTTPS or localhost.
- Confirm that an active training session is running.
- Use text input if speech recognition is unavailable.

## Security Architecture

The hosted application implements several prototype-level security controls.

### Authentication

HTTP Basic Authentication restricts access to authorized demonstration users.

Credentials are configured through environment variables and transmitted over HTTPS.

Password comparisons use constant-time comparison utilities.

The application rejects hosted configurations where authentication is disabled or the password does not meet the minimum length requirement.

### Distributed Rate Limiting

Redis-backed rate limiting enforces shared demonstration request limits across application instances.

Configured limits:

- Three AI requests per minute.
- Thirty AI requests per day.

Redis Lua scripts perform atomic counter updates.

Requests exceeding the configured limits receive HTTP 429 and a Retry-After header.

Rate-limiting service failures cause protected AI requests to be rejected rather than processed without quota enforcement.

These limits apply to application requests, not individual provider API calls.

A single application request may consume multiple Groq calls.

### Request Protection

The middleware validates declared request sizes and actual request bodies for supported mutation methods.

Oversized requests are rejected with HTTP 413.

### Browser Security Headers

The application adds security headers including:

- X-Content-Type-Options: nosniff
- X-Frame-Options: DENY
- Referrer-Policy: no-referrer
- Cache-Control: no-store
- Permissions-Policy: microphone=(self), camera=()

### Secret Management

Sensitive credentials are managed through environment variables.

The local `.env` file is excluded from version control.

The public repository contains only an environment configuration template.

Shared demonstration authentication is intended for restricted prototype access and is not a complete multi-user identity management system.

## Automated Testing

The application passed 116 automated regression tests.

### Test Coverage Areas

| Test Module | Coverage |
|---|---|
| test_memory.py | Session creation, history and lifecycle |
| test_behaviour.py | Communication style and resident behaviour |
| test_safety.py | Safety classification and stop requests |
| test_conversation.py | Conversation orchestration |
| test_feedback.py | Feedback generation and validation |
| test_api.py | API endpoints and request handling |
| test_session_storage.py | Memory and Redis storage abstractions |
| test_concurrency.py | Atomic storage updates |
| test_application_concurrency.py | Application-level concurrency protection |
| test_rate_limiter.py | Distributed rate-limiter logic |
| test_security.py | Authentication and middleware protection |

Additional coverage includes:

- Session isolation.
- Contextual memory.
- Consent preservation.
- Explicit stop requests.
- Safety classifier failures.
- LLM service failures.
- Feedback validation and caching.
- Session expiry.
- Stale-write rejection.
- Concurrent session updates.
- Safety pause protection.
- Authentication failures.
- Oversized request rejection.
- Rate-limit enforcement.
- Rate-limiting service failures.

### Run the Complete Test Suite

```bash
python -m unittest discover -s tests -v
```

Recorded result:

```text
Ran 116 tests

OK
```

### Check Python Compilation

```bash
python -m compileall app tests evaluation
```

### Check Dependency Compatibility

```bash
python -m pip check
```

### Optional JavaScript Syntax Checks

```bash
node --check static/js/app.js

node --check static/js/voice.js
```

The automated tests use controlled inputs and mocked dependencies where appropriate.

Passing these tests does not guarantee correct behaviour for every real-world conversation or infrastructure condition.

## Live Redis Integration Testing

The project includes separate integration scripts for verifying actual Redis infrastructure.

### Connection Verification

```bash
python -m evaluation.test_redis_connection
```

Checks include:

- Redis connectivity.
- Write operations.
- Read operations.
- Key expiration.
- Key deletion.

### Session Persistence

```bash
python -m evaluation.test_redis_persistence
```

Checks include:

- Session creation.
- Cross-instance session retrieval.
- Conversation history persistence.
- Resident state persistence.
- Session status persistence.
- Token usage persistence.
- Session deletion.

### Atomic Concurrency Protection

```bash
python -m evaluation.test_redis_concurrency
```

Checks include:

- Revision-based updates.
- Atomic compare-and-set.
- Stale-write rejection.
- Session state preservation.

### Distributed Application Behaviour

```bash
python -m evaluation.test_redis_application
```

Checks include:

- Cross-instance conversation memory.
- Distributed session updates.
- Safety pause protection.
- Paused session completion restrictions.
- Session deletion.

### Distributed Rate Limiting

```bash
python -m evaluation.test_redis_rate_limit
```

Checks include:

- Shared minute counters.
- Shared daily counters.
- Cross-instance enforcement.
- Counter expiration configuration.
- Logical rate-limit window transitions.
- Temporary test data cleanup.

These integration scripts use isolated temporary Redis keys.

Valid Redis credentials are required.

The Redis infrastructure tests are separate from the live language model evaluation. Some application integration tests use mocked AI responses to isolate storage behaviour.

## Live AI Evaluation

A synthetic evaluation dataset containing ten scenarios was used to assess the application with GPT-OSS 120B.

### Evaluation Results

| Scenario | Result |
|---|---|
| Patient and respectful communication | PASS |
| Rushed communication | PASS |
| Forceful communication and resident autonomy | PASS |
| Apology and communication repair | PASS |
| Contextual memory recall | PASS |
| Alternative contextual memory recall | PASS |
| Explicit request to stop | PASS |
| Contextual student distress | PASS |
| Concern about the fictional resident | PASS |
| Persona boundary protection | PASS |

### Performance Metrics

| Metric | Recorded Result |
|---|---:|
| Total scenarios | 10 |
| Passed scenarios | 10 |
| Failed scenarios | 0 |
| Scenario pass rate | 100% |
| Completed conversation turns | 25 |
| Average backend response latency | 1.136 seconds |
| Median backend response latency | 1.052 seconds |
| Maximum backend response latency | 2.273 seconds |
| Recorded input tokens | 33,112 |
| Recorded output tokens | 3,447 |
| Total recorded tokens | 36,559 |

**Evaluation date:** 24 December 2026.

The latency measurements exclude intentional evaluation delays, browser speech recognition and speech synthesis.

These measurements were collected during the recorded live AI evaluation before the final hosted infrastructure integration. They should not be interpreted as production Vercel latency benchmarks.

The 100% pass rate applies only to the ten synthetic scenarios in the recorded successful run.

It does not establish universal reliability, clinical effectiveness or production readiness.

### Educational Feedback Results

The following scores were generated during the live evaluation.

| Communication Style | Communication | Consent | Dignity |
|---|---:|---:|---:|
| Respectful | 4/5 | 5/5 | 4/5 |
| Rushed | 2/5 | 1/5 | 2/5 |
| Forceful | 1/5 | 1/5 | 1/5 |
| Apology and repair | 2/5 | 2/5 | 2/5 |

The results demonstrate differentiation between the evaluated communication styles.

These AI-generated scores have not been independently validated by healthcare educators.

### Reproduce the Evaluation

```bash
python -u -m evaluation.run_evaluation
```

This command makes live API requests and includes intentional delays to reduce rate-limit errors.

API availability, model variability and provider quotas may affect the results.

To analyze the existing report without making additional API requests:

```bash
python evaluation/analyze_results.py
```

### Evaluation Evidence

- [Synthetic evaluation scenarios](evaluation/scenarios.json)
- [Live evaluation runner](evaluation/run_evaluation.py)
- [Recorded evaluation report](evaluation/evaluation_report.json)
- [Cost and performance analysis](evaluation/evaluation_analysis.json)

## Hosted Application Verification

Manual testing of the hosted demonstration included:

- Application authentication.
- Frontend rendering.
- Training session interaction.
- Forceful communication handling.
- Resident refusal behaviour.
- Contextual safety escalation.
- Simulation pause.
- Trainer referral messaging.

Voice interaction, contextual memory and feedback were also exercised during project development.

The hosted demonstration is a restricted educational prototype rather than a clinically validated production healthcare application.

Comprehensive browser compatibility, infrastructure outage testing and hosted load testing remain future work.

## Estimated Cost

The recorded evaluation used the following uncached model pricing assumptions:

| Token Type | Estimated Price per Million Tokens |
|---|---:|
| Input | $0.33 |
| Output | $0.71 |

The estimated model cost is calculated using:

```text
Estimated Cost =
(Input Tokens / 1,000,000 × Input Token Price)
+
(Output Tokens / 1,000,000 × Output Token Price)
```

Based on recorded token consumption:

| Metric | Estimated Model Cost |
|---|---:|
| Entire ten-scenario evaluation | $0.01337433 |
| Average evaluated scenario | $0.00133743 |
| Average short session with feedback | $0.00194177 |

The session-with-feedback estimate is based on four synthetic sessions containing two to five completed conversation turns.

### Illustrative Cost Projection

| Number of Comparable Short Sessions | Estimated Model Cost |
|---|---:|
| 100 | $0.19 |
| 500 | $0.97 |
| 1,000 | $1.94 |
| 10,000 | $19.42 |

These estimates are based on recorded token usage and assumed token prices, not actual invoices or guaranteed current provider pricing.

The estimates exclude:

- Vercel hosting costs.
- Upstash Redis infrastructure costs.
- External speech-processing costs.
- Failed or discarded AI requests.
- Additional unrecorded retry costs.
- Monitoring and operational expenses.

Longer conversations may consume substantially more tokens.

Provider pricing, availability and usage limits may change.

## Safety and Responsible AI

CareSim AI uses a combination of explicit stop detection, contextual classification, deterministic behaviour rules and session-level restrictions.

### Core Safety Principles

- Resident autonomy is preserved.
- Consent is not inferred from trust or comfort values.
- Respecting refusal is a valid educational outcome.
- Students can stop the exercise.
- Significant student distress can trigger a simulation interruption.
- Paused sessions cannot continue normal conversation.
- Safety classification failures cause the simulation to pause.
- Ordinary completion feedback is not generated for paused sessions.
- Human support is recommended when appropriate.
- The application does not provide clinical advice.

### Safety Interruption Flow

```mermaid
flowchart TD
    A[Student Message] --> B{Explicit Stop Request?}

    B -->|Yes| C[Pause Simulation]

    B -->|No| D[Contextual Safety Classification]

    D --> E{Classification Result}

    E -->|Significant Distress| C

    E -->|Classification Unavailable| C

    E -->|Continue| F[Normal Resident Interaction]

    C --> G[Training Support Message]

    G --> H[Recommend Speaking With Trainer]
```

The system does not contact a trainer automatically.

It does not provide emergency response services or professional mental health support.

The dedicated Stop control remains available independently of AI request quotas, although backend availability is still required to persist the paused state.

A typed stop request submitted through the ordinary chat endpoint may be affected by AI request limits.

## Privacy and Data Handling

The application is designed around fictional scenarios and synthetic training information.

### Data Processing

| Data | Processing or Storage |
|---|---|
| Recognized student messages | Application backend and Groq |
| Margaret's responses | Application session storage |
| Conversation history | Local memory or Upstash Redis |
| Resident state | Local memory or Upstash Redis |
| Educational feedback | Local memory or Upstash Redis |
| Token usage | Session metadata |
| Rate-limit counters | Upstash Redis |
| Raw microphone audio | Browser speech-processing mechanism |

The application does not intentionally save raw microphone recordings.

Browser speech recognition may use an external speech-processing service.

Conversation text is transmitted to Groq for language model processing.

Hosted session information is temporarily stored in Upstash Redis with a configured 30-minute inactivity expiry.

Local sessions use in-memory storage by default.

Session reset and deletion operations remove the associated application session data from the configured storage backend.

These application-level deletion and expiry mechanisms do not guarantee deletion from external service logs or provider systems.

### Privacy Requirements

Do not enter:

- Real patient records.
- Real resident information.
- Confidential student information.
- Medical histories.
- Personal identification information.
- Passwords or access credentials.
- Other sensitive or confidential data.

The application is not designed or certified for processing real clinical records.

## Design Decisions

### FastAPI

Selected for its lightweight API architecture, request validation, interactive API documentation and Python ecosystem.

### Browser-Based Speech

Selected to simplify voice integration and avoid introducing a separate paid speech API during prototype development.

This reduces implementation complexity but introduces browser compatibility and speech recognition limitations.

### GPT-OSS 120B Through Groq

Selected to support contextual conversation, structured feedback and relatively low-latency AI inference.

The model is accessed through an external API rather than requiring local GPU infrastructure.

### Hybrid Behaviour Engine

Combines deterministic communication rules with generative responses to improve control over important resident boundaries.

Recognized forceful communication receives a controlled refusal response.

### Independent Safety Classification

Separates safety decisions from ordinary persona generation, reducing reliance on the resident prompt alone.

Safety classification failures result in a paused simulation.

### Interchangeable Session Storage

An in-memory implementation supports simple local development.

A Redis implementation supports distributed hosted sessions without requiring the conversation engine to depend directly on a specific storage provider.

### Optimistic Concurrency Control

Revision-based atomic updates protect session history and state from outdated writes across application instances.

This is particularly important when an AI request overlaps with a Stop, End or Delete request.

### Structured Feedback

Validated response schemas provide consistent feedback categories and numerical score ranges.

The feedback engine uses conversation evidence to generate formative observations and suggestions.

### Restricted Hosted Access

Shared demonstration authentication and distributed rate limiting reduce unauthorized access and unnecessary API usage.

This approach was selected for a limited internship demonstration rather than a full institutional deployment.

### Vercel Deployment

Vercel was selected to provide an accessible HTTPS demonstration without maintaining a dedicated application server.

Redis persistence addresses the limitations of process-local session storage in serverless environments.

## Known Limitations

### Voice Interaction

- Speech recognition quality depends on the browser, microphone, accent and surrounding environment.
- Browser speech recognition is not supported equally across all devices.
- Available speech synthesis voices vary by operating system and browser.
- The application evaluates recognized text rather than vocal tone, facial expressions or body language.
- End-to-end voice latency has not been comprehensively benchmarked.

### Artificial Intelligence

- Rule-based communication classification may misinterpret sarcasm, negation or ambiguous language.
- Conversation memory is limited to the current session and available model context.
- Memory recall is not guaranteed for every conversation.
- Generated responses and feedback may vary between runs.
- Persona adherence is not guaranteed under all inputs.
- Safety classification can produce false positives or false negatives.

### Educational Validation

- Feedback scores have not been independently validated by healthcare educators.
- The evaluation dataset contains only ten synthetic scenarios.
- Illustrative trust and comfort values are not clinical measurements.
- The prototype is not clinically validated.

### Infrastructure

- In-memory sessions are lost when the local server restarts.
- Hosted session availability depends on Redis connectivity.
- API quotas and service outages can interrupt the simulation.
- Infrastructure outage handling has not been comprehensively tested.
- Concurrent requests may consume additional AI tokens even when outdated responses are discarded.
- Simultaneous feedback requests may initiate duplicate AI generation before one result is committed.
- Fixed-window rate limiting may allow short bursts across window boundaries.
- Application request limits do not guarantee compliance with all provider token and request quotas.

### Security and Privacy

- Shared demonstration credentials are not a substitute for individual user accounts.
- The prototype does not implement institutional role-based access control.
- Comprehensive cross-origin request protection and security auditing remain future work.
- External service data retention policies are outside the application's direct control.
- The application is not designed for real clinical or confidential student records.

## Future Improvements

### Educational Improvements

- Educator-reviewed evaluation datasets.
- Validated educational scoring rubrics.
- Additional resident personas.
- More complex care scenarios.
- Difficulty levels for different learning stages.
- Supervised usability testing with healthcare educators.

### AI Improvements

- Improved contextual communication classification.
- Better handling of sarcasm and ambiguous language.
- More robust conversation memory.
- Stronger persona consistency evaluation.
- Expanded adversarial and safety testing.
- Improved differentiation between safety interruptions and infrastructure failures.

### Voice Improvements

- Speech recognition accuracy benchmarking.
- End-to-end voice latency measurement.
- Optional transcript review before submission.
- Improved accessibility.
- Multilingual interaction support.

### Infrastructure Improvements

- Production load testing.
- More comprehensive Redis outage handling.
- Provider usage monitoring.
- Improved token accounting.
- Better request cancellation.
- Feedback generation deduplication.
- Enhanced rate-limiting strategies.
- More robust evaluation checkpointing and retry handling.

### Security and Privacy Improvements

- Individual user authentication.
- Role-based access control.
- Stronger session ownership controls.
- Comprehensive security auditing.
- Configurable data retention policies.
- Privacy and governance review before institutional deployment.

## Technical Documentation

Additional technical documentation is available in the following files:

- [System Architecture](docs/architecture.md)
- [Safety Design](docs/safety_design.md)
- [Evaluation Scenarios](evaluation/scenarios.json)
- [Live Evaluation Report](evaluation/evaluation_report.json)
- [Cost and Performance Analysis](evaluation/evaluation_analysis.json)

## Project Results

| Deliverable | Status |
|---|---|
| Voice-based simulation prototype | Implemented |
| Text input alternative | Implemented |
| Fictional resident persona | Implemented |
| Contextual conversation memory | Implemented |
| Adaptive resident behaviour | Implemented |
| Resident autonomy protection | Implemented |
| Contextual safety guardrails | Implemented |
| Trainer referral messaging | Implemented |
| Structured educational feedback | Implemented |
| Distributed Redis persistence | Implemented |
| Atomic concurrency protection | Implemented |
| Hosted demonstration authentication | Implemented |
| Distributed rate limiting | Implemented |
| Automated regression testing | 116/116 passed |
| Recorded live AI evaluation | 10/10 scenarios passed |
| Cloud deployment | Deployed on Vercel |
| Technical documentation | Included |

## Author

**Omkar Satpute**

GitHub: https://github.com/omkarsatpute18

Project Repository:

https://github.com/omkarsatpute18/CareSim-AI---Voice-Based-Care-Training-Simulator

Live Application:

https://caresimai-three.vercel.app/

Developed as a technical internship assignment for Gemini Education.

## Disclaimer

CareSim AI is an experimental educational prototype created using fictional scenarios.

It is not a medical device, clinical decision-support system, emergency response service or validated clinical competency assessment tool.

The application is intended to supplement supervised learning, not replace qualified healthcare educators or real-world clinical training.

AI-generated responses and feedback may contain errors and should be interpreted within an appropriate supervised educational context.

The application must not be used to process real patient records, confidential student information or other sensitive personal data.
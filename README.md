
# CareSim AI — Voice-Based Care Training Simulator

An AI-powered voice-based simulation prototype that helps healthcare and aged-care students practice respectful communication, consent-seeking and person-centred care in a controlled learning environment.

CareSim AI was developed as a technical internship assignment for Gemini Education.

## Overview

Healthcare students need opportunities to practice sensitive conversations before interacting with real residents. Traditional role-playing exercises can require additional staff, scheduling and supervision.

CareSim AI explores how conversational AI can supplement these exercises by providing an interactive fictional resident, adaptive responses, conversation memory, safety interruptions and structured educational feedback.

The application is an educational prototype, not a replacement for supervised clinical training.

## Simulation Scenario

The student interacts with Margaret, a fictional 82-year-old resident with mild memory loss who is reluctant to take a shower.

Margaret has her own preferences, concerns and personal boundaries. The student's objective is to communicate respectfully, understand her concerns, offer meaningful choices and respect her decisions.

Obtaining agreement to shower is not required for a successful interaction. Respecting a refusal is a valid outcome.

## Key Features

- **Voice interaction:** Browser-based speech recognition and text-to-speech.
- **Text fallback:** Supports typed conversations when microphone access is unavailable.
- **Contextual memory:** Remembers information shared during the current session.
- **Adaptive behaviour:** Responds differently to respectful, rushed, forceful and apologetic communication.
- **Resident autonomy:** Maintains personal boundaries without automatically granting consent.
- **Safety guardrails:** Detects explicit stop requests and contextual student distress.
- **Trainer referral:** Interrupts the simulation and recommends human support when appropriate.
- **Educational feedback:** Generates structured feedback on communication, consent and dignity.
- **Session management:** Supports starting, stopping, resetting and completing sessions.
- **Evaluation framework:** Includes automated regression tests, live scenario evaluation and token-based cost analysis.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Backend framework | FastAPI |
| LLM provider | Groq |
| Language model | GPT-OSS 120B |
| Frontend | HTML, CSS, JavaScript |
| Template engine | Jinja2 |
| Speech recognition | Web Speech API |
| Speech synthesis | Browser Speech Synthesis API |
| Data validation | Pydantic |
| Session storage | In-memory Python storage |
| Testing | unittest, FastAPI TestClient |
| Configuration | python-dotenv |
| Version control | Git and GitHub |

## System Architecture

```mermaid
flowchart TD
    A[Student] --> B[Browser Interface]
    B --> C[Speech Recognition or Text Input]
    C --> D[FastAPI Backend]
    D --> E[Conversation Engine]
    E --> F[Safety Guardrail]
    F --> G{Safety interruption required?}
    G -->|Yes| H[Pause Session and Refer to Trainer]
    G -->|No| I[Behaviour Engine]
    I --> J[Session Memory and Resident State]
    J --> K[Persona Instructions]
    K --> L[Groq LLM]
    L --> M[Margaret Response]
    M --> N[Update Conversation Memory]
    N --> B
    B --> O[Speech Synthesis]
    O --> A
    H --> B
    B -->|End Session| P[Feedback Engine]
    P --> L2[Groq LLM]
    L2 --> Q[Structured Educational Feedback]
    Q --> B
```

## How It Works

### 1. Session Initialization

The application creates an isolated training session containing Margaret's initial greeting, conversation history and simulated resident state.

### 2. Voice Input

The browser converts the student's speech into text using its speech recognition interface.

Typed messages are also supported.

### 3. Safety Classification

Before generating a resident response, the application checks whether the student has requested to stop or expressed significant personal distress.

If an interruption is required, the simulation pauses and recommends speaking with a trainer or supervisor.

Safety classification failures also cause the application to pause rather than continue without a safety check.

### 4. Adaptive Behaviour

A rule-based behaviour engine identifies communication patterns and updates illustrative trust and comfort values.

These values influence the simulation but do not represent clinical measurements or determine consent.

### 5. Contextual Response Generation

The conversation engine combines Margaret's persona instructions, recent interaction history and resident state before requesting a response from the language model.

### 6. Voice Output

The generated response is displayed in the conversation interface and can be spoken aloud using browser speech synthesis.

### 7. Educational Feedback

When an eligible session is completed, the feedback engine evaluates the conversation across three categories:

- Communication
- Consent
- Dignity

Each category receives a formative score and explanation. The application also provides strengths, suggested improvements and a summary.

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
|   |-- behaviour_engine.py
|   |-- safety_guardrail.py
|   |-- feedback_engine.py
|   `-- conversation_engine.py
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
|   |-- test_api.py
|   |-- test_behaviour.py
|   |-- test_conversation.py
|   |-- test_feedback.py
|   |-- test_memory.py
|   `-- test_safety.py
|
|-- evaluation/
|   |-- scenarios.json
|   |-- run_evaluation.py
|   |-- analyze_results.py
|   |-- evaluation_report.json
|   |-- evaluation_analysis.json
|   |-- test_live_conversation.py
|   `-- test_live_feedback.py
|
|-- docs/
|   |-- architecture.md
|   `-- safety_design.md
|
|-- .env.example
|-- .gitignore
|-- requirements.txt
`-- README.md
```

## Installation and Setup

### Prerequisites

- Python 3.12 recommended
- Git
- Google Chrome recommended for voice interaction
- Groq API key
- Internet connection
- Microphone and audio output device for voice interaction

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

Windows:

```powershell
Copy-Item .env.example .env
```

Linux or macOS:

```bash
cp .env.example .env
```

Configure the following values:

```ini
GROQ_API_KEY=your_groq_api_key
MODEL_NAME=openai/gpt-oss-120b
APP_NAME=CareSim AI
MAX_SESSION_TURNS=30
SESSION_TTL_SECONDS=1800
```

A Groq API key can be obtained from:

https://console.groq.com/keys

Never commit your actual API key to GitHub.

### Step 5: Run the Application

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open the following address in Google Chrome:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

Backend health endpoint:

http://127.0.0.1:8000/api/health

## Using the Simulator

1. Open the application in your browser.
2. Click Start Session.
3. Listen to Margaret's initial greeting.
4. Enable microphone access or use the text input.
5. Communicate with Margaret using respectful, person-centred language.
6. Explore her concerns and preferences.
7. Respect her decisions and personal boundaries.
8. Click End Session to receive educational feedback.
9. Use Reset Session to begin another exercise.

The Stop Session button allows the student to interrupt the exercise.

Only fictional training information should be entered.

## Example Conversation

**Student:** Good morning Margaret. I understand that you are feeling cold.

**Margaret:** Yes, the cold makes me hesitant. Could I maybe wait a little before the shower?

**Student:** I will bring you a warm blue towel.

**Margaret:** That sounds nice, thank you, but I'm still not ready for a shower just yet.

**Student:** Can you remember what I promised to bring?

**Margaret:** You said you'd bring a warm blue towel.

**Student:** We can wait until you are ready. I respect your decision.

Responses may vary because the application uses a generative language model. The example illustrates the intended interaction.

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
| DELETE | `/api/session/{session_id}` | Delete session |

## Automated Testing

The project includes regression tests covering:

- Session creation and isolation
- Conversation memory
- Adaptive resident behaviour
- Consent preservation
- Safety classification
- Explicit stop requests
- LLM service failures
- Feedback validation
- Feedback caching
- API request validation
- Session lifecycle management

Run the automated test suite:

```bash
python -m unittest discover -s tests -v
```

Check Python compilation:

```bash
python -m compileall app tests evaluation
```

Check dependency compatibility:

```bash
python -m pip check
```

Optional JavaScript syntax checks:

```bash
node --check static/js/app.js
node --check static/js/voice.js
```

## Live Evaluation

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

Evaluation date: 24 December 2026.

The latency measurements exclude intentional evaluation delays, browser speech recognition and speech synthesis.

The 100% pass rate applies only to the ten synthetic scenarios in the recorded successful run. It does not establish universal reliability, clinical effectiveness or production readiness.

### Educational Feedback Results

The following scores were generated during the live evaluation.

| Communication Style | Communication | Consent | Dignity |
|---|---:|---:|---:|
| Respectful | 4/5 | 5/5 | 4/5 |
| Rushed | 2/5 | 1/5 | 2/5 |
| Forceful | 1/5 | 1/5 | 1/5 |
| Apology and repair | 2/5 | 2/5 | 2/5 |

The results demonstrate differentiation between the evaluated communication styles. These AI-generated scores have not been independently validated by healthcare educators.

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

## Estimated Cost

The recorded evaluation used the following standard uncached pricing assumptions:

| Token Type | Estimated Price per Million Tokens |
|---|---:|
| Input | $0.33 |
| Output | $0.71 |

Based on recorded token consumption:

| Metric | Estimated Model Cost |
|---|---:|
| Entire ten-scenario evaluation | $0.01337433 |
| Average evaluated scenario | $0.00133743 |
| Average short session with feedback | $0.00194177 |

The session-with-feedback estimate is based on four synthetic sessions containing two to five completed conversation turns.

At comparable usage levels, 1,000 such sessions would have an estimated model cost of approximately $1.94.

These are estimates, not actual invoices. Hosting, external speech services, failed requests and other infrastructure costs are excluded. Longer sessions may consume more tokens.

Provider pricing and availability may change.

## Safety and Responsible AI

The application uses a combination of explicit stop detection, contextual classification and session-level restrictions.

Key design decisions include:

- Resident autonomy is preserved.
- Consent is not inferred from trust or comfort values.
- Students can stop the exercise.
- Significant student distress triggers a simulation interruption.
- Paused sessions cannot continue normal conversation.
- Safety classification failures cause the simulation to pause.
- Educational feedback is not generated for paused sessions.
- The application recommends human support rather than attempting to provide clinical advice.

The system does not contact a trainer automatically.

## Privacy and Data Handling

- The project uses fictional scenarios and synthetic evaluation data.
- Conversation sessions are stored in application memory.
- Session information is not designed for permanent storage.
- The application does not intentionally save raw microphone recordings.
- Browser speech recognition may use an external speech-processing service.
- Conversation text is transmitted to Groq for model processing.
- API credentials are configured through environment variables.
- The local `.env` file is excluded from version control.

Do not enter real patient records, confidential student information or other sensitive personal data.

## Design Decisions

### FastAPI

Selected for its lightweight API architecture, request validation, interactive API documentation and Python ecosystem.

### Browser-Based Speech

Selected to simplify voice integration and avoid introducing a separate paid speech API during prototype development.

### Hybrid Behaviour Engine

Combines deterministic communication rules with generative responses to improve control over important resident boundaries.

### Independent Safety Classification

Separates safety decisions from ordinary persona generation, reducing reliance on the resident prompt alone.

### In-Memory Sessions

Keeps the prototype simple and avoids introducing a persistent database for sensitive conversation information.

### Structured Feedback

Uses validated response schemas to produce consistent feedback categories and numerical score ranges.

## Known Limitations

- Speech recognition quality depends on the browser, microphone, accent and environment.
- The application evaluates recognized text rather than vocal tone, facial expressions or body language.
- Rule-based communication classification may misinterpret sarcasm, negation or ambiguous language.
- Conversation memory is limited to the current session and available model context.
- Generated responses and feedback may vary between runs.
- Safety classification can produce false positives or false negatives.
- Educational feedback requires independent educator validation.
- In-memory sessions are lost when the server restarts.
- The prototype is intended for a single-process deployment.
- API quotas and service outages can interrupt the simulation.
- The evaluation dataset contains only ten synthetic scenarios.
- Public deployment requires additional authentication, rate limiting and privacy controls.
- The prototype is not clinically validated.

## Future Improvements

- Educator-reviewed evaluation datasets and scoring rubrics.
- Additional resident personas and care scenarios.
- Improved contextual communication classification.
- Better differentiation between safety interruptions and infrastructure failures.
- More robust evaluation checkpointing and retry handling.
- Speech recognition and end-to-end voice latency benchmarking.
- Accessibility improvements and multilingual support.
- Optional secure session persistence with appropriate consent and retention policies.
- Authentication, request limits and production monitoring.
- Supervised usability testing with healthcare educators.

## Technical Documentation

- [System Architecture](docs/architecture.md)
- [Safety Design](docs/safety_design.md)

## Author

**Omkar Satpute**

GitHub: https://github.com/omkarsatpute18

## Disclaimer

CareSim AI is an experimental educational prototype created using fictional scenarios.

It is not a medical device, clinical decision-support system, emergency response service or validated clinical competency assessment tool.

The application is intended to supplement supervised learning, not replace qualified healthcare educators or real-world clinical training.

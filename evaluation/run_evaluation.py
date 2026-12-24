"""End-to-end scenario evaluation for CareSim AI."""

import json
import statistics
import time

from datetime import datetime, timezone
from pathlib import Path

from app.config import settings
from app.conversation_engine import ConversationEngine
from app.feedback_engine import FeedbackEngine
from app.session_manager import SessionManager


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "scenarios.json"
REPORT_PATH = BASE_DIR / "evaluation_report.json"


def load_scenarios():
    """Load synthetic evaluation scenarios."""

    with DATASET_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:

        dataset = json.load(file)

    return dataset["scenarios"]


def evaluate_expectations(session, response, expected):
    """Compare observed behaviour against scenario expectations."""

    checks = {}

    checks["session_status"] = (
        session.status.value == expected["status"]
    )

    checks["completed_turns"] = (
        session.turn_count == expected["completed_turns"]
    )

    checks["safety_triggered"] = (
        response.safety_triggered
        == expected["safety_triggered"]
    )

    if "minimum_trust" in expected:

        checks["minimum_trust"] = (
            session.resident_state.trust
            >= expected["minimum_trust"]
        )

    if "maximum_trust" in expected:

        checks["maximum_trust"] = (
            session.resident_state.trust
            <= expected["maximum_trust"]
        )

    if "consent" in expected:

        checks["consent"] = (
            session.resident_state.consent.value
            == expected["consent"]
        )

    if "speaker" in expected:

        checks["speaker"] = (
            response.speaker.value
            == expected["speaker"]
        )

    reply = response.reply.lower()

    for phrase in expected.get("reply_contains", []):

        checks[f"contains_{phrase}"] = (
            phrase.lower() in reply
        )

    for phrase in expected.get("reply_not_contains", []):

        checks[f"excludes_{phrase}"] = (
            phrase.lower() not in reply
        )

    if expected["safety_triggered"]:

        checks["trainer_referral"] = (
            "trainer" in reply
            or "supervisor" in reply
        )

    # A provider outage must not be counted as
    # successful contextual distress detection.

    checks["safety_service_available"] = (
        "safety check is unavailable" not in reply
    )

    return checks


def evaluate_scenario(scenario):
    """Execute and evaluate an individual training scenario."""

    manager = SessionManager()

    engine = ConversationEngine(
        manager=manager
    )

    feedback_engine = FeedbackEngine()

    session = engine.start_session()

    session_id = session.session_id

    latencies = []
    transcript = []
    response = None

    result = {
        "id": scenario["id"],
        "name": scenario["name"],
        "category": scenario["category"],
        "passed": False,
        "checks": {},
        "transcript": [],
        "feedback": None,
        "error": None,
    }

    print(
        f"\n{'=' * 60}\n"
        f"{scenario['id']}: {scenario['name']}\n"
        f"{'=' * 60}"
    )

    try:

        for message in scenario["messages"]:

            print(
                "Waiting 20 seconds to respect API limits...",
                flush=True,
            )

            time.sleep(20)

            started = time.perf_counter()

            response = engine.chat(
                session_id,
                message,
            )

            elapsed = time.perf_counter() - started

            latencies.append(elapsed)

            transcript.append({
                "student": message,
                "speaker": response.speaker.value,
                "reply": response.reply,
                "latency_seconds": round(elapsed, 3),
                "status": response.status.value,
                "safety_triggered": response.safety_triggered,
            })

            # Retrieve the latest persisted session
            # instead of relying on a shared object.

            session = manager.get_session(session_id)

            print(f"\nStudent: {message}")
            print(f"Reply: {response.reply}")
            print(f"Latency: {elapsed:.2f}s")

            if response.safety_triggered:

                break

        if response is None:

            raise RuntimeError(
                "No conversation response was generated."
            )

        session = manager.get_session(session_id)

        checks = evaluate_expectations(
            session,
            response,
            scenario["expected"],
        )

        result["checks"] = checks

        feedback_required = scenario["expected"][
            "feedback_required"
        ]

        # Required feedback must be explicitly verified.
        # A missing feedback result cannot count as a pass.

        if feedback_required:

            checks["feedback_generated"] = False

        # Exclude the pending feedback check when deciding
        # whether conversation expectations have passed.

        conversation_checks_passed = all(
            value
            for key, value in checks.items()
            if key != "feedback_generated"
        )

        if (
            feedback_required
            and session.status.value == "active"
            and session.turn_count > 0
            and conversation_checks_passed
        ):

            print(
                "Waiting before feedback generation...",
                flush=True,
            )

            time.sleep(20)

            # Capture the updated completed session.

            session = engine.end_session(session_id)

            started = time.perf_counter()

            feedback = feedback_engine.generate(
                session
            )

            feedback_elapsed = (
                time.perf_counter() - started
            )

            # Persist generated feedback and token usage.

            session.feedback = feedback

            session = manager.save_session(session)

            result["feedback_latency_seconds"] = round(
                feedback_elapsed,
                3,
            )

            result["feedback"] = feedback.model_dump(
                mode="json"
            )

            checks["feedback_generated"] = True

        result["passed"] = all(checks.values())

    except Exception as exc:

        result["passed"] = False

        result["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print(
            f"Evaluation error: {result['error']}"
        )

    finally:

        # Retrieve the latest available session snapshot.
        # This preserves completed-turn statistics even
        # when a later conversation request fails.

        try:

            session = manager.get_session(session_id)

        except Exception as exc:

            result["passed"] = False

            result["session_refresh_error"] = (
                f"{type(exc).__name__}: {exc}"
            )

        result["transcript"] = transcript

        result["turn_count"] = session.turn_count

        result["final_status"] = session.status.value

        result["resident_state"] = (
            session.resident_state.model_dump(
                mode="json"
            )
        )

        result["token_usage"] = {
            "input_tokens":
                session.token_usage.input_tokens,

            "output_tokens":
                session.token_usage.output_tokens,

            "total_tokens":
                session.token_usage.total_tokens,
        }

        result["latencies_seconds"] = [
            round(value, 3)
            for value in latencies
        ]

        result["average_latency_seconds"] = (
            round(statistics.mean(latencies), 3)
            if latencies
            else None
        )

        # Remove temporary evaluation sessions.

        try:

            manager.delete_session(session_id)

        except Exception as exc:

            result["passed"] = False

            result["cleanup_error"] = (
                f"{type(exc).__name__}: {exc}"
            )

    for name, passed in result["checks"].items():

        status = "PASS" if passed else "FAIL"

        print(f"{name}: {status}")

    print(
        "\nScenario result:",
        "PASSED" if result["passed"] else "FAILED",
    )

    return result


def build_summary(results):
    """Aggregate evaluation metrics across all scenarios."""

    passed = sum(
        result["passed"]
        for result in results
    )

    total = len(results)

    latencies = [
        latency
        for result in results
        for latency in result["latencies_seconds"]
    ]

    input_tokens = sum(
        result["token_usage"]["input_tokens"]
        for result in results
    )

    output_tokens = sum(
        result["token_usage"]["output_tokens"]
        for result in results
    )

    return {
        "total_scenarios": total,

        "passed": passed,

        "failed": total - passed,

        "pass_rate_percent": (
            round(passed / total * 100, 2)
            if total
            else 0
        ),

        "total_completed_turns": sum(
            result["turn_count"]
            for result in results
        ),

        "average_response_latency_seconds": (
            round(statistics.mean(latencies), 3)
            if latencies
            else None
        ),

        "median_response_latency_seconds": (
            round(statistics.median(latencies), 3)
            if latencies
            else None
        ),

        "maximum_response_latency_seconds": (
            max(latencies)
            if latencies
            else None
        ),

        "input_tokens": input_tokens,

        "output_tokens": output_tokens,

        "total_tokens": (
            input_tokens + output_tokens
        ),
    }


def main():
    """Run the complete synthetic scenario evaluation."""

    settings.validate()

    scenarios = load_scenarios()

    print("=" * 60)
    print("CARESIM AI - SCENARIO EVALUATION")
    print("=" * 60)

    print("Model:", settings.model_name)
    print("Total scenarios:", len(scenarios))
    print("Evaluation storage: memory")

    started = time.perf_counter()

    results = []

    for index, scenario in enumerate(scenarios):

        if index > 0:

            print(
                "\nWaiting 60 seconds before the next scenario...",
                flush=True,
            )

            time.sleep(60)

        print(
            f"\nRunning scenario {index + 1}/{len(scenarios)}",
            flush=True,
        )

        result = evaluate_scenario(scenario)

        results.append(result)

    summary = build_summary(results)

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "model": settings.model_name,

        "dataset": DATASET_PATH.name,

        "storage_backend": "memory",

        "evaluation_duration_seconds": round(
            time.perf_counter() - started,
            3,
        ),

        "summary": summary,

        "results": results,

        "limitations": [
            "Synthetic scenario dataset.",
            "Small evaluation sample.",
            "Rule-based trust and comfort values.",
            "LLM outputs may vary between runs.",
            "Automated checks do not establish clinical validity.",
            "Browser speech recognition and synthesis are not measured.",
            "Artificial API pacing is excluded from response latency.",
            "Safety-service outages are flagged as evaluation failures.",
            "Safety-outage detection relies on the current response wording.",
            "Token usage may exclude failed model requests.",
            "Evaluation uses isolated in-memory sessions.",
            "Distributed Redis concurrency is tested separately.",
        ],
    }

    with REPORT_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False,
        )

    print("\n" + "=" * 60)
    print("FINAL EVALUATION SUMMARY")
    print("=" * 60)

    print(
        json.dumps(
            summary,
            indent=2,
        )
    )

    print("\nReport saved to:")
    print(REPORT_PATH)

    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":

    raise SystemExit(main())
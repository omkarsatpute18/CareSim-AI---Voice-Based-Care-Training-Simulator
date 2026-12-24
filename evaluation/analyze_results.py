"""Analyze CareSim AI evaluation results and estimated costs."""

import json
from pathlib import Path
from statistics import mean


BASE_DIR = Path(__file__).resolve().parent

REPORT_PATH = BASE_DIR / "evaluation_report.json"
OUTPUT_PATH = BASE_DIR / "evaluation_analysis.json"

INPUT_PRICE = 0.33
OUTPUT_PRICE = 0.71


def calculate_cost(input_tokens, output_tokens):
    return (
        input_tokens * INPUT_PRICE
        + output_tokens * OUTPUT_PRICE
    ) / 1_000_000


def main():

    with REPORT_PATH.open("r", encoding="utf-8") as file:
        report = json.load(file)

    if report["model"] != "openai/gpt-oss-120b":
        raise ValueError("Unexpected evaluation model.")

    scenario_costs = []
    feedback_costs = []

    print("=" * 60)
    print("CARESIM AI - EVALUATION ANALYSIS")
    print("=" * 60)

    print("Model:", report["model"])

    for result in report["results"]:

        usage = result["token_usage"]

        cost = calculate_cost(
            usage["input_tokens"],
            usage["output_tokens"]
        )

        entry = {
            "id": result["id"],
            "name": result["name"],
            "passed": result["passed"],
            "completed_turns": result["turn_count"],
            "input_tokens": usage["input_tokens"],
            "output_tokens": usage["output_tokens"],
            "total_tokens": usage["total_tokens"],
            "average_latency_seconds":
                result["average_latency_seconds"],
            "feedback_generated":
                result["feedback"] is not None,
            "estimated_cost_usd": round(cost, 8)
        }

        scenario_costs.append(entry)

        print("\n" + "-" * 60)
        print(result["id"], result["name"])
        print("Passed:", result["passed"])
        print("Tokens:", usage["total_tokens"])
        print(f"Estimated cost: ${cost:.8f}")

        if result["feedback"] is not None:

            feedback_costs.append(cost)

            print("\nEducational feedback:")

            print(json.dumps(
                result["feedback"],
                indent=2,
                ensure_ascii=True
            ))

    summary = report["summary"]

    total_cost = calculate_cost(
        summary["input_tokens"],
        summary["output_tokens"]
    )

    analysis = {
        "model": report["model"],
        "evaluation_generated_at": report["generated_at"],

        "pricing": {
            "input_per_million_usd": INPUT_PRICE,
            "output_per_million_usd": OUTPUT_PRICE,
            "cached_input_discount_applied": False
        },

        "evaluation_summary": summary,

        "cost_summary": {
            "total_estimated_cost_usd":
                round(total_cost, 8),

            "average_scenario_cost_usd":
                round(total_cost / len(scenario_costs), 8),

            "sessions_with_feedback":
                len(feedback_costs),

            "average_session_with_feedback_cost_usd":
                round(mean(feedback_costs), 8)
                if feedback_costs else None
        },

        "scenario_costs": scenario_costs,

        "limitations": [
            "Estimated costs, not actual invoices.",
            "Pricing assumptions may change.",
            "Hosting and speech services excluded.",
            "Failed requests may not be fully recorded.",
            "Synthetic evaluation dataset.",
            "Not a clinically validated assessment."
        ]
    }

    with OUTPUT_PATH.open("w", encoding="utf-8") as file:
        json.dump(analysis, file, indent=2)

    print("\n" + "=" * 60)
    print("FINAL COST SUMMARY")
    print("=" * 60)

    print(json.dumps(
        analysis["cost_summary"],
        indent=2
    ))

    print("\nAnalysis saved to:", OUTPUT_PATH)


if __name__ == "__main__":
    main()
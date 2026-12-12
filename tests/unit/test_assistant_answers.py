from enterpriseiq.assistant.engine import answer_question


def test_assistant_answers_supported_questions(prepared_platform):
    questions = [
        "What was our procurement spend last month?",
        "Which suppliers have the highest delivery risk?",
        "Which warehouse has the most excess inventory?",
        "What is the gross margin by business location?",
        "Which purchase orders are overdue?",
        "Show the main procurement bottlenecks.",
        "Which invoices require manual review?",
        "Compare revenue and budget for Mannheim.",
    ]
    for question in questions:
        result = answer_question(question)
        assert result["answer"]
        assert result["metric_definition"]
        assert result["data_source"]
        assert result["assistant_type"] == "rule-based analytical assistant"

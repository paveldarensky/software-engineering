from src.api.problem_details import problem_detail
from src.api.app import create_app


def test_problem_details_fields():
    app = create_app()
    with app.app_context():
        response, status = problem_detail(
            502,
            "Payment Unavailable",
            "Payment service unavailable",
            "trace-1",
        )
        body = response.get_json()

    assert status == 502
    assert response.status_code == 502
    assert body["status"] == 502
    assert body["traceId"] == "trace-1"

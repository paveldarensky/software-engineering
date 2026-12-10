from flask import jsonify


def problem_detail(
    status: int,
    title: str,
    detail: str,
    trace_id: str,
    problem_type: str = "about:blank",
):
    response = jsonify(
        {
            "type": problem_type,
            "title": title,
            "status": status,
            "detail": detail,
            "traceId": trace_id,
        }
    )
    response.status_code = status
    response.content_type = "application/problem+json"
    return response

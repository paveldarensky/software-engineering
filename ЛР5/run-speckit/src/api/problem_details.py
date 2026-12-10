from flask import Response, jsonify


def problem_detail(status: int, title: str, detail: str, trace_id: str,
                   problem_type: str = "about:blank") -> tuple[Response, int]:
    body = {
        "type": problem_type,
        "title": title,
        "status": status,
        "detail": detail,
        "traceId": trace_id,
    }
    response = jsonify(body)
    response.status_code = status
    response.content_type = "application/problem+json"
    return response, status

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from time import sleep


class _PaymentRequestHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length)
        self.server.requests.append(
            {
                "path": self.path,
                "headers": {name.lower(): value for name, value in self.headers.items()},
                "body": json.loads(raw_body),
            }
        )
        if self.server.delay_seconds:
            sleep(self.server.delay_seconds)
        response_body = json.dumps(self.server.response_body).encode("utf-8")
        self.send_response(self.server.response_status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response_body)))
        self.end_headers()
        self.wfile.write(response_body)

    def log_message(self, format, *args):
        return


class PaymentMockServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), _PaymentRequestHandler)
        self.requests = []
        self.response_status = 201
        self.response_body = {"paymentId": "pay-1", "status": "SUCCEEDED"}
        self.delay_seconds = 0
        self.thread = Thread(target=self.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base_url(self):
        return f"http://127.0.0.1:{self.server_port}"

    def respond_with(self, status: int, body: dict):
        self.response_status = status
        self.response_body = body

    def close(self):
        self.shutdown()
        self.server_close()
        self.thread.join(timeout=2)

    def handle_error(self, request, client_address):
        return

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Self


class StorageStub:
    def __init__(self, port: int = 0) -> None:
        self.delete_requests: list[list[str]] = []
        self.authorization: str | None = None
        self.is_failing = False
        self.server = ThreadingHTTPServer(("localhost", port), self.build_handler())
        self.url = f"http://localhost:{self.server.server_port}"

    def __enter__(self) -> Self:
        Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_error: object) -> None:
        self.server.shutdown()
        self.server.server_close()

    def reset(self) -> None:
        self.delete_requests.clear()
        self.authorization = None
        self.is_failing = False

    def build_handler(self) -> type[BaseHTTPRequestHandler]:
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def do_DELETE(self) -> None:
                body = self.rfile.read(int(self.headers["Content-Length"]))
                stub.authorization = self.headers["Authorization"]
                is_known_path = self.path == "/storage/v1/object/test-bucket"
                if stub.is_failing or not is_known_path:
                    self.send_json(500, {"message": "Storage is down"})
                    return
                stub.delete_requests.append(json.loads(body)["prefixes"])
                self.send_json(200, [])

            def send_json(self, status_code: int, body: object) -> None:
                content = json.dumps(body).encode()
                self.send_response(status_code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

            def log_message(self, format: str, *args: object) -> None:
                pass

        return Handler

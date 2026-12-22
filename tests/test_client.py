import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from local_ai_bench.client import list_models, match_requested_models, stream_chat


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        if self.path.endswith("/models"):
            body = json.dumps(
                {"data": [{"id": "llama3.1:8b"}, {"id": "qwen2.5:14b-instruct"}]}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        _ = self.rfile.read(length)
        events = [
            {"choices": [{"delta": {"role": "assistant"}}]},
            {"choices": [{"delta": {"content": "ANSWER: "}}]},
            {"choices": [{"delta": {"content": "30"}}]},
            {
                "choices": [{"delta": {}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 12, "completion_tokens": 4},
            },
        ]
        payload = "".join(f"data: {json.dumps(event)}\n\n" for event in events) + "data: [DONE]\n\n"
        body = payload.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _serve():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def test_list_models_and_prefix_match():
    server = _serve()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}/v1"
        models = list_models(base)
        assert models == ["llama3.1:8b", "qwen2.5:14b-instruct"]
        matched = match_requested_models(models, ["qwen2.5:14b"])
        assert matched == ["qwen2.5:14b-instruct"]
    finally:
        server.shutdown()
        server.server_close()


def test_stream_chat_measures_ttft_and_usage():
    server = _serve()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}/v1"
        result = stream_chat(base, "llama3.1:8b", "How many hosts?", timeout=5, max_tokens=16)
        assert result.text == "ANSWER: 30"
        assert result.completion_tokens == 4
        assert result.token_count_source == "api"
        assert result.ttft_s >= 0
        assert result.total_latency_s >= result.ttft_s
        assert result.tokens_per_second > 0
    finally:
        server.shutdown()
        server.server_close()

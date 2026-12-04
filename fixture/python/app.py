"""A tiny HTTP server, so the docker job has something real to build and scan."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def greeting(name: str) -> str:
    return f"hello, {name or 'world'}"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = greeting(self.path.strip("/")).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()

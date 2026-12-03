import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from app.logger import logger

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STATIC_ROOT = Path(__file__).resolve().parent / "static"
MAX_REQUEST_BYTES = 16_384
MAX_QUESTION_LENGTH = 4_000

_assistant = None
_assistant_lock = threading.Lock()


def extract_question(body):
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Request body must be valid JSON.") from error

    if not isinstance(payload, dict) or not isinstance(payload.get("question"), str):
        raise ValueError("A question is required.")

    question = payload["question"].strip()
    if not question:
        raise ValueError("Enter a question before sending.")
    if len(question) > MAX_QUESTION_LENGTH:
        raise ValueError(
            f"Questions must be {MAX_QUESTION_LENGTH} characters or fewer."
        )

    return question


class RagAssistant:
    def __init__(self):
        self._pipeline = None
        self._pipeline_lock = threading.Lock()

    def _get_pipeline(self):
        if self._pipeline is None:
            with self._pipeline_lock:
                if self._pipeline is None:
                    from dotenv import load_dotenv

                    from app.document_loader import load_and_split_docs
                    from app.llms import get_llms
                    from app.vector_store import create_vector_store

                    load_dotenv(PROJECT_ROOT / ".env")
                    logger.info("Loading the RAG knowledge base")
                    chunks = load_and_split_docs(
                        str(PROJECT_ROOT / "data" / "company_policy.txt")
                    )
                    vector_store, _ = create_vector_store(chunks)
                    llms = get_llms()
                    self._pipeline = (vector_store, llms)
                    logger.info(
                        "RAG knowledge base ready. Total chunks: %s", len(chunks)
                    )

        return self._pipeline

    def answer(self, question):
        from app.rag_chain import generate_answer
        from app.retriever import retriver_documents

        vector_store, llms = self._get_pipeline()
        documents = retriver_documents(vector_store, question)
        answer = generate_answer(llms, question, documents)
        sources = [
            {
                "name": Path(
                    document.metadata.get("source", "Company policy")
                ).name,
                "excerpt": document.page_content[:360].strip(),
            }
            for document in documents
        ]
        return {"answer": answer, "sources": sources}


def get_assistant():
    global _assistant
    if _assistant is None:
        with _assistant_lock:
            if _assistant is None:
                _assistant = RagAssistant()
    return _assistant


class RagRequestHandler(BaseHTTPRequestHandler):
    server_version = "RAGAssistant/1.0"

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/status":
            self._send_json(200, {"connected": True})
            return

        files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/static/styles.css": ("styles.css", "text/css; charset=utf-8"),
            "/static/app.js": (
                "app.js",
                "text/javascript; charset=utf-8",
            ),
        }
        asset = files.get(path)
        if asset is None:
            self.send_error(404)
            return

        filename, content_type = asset
        try:
            content = (STATIC_ROOT / filename).read_bytes()
        except OSError:
            logger.exception("Could not read frontend asset: %s", filename)
            self.send_error(500, "Frontend asset could not be loaded.")
            return

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        if urlsplit(self.path).path != "/api/chat":
            self.send_error(404)
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "Invalid request length."})
            return

        if content_length > MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "Request is too large."})
            return
        if content_length <= 0:
            self._send_json(400, {"error": "A question is required."})
            return

        try:
            question = extract_question(self.rfile.read(content_length))
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return

        try:
            response = get_assistant().answer(question)
        except Exception:
            logger.exception("Could not answer a chat question")
            self._send_json(
                500,
                {
                    "error": (
                        "The assistant couldn't answer that question. "
                        "Check the server logs and try again."
                    )
                },
            )
            return

        self._send_json(200, response)

    def _send_json(self, status, payload):
        content = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)


def main():
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), RagRequestHandler)
    logger.info("RAG web app listening at http://127.0.0.1:%s", port)
    print(f"RAG web app ready at http://127.0.0.1:{port}")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down RAG web app.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

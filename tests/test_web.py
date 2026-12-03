import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import Mock, patch

import app.web as web

extract_question = web.extract_question


class FakeAssistant:
    def answer(self, question):
        return {
            "answer": f"Answer for: {question}",
            "sources": [{"name": "company_policy.txt", "excerpt": "Policy excerpt"}],
        }


class ExtractQuestionTests(unittest.TestCase):
    def test_strips_question_whitespace(self):
        self.assertEqual(
            extract_question(b'{"question":"  When was it reviewed?  "}'),
            "When was it reviewed?",
        )

    def test_rejects_invalid_json(self):
        with self.assertRaisesRegex(ValueError, "valid JSON"):
            extract_question(b"not json")

    def test_rejects_missing_or_blank_question(self):
        for body in (b"{}", b'{"question":"  "}'):
            with self.subTest(body=body), self.assertRaises(ValueError):
                extract_question(body)

    def test_rejects_question_over_limit(self):
        body = ('{"question":"' + ("x" * 4001) + '"}').encode()
        with self.assertRaisesRegex(ValueError, "4000"):
            extract_question(body)


class RagAssistantIntegrationTests(unittest.TestCase):
    def test_answer_uses_retriever_and_generation_pipeline(self):
        question = "When was the policy reviewed?"
        document = SimpleNamespace(
            metadata={"source": "/workspace/data/company_policy.txt"},
            page_content="The policy was reviewed in November.",
        )
        retrieve = Mock(return_value=[document])
        generate = Mock(return_value="It was reviewed in November.")
        fake_retriever = SimpleNamespace(retriver_documents=retrieve)
        fake_rag_chain = SimpleNamespace(generate_answer=generate)
        assistant = web.RagAssistant()

        with (
            patch.object(assistant, "_get_pipeline", return_value=("index", ["llm"])),
            patch.dict(
                "sys.modules",
                {
                    "app.retriever": fake_retriever,
                    "app.rag_chain": fake_rag_chain,
                },
            ),
        ):
            result = assistant.answer(question)

        retrieve.assert_called_once_with("index", question)
        generate.assert_called_once_with(["llm"], question, [document])
        self.assertEqual(result["answer"], "It was reviewed in November.")
        self.assertEqual(result["sources"][0]["name"], "company_policy.txt")
        self.assertEqual(
            result["sources"][0]["excerpt"], "The policy was reviewed in November."
        )


class ChatRouteTests(unittest.TestCase):
    def setUp(self):
        self.previous_assistant = web._assistant
        web._assistant = FakeAssistant()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), web.RagRequestHandler)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        web._assistant = self.previous_assistant

    def test_chat_route_returns_answer_and_source(self):
        request = Request(
            f"{self.url}/api/chat",
            data=json.dumps({"question": "When was it reviewed?"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request) as response:
            result = json.loads(response.read())

        self.assertEqual(result["answer"], "Answer for: When was it reviewed?")
        self.assertEqual(result["sources"][0]["name"], "company_policy.txt")

    def test_homepage_serves_chat_interface(self):
        with urlopen(self.url) as response:
            page = response.read().decode()

        self.assertIn("Good questions", page)
        self.assertEqual(response.headers["Content-Type"], "text/html; charset=utf-8")

    def test_chat_route_rejects_empty_question(self):
        request = Request(
            f"{self.url}/api/chat",
            data=b'{"question":" "}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as error:
            urlopen(request)

        self.assertEqual(error.exception.code, 400)
        error.exception.close()


if __name__ == "__main__":
    unittest.main()

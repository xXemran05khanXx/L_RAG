import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.rag_chain import generate_answer
from app.retriever import retriver_documents


class RetrieverTests(unittest.TestCase):
    def test_retrieves_multiple_relevant_chunks(self):
        chunks = [SimpleNamespace(page_content=f"passage {index}") for index in range(4)]
        vector_store = Mock()
        vector_store.similarity_search.return_value = chunks

        result = retriver_documents(vector_store, "remote work eligibility")

        vector_store.similarity_search.assert_called_once_with(
            "remote work eligibility", k=4
        )
        self.assertEqual(result, chunks)


class AnswerGenerationTests(unittest.TestCase):
    def test_prompt_combines_passages_and_synthesizes_an_answer(self):
        documents = [
            SimpleNamespace(page_content="Employees need manager approval."),
            SimpleNamespace(page_content="Employees must work from office two days weekly."),
        ]
        llm = Mock()
        llm.invoke.return_value = SimpleNamespace(
            content="Manager approval is required, with two office days per week."
        )
        expected_answer = (
            "Manager approval is required, with two office days per week."
        )

        answer = generate_answer(
            [("test-model", llm)], "What are the remote work requirements?", documents
        )

        prompt = llm.invoke.call_args.args[0]
        self.assertIn("Employees need manager approval.", prompt)
        self.assertIn("Employees must work from office two days weekly.", prompt)
        self.assertIn("Synthesize information", prompt)
        self.assertEqual(answer, expected_answer)

    def test_raises_when_all_fallback_models_fail(self):
        failing_model = Mock()
        failing_model.invoke.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED")

        with patch("builtins.print"):
            with self.assertRaisesRegex(RuntimeError, "All Gemini models failed"):
                generate_answer(
                    [("model-a", failing_model), ("model-b", failing_model)],
                    "Question",
                    [],
                )


if __name__ == "__main__":
    unittest.main()

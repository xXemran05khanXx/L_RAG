
import argparse

def main():
    from dotenv import load_dotenv

    load_dotenv()

    from app.logger import logger
    from app.document_loader import load_and_split_docs
    from app.vector_store import create_vector_store
    from app.retriever import retriver_documents
    from app.rag_chain import generate_answer
    from app.llms import get_llms
    from app.performance_tracker import PerformanceTracker

    tracker = PerformanceTracker()

    logger.info("========== RAG APPLICATION STARTED ==========")

    try:
        print("\n========== RAG APPLICATION ==========")

        # Step 1: Document Loading
        logger.info("Document loading started")
        tracker.start("Document Loading")

        chunks = load_and_split_docs("data/company_policy.txt")

        tracker.end()

        logger.info("Document loading completed. Total chunks: %s", len(chunks))
        print(f"Total chunks: {len(chunks)}")

        # Step 2: Vector Store Creation
        logger.info("Vector store creation started")
        tracker.start("Vector Store Creation")

        vector_store, embeddings = create_vector_store(chunks)

        tracker.end()

        logger.info("Vector store created successfully")

        # Step 3: Gemini Initialization
        logger.info("Gemini initialization started")
        tracker.start("Gemini Initialization")

        llms = get_llms()

        tracker.end()

        logger.info("Gemini models initialized successfully")

        # Step 4: Similarity Search
        query = "REVIEW DATE?"

        logger.info("Similarity search started. Query: %s", query)
        tracker.start("Similarity Search")

        result = retriver_documents(vector_store, query)

        tracker.end()

        logger.info("Similarity search completed. Retrieved documents: %s", len(result))
        print(f"Retrieved documents: {len(result)}")

        # Step 5: Generate Answer
        logger.info("Gemini answer generation started")
        tracker.start("Gemini Answer Generation")

        answer = generate_answer(llms, query, result)

        tracker.end()

        logger.info("Gemini answer generated successfully")

        print("\n========== FINAL ANSWER ==========")
        print(answer)

        # Step 6: Performance Report
        tracker.report()

        logger.info("========== RAG APPLICATION COMPLETED ==========")

    except Exception:
        logger.exception("RAG application failed")
        raise

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the company policy RAG app.")
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Run the original one-shot terminal workflow instead of the web UI.",
    )
    arguments = parser.parse_args()

    if arguments.cli:
        main()
    else:
        from app.web import main as run_web_app

        run_web_app()
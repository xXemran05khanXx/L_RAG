def generate_answer(llms, query, documents):

    context = "\n\n".join(
        f"Passage {index}:\n{document.page_content}"
        for index, document in enumerate(documents, start=1)
    )

    prompt = f"""
    You are a helpful company policy assistant.

    Answer the question using only the supplied context. Synthesize information
    from all relevant passages instead of returning a single passage verbatim.
    If the question has multiple parts, answer each part. Do not invent details.

    If the answer is not available in the context, say
    "Answer not found in company policy."

    Context:
    {context}

    Question:
    {query}

    Answer:
    """

    for model_name, llm in llms:
        try:
            print(f"\nTrying model: {model_name}")
            response = llm.invoke(prompt)
            print(f"Successfully answered using: {model_name}")
            return response.content

        except Exception as error:
            error_message = str(error).lower()
            temporary_errors = [
                "503",
                "unavailable",
                "429",
                "resource_exhausted",
                "404",
                "not_found"
            ]

            if any(error in error_message for error in temporary_errors):
                print(f"Model {model_name} failed: {error}")
                print("Trying next fallback model........")

                continue

            raise

    raise RuntimeError("All Gemini models failed. Please try again later.")

# RAG Pipeline: Chunking, Retrieval, and Answers

This app follows a **Retrieval-Augmented Generation (RAG)** architecture. It
does not train or fine-tune the language model on the policy. Instead, it finds
relevant text from the policy for each question and supplies that text to a
Gemini chat model as context.

## Architecture

```text
Company policy file
        |
        v
TextLoader -> RecursiveCharacterTextSplitter
                         |
                         v
              Gemini text embeddings
                         |
                         v
                 FAISS vector index
                         |
User question -> query embedding -> similarity search (top 4 chunks)
                                          |
                                          v
                          Context passages + question
                                          |
                                          v
                                 Gemini chat model
                                          |
                                          v
                           Answer + source excerpts -> UI
```

The browser sends a question to the local HTTP server's `/api/chat` endpoint.
`RagAssistant` in [`app/web.py`](../app/web.py) passes it to the retriever and
answer generator. The UI displays the returned answer and the source excerpts.

## How chunking works

Chunking is performed by `RecursiveCharacterTextSplitter` in
[`app/document_loader.py`](../app/document_loader.py), not by the LLM:

1. `TextLoader` reads [`data/company_policy.txt`](../data/company_policy.txt).
2. The splitter breaks the text into chunks of up to **300 characters**.
3. Adjacent chunks overlap by **50 characters** so context near a boundary is
   less likely to be lost.
4. The chunks keep source metadata, which the UI uses to label citations.

Chunking happens while preparing the knowledge base. The web app prepares it
when the first question arrives, then reuses the in-memory vector index for
later questions. Restarting the app rebuilds that index.

## How a question gets answered

1. The question is embedded using Google's `gemini-embedding-001` embedding
   model.
2. FAISS searches the chunk vectors for the closest matches. The retriever in
   [`app/retriever.py`](../app/retriever.py) requests the **top 4** chunks
   (`k=4`), rather than only the single best match. If the index has fewer
   than four chunks, it returns the available chunks.
3. [`app/rag_chain.py`](../app/rag_chain.py) joins the retrieved passages and
   the original question into a prompt. It instructs the chat model to answer
   from the supplied context, synthesize relevant information across
   passages, avoid inventing details, and say when the policy doesn't contain
   the answer.
4. The app invokes the configured Gemini chat models in order. If a
   retryable availability, quota, or model-not-found error occurs, it tries
   the next configured model. If all models fail, the API reports an error.
5. The API returns the answer together with the retrieved source names and
   excerpts. The UI renders those next to the answer.

## Why it previously returned one chunk

The retriever called FAISS with `k=1`. That means the answer prompt contained
only the single highest-ranked passage, even when other passages held
complementary details. It now requests four passages, and the prompt asks the
LLM to synthesize across them. The number of retrieved chunks can be adjusted
in `app/retriever.py` if a larger or smaller knowledge base needs a different
context size.

## Current scope and limitations

- The current knowledge source is `data/company_policy.txt`.
- FAISS is built in memory; it is not saved between app restarts.
- Each question is answered independently; previous chat turns are not added
  to the prompt.
- Retrieval is semantic similarity search, so answer quality depends on the
  retrieved passages. For a larger document collection, tune chunk size and
  retrieval count and evaluate them against representative questions.

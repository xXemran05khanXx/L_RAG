# Gemini-Powered RAG Application

A Retrieval-Augmented Generation (RAG) application built using Python, LangChain, Google Gemini, and FAISS.

This application loads company policy documents, splits them into smaller chunks, generates vector embeddings, stores them in a FAISS vector database, retrieves relevant information based on user questions, and generates answers using Google Gemini.

## Features

- Modern browser-based chat interface
- Document loading from text files
- Text splitting and chunking
- Google Gemini embeddings
- FAISS vector database
- Semantic similarity search
- Gemini-powered answer generation
- Model fallback support
- Performance tracking
- Interactive question-answering

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| LangChain | RAG pipeline |
| Google Gemini | Embeddings and LLM |
| FAISS | Vector database |
| python-dotenv | Environment variables |

See [the RAG architecture guide](docs/RAG_ARCHITECTURE.md) for details on
chunking, retrieval, and answer generation.

## Run the web app

Install the dependencies and provide a Google AI API key:

```bash
pip install -r requirements.txt
```

Add your key to `.env`:

```text
GOOGLE_API_KEY=your-google-ai-api-key
```

Start the app from the repository root:

```bash
python main.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The knowledge base is
prepared the first time you send a question. Set `PORT` to use a different
local port. The existing one-shot terminal workflow remains available with
`python main.py --cli`. Questions and retrieved policy passages are sent to
Google Gemini to generate answers.


## Project Structure

```text
L_RAG/
│
├── main.py
├── app/
│   ├── __init__.py
│   ├── web.py
│   ├── static/
│   │   ├── index.html
│   │   ├── styles.css
│   │   └── app.js
│   ├── document_loader.py
│   ├── vector_store.py
│   ├── retriever.py
│   ├── llms.py
│   ├── rag_chain.py
│   └── performance_tracker.py
│
├── data/
│   └── company_policy.txt
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
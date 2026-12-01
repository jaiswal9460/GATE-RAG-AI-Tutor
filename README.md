# GATE-RAG-AI-Tutor

A Python retrieval-augmented tutoring prototype for GATE Computer Science. It
contains PDF ingestion utilities, BM25 and semantic retrieval code, and
command-line tutors that can use a local Ollama model.

## Try the safe sample demo

The demo uses a small, original synthetic knowledge base in
[`demo/sample_knowledge.json`](demo/sample_knowledge.json). It contains no
textbook extracts and does not need the private project corpus.

Python 3.11 was used to verify these instructions:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-demo.txt
```

Run retrieval without a language model:

```bash
python -m demo.demo_tutor --retrieval-only "How does virtual memory work?"
```

To generate an answer with Ollama, install and start Ollama, then download the
default model and run the demo:

```bash
ollama pull qwen2.5:3b
ollama serve
```

In another terminal, with the virtual environment activated:

```bash
python -m demo.demo_tutor "How does virtual memory work?"
```

The sample demo uses BM25 keyword retrieval to keep setup lightweight. It is a
reproducible showcase of the retrieve-and-answer flow; it does not claim to
reproduce the production tutor's semantic retrieval.

## Run the full OS tutor

Install the project's Python dependencies:

```bash
python -m pip install -r requirements.txt
```

The full tutor expects locally supplied retrieval artifacts at:

- `data/retrieval/os_chunks_classified.json`
- `data/retrieval/os_embeddings.npy`

These are intentionally not published. The original source documents,
extracted text, databases, embeddings, and generated reports are excluded
because they may contain copyrighted or corpus-derived material. Use only
documents you are authorized to process and share. The embedding model
(`sentence-transformers/all-MiniLM-L6-v2`) is downloaded by
`sentence-transformers` on first use.

Start Ollama with the model used by the full OS tutor:

```bash
ollama pull qwen2.5:3b
ollama serve
```

Then, in another terminal:

```bash
python rag/general_os_tutor.py
```

## Project layout

- `demo/` — self-contained synthetic-data demo
- `rag/` — retrieval, embedding, and tutor implementations
- `ingestion/` — document parsing and database preparation scripts
- `scripts/` — inspection and PDF utility scripts

The full ingestion pipeline requires your own authorized source documents and
their derived local artifacts; it is not needed to run the sample demo.

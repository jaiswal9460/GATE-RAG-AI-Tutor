import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

# Import hybrid search from the same folder
sys.path.insert(0, str(Path(__file__).resolve().parent))

from chunk_hybrid_search import ChunkHybridSearch


# =====================================================
# CONFIGURATION
# =====================================================

OLLAMA_URL = "http://localhost:11434/api/chat"

MODEL_NAME = "qwen2.5:1.5b"

TOP_K = 5

MAX_EVIDENCE_CHARS = 1200


# =====================================================
# SYSTEM PROMPT
# =====================================================

SYSTEM_PROMPT = """

You are a GATE Computer Science AI Tutor.

Your primary responsibility is factual accuracy.

STRICT RULES:

1. Explain computer science concepts clearly and accurately.

2. Retrieved documents are reference material, not guaranteed truth.

3. Use retrieved evidence only for claims it actually supports.

4. Never invent citations, question IDs, or page numbers.

5. Never claim a source supports a statement unless that

   statement appears in the provided evidence.

6. If the retrieved evidence is incomplete, explicitly say so.

7. You may explain missing concepts using general knowledge,

   but place that explanation under:

   "General Knowledge (Not Verified by Retrieved Sources)".

8. Do not invent operating system mechanisms, algorithms,

   mathematical formulas, or definitions.

9. Do not reproduce complete retrieved questions unless asked.

10. Summarize relevant GATE questions in one sentence each.

11. Do not treat unverified answer keys as confirmed correct.

12. If uncertain, acknowledge uncertainty rather than guessing.

13. Keep the response concise and focused on the student's question.

RESPONSE FORMAT:

Source-Supported Explanation:

Explain only what the retrieved evidence supports.

If insufficient, state that clearly.

General Knowledge (Not Verified by Retrieved Sources):

Provide any additional explanation needed to answer the student.

Relevant GATE Questions:

List only directly relevant question IDs and a short description.

Source Limitations:

Identify missing evidence and verification concerns.

"""


# =====================================================
# BUILD RAG CONTEXT
# =====================================================

def build_context(results):

    context_parts = []

    for index, result in enumerate(results, start=1):

        evidence = result.get(
            "matched_chunk_text", ""
        )[:MAX_EVIDENCE_CHARS]

        context = f"""
SOURCE {index}

Question ID: {result['question_id']}
Subject: {result['subject']}
Chapter: {result['chapter']}
Year: {result['year']}

Question PDF Page: {result['question_page']}
Matched Evidence Page: {result['matched_source_page']}

Matched Type: {result['matched_chunk_type']}

Verification Status: {result['verification_status']}

Retrieved Evidence:
{evidence}
"""

        context_parts.append(context)

    return "\n".join(context_parts)


# =====================================================
# CALL OLLAMA
# =====================================================

def ask_ollama(question, context):

    prompt = f"""
Student Question:
{question}

Retrieved GATE Evidence:
{context}

Explain the answer using the provided evidence.

Follow all system instructions.
"""

    payload = {
        "model": MODEL_NAME,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_ctx": 4096
        },
        "messages": [
            {
          SYSTEM_PROMPT      "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:

        with urllib.request.urlopen(
            request,
            timeout=180
        ) as response:

            data = json.loads(
                response.read().decode("utf-8")
            )

        return data["message"]["content"]

    except urllib.error.URLError as error:

        return (
            "ERROR: Unable to connect to Ollama.\n"
            "Make sure Ollama is running.\n"
            f"Details: {error}"
        )

    except (KeyError, ValueError) as error:

        return f"ERROR: Unexpected Ollama response: {error}"


# =====================================================
# MAIN APPLICATION
# =====================================================

def main():

    print("\n" + "=" * 65)
    print("GATE-RAG AI TUTOR")
    print("Hybrid Retrieval + Ollama + Qwen2.5")
    print("=" * 65)

    print("\nInitializing hybrid retrieval engine...")

    search_engine = ChunkHybridSearch()

    try:

        while True:

            question = input(
                "\nAsk your GATE question (or 'exit'): "
            ).strip()

            if question.lower() in ["exit", "quit"]:
                print("\nGoodbye!")
                break

            if not question:
                continue

            print("\nSearching GATE knowledge base...")

            results = search_engine.search(
                question,
                top_k=TOP_K
            )

            if not results:

                print(
                    "\nNo relevant evidence found "
                    "in the GATE database."
                )

                continue

            context = build_context(results)

            print("\nGenerating AI explanation...\n")

            answer = ask_ollama(
                question,
                context
            )

            print("=" * 65)
            print("AI TUTOR RESPONSE")
            print("=" * 65)

            print(answer)

            print("\n" + "=" * 65)
            print("RETRIEVED SOURCES")
            print("=" * 65)

            for result in results:

                print(
                    f"\nQuestion ID: {result['question_id']}"
                )

                print(
                    f"Subject: {result['subject']}"
                )

                print(
                    f"Chapter: {result['chapter']}"
                )

                print(
                    f"Source Page: {result['matched_source_page']}"
                )

                print(
                    f"Verification: {result['verification_status']}"
                )

    finally:

        search_engine.close()


if __name__ == "__main__":
    main()
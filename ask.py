import os, sys, json
import numpy as np
from google import genai

EMBED_MODEL = "gemini-embedding-001"    # copy from your rag.py if different
GEN_MODEL = "gemini-2.5-flash"          # copy from your rag.py if different
TOP_K = 4

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def ask_plain(question):
    return client.models.generate_content(model=GEN_MODEL, contents=question).text

def ask_rag(question):
    chunks = json.load(open("chunks.json", encoding="utf-8"))
    mat = np.load("embeddings.npy")
    q = client.models.embed_content(model=EMBED_MODEL, contents=[question]).embeddings[0].values
    q = np.array(q, dtype="float32")
    q /= np.linalg.norm(q)
    top = np.argsort(mat @ q)[::-1][:TOP_K]
    context = "\n\n".join(f"[{n+1}] {chunks[i]['text']}" for n, i in enumerate(top))
    prompt = ("Answer the question using ONLY the context below. "
              "If the answer is not in the context, say you don't know.\n\n"
              f"Context:\n{context}\n\nQuestion: {question}")
    answer = client.models.generate_content(model=GEN_MODEL, contents=prompt).text
    sources = sorted({chunks[i]["url"] for i in top})
    return answer, sources

if __name__ == "__main__":
    no_rag = "--no-rag" in sys.argv
    question = " ".join(a for a in sys.argv[1:] if a != "--no-rag")
    if no_rag:
        print(ask_plain(question))
    else:
        answer, sources = ask_rag(question)
        print(answer, "\n\nSources:")
        for s in sources:
            print(" -", s)
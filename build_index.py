import os, json, sqlite3, time
import numpy as np
from google import genai
from google.genai import errors

DB = "scrapeai.db"
EMBED_MODEL = "gemini-embedding-001"    # copy from your rag.py if different
CHUNK_WORDS, OVERLAP = 300, 50
BATCH = 20                              # smaller batches stay under the free-tier limit
PAUSE = 20                              # seconds to wait between batches

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def embed_batch(batch):
    """Embed a batch, waiting and retrying if the free-tier limit is hit."""
    for attempt in range(6):
        try:
            return client.models.embed_content(model=EMBED_MODEL, contents=batch).embeddings
        except errors.ClientError as e:
            if getattr(e, "code", None) == 429:
                wait = 30 + attempt * 15
                print(f"  rate limit hit, waiting {wait}s then retrying...")
                time.sleep(wait)
            else:
                raise
    raise RuntimeError("Still rate limited after several retries. Try again in a few minutes.")

# 1. load scraped pages
rows = sqlite3.connect(DB).execute("SELECT url, title, text FROM pages").fetchall()

# 2. split each page into overlapping chunks
chunks = []
for url, title, text in rows:
    words = text.split()
    step = CHUNK_WORDS - OVERLAP
    for i in range(0, max(len(words), 1), step):
        piece = " ".join(words[i:i + CHUNK_WORDS])
        if len(piece.split()) >= 30:    # skip tiny fragments
            chunks.append({"url": url, "title": title, "text": piece})
print(len(rows), "pages ->", len(chunks), "chunks")

# 3. embed in small batches
vectors = []
for i in range(0, len(chunks), BATCH):
    batch = [c["text"] for c in chunks[i:i + BATCH]]
    vectors += [e.values for e in embed_batch(batch)]
    print("embedded", min(i + BATCH, len(chunks)), "/", len(chunks))
    if i + BATCH < len(chunks):
        time.sleep(PAUSE)

# 4. normalise so a dot product equals cosine similarity, then save
mat = np.array(vectors, dtype="float32")
mat /= np.linalg.norm(mat, axis=1, keepdims=True)
np.save("embeddings.npy", mat)
json.dump(chunks, open("chunks.json", "w", encoding="utf-8"))
print("saved embeddings.npy and chunks.json")
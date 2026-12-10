# scrapeAI: Web Scraper + RAG Question Answering

A small end-to-end project that **scrapes web pages, indexes the text, and answers questions from it** using Retrieval-Augmented Generation (RAG). Every answer cites the pages it came from, and the bot says "I don't know" when the scraped pages don't contain the answer.

**Stack:** Python, requests, BeautifulSoup, SQLite, NumPy, Gemini API (embeddings and generation)

---

## How it works

| Step | File | What it does |
|------|------|--------------|
| 1. Scrape | `scraper.py` | Asks for a URL, crawls pages under the same site section, respects `robots.txt`, waits between requests, and saves clean text into SQLite |
| 2. Index | `build_index.py` | Splits each page into overlapping 300-word chunks, turns each chunk into an embedding vector, and saves the vectors with NumPy |
| 3. Ask | `ask.py` | Embeds the question, finds the 4 most similar chunks (cosine similarity), and asks Gemini to answer using only those chunks. Prints the answer and source URLs |

`python ask.py --no-rag "question"` asks the model with no scraped data, for comparing RAG against a plain LLM.

## Project structure

```
scrapeAI/
├── scraper.py          # step 1: scrape pages into scrapeai.db
├── build_index.py      # step 2: chunk and embed
├── ask.py              # step 3: question answering (RAG or plain LLM)
├── requirements.txt
├── README.md
└── .gitignore
```

Generated files (not committed): `scrapeai.db`, `chunks.json`, `embeddings.npy`.

## Setup

```bash
pip install -r requirements.txt
```

Get a free Gemini API key from Google AI Studio and set it as an environment variable (never put it in the code):

```powershell
# Windows PowerShell
$env:GEMINI_API_KEY="your_key_here"
```

```bash
# macOS / Linux
export GEMINI_API_KEY="your_key_here"
```

In `scraper.py`, change the contact detail in the `User-Agent` to your own (websites such as Wikipedia ask scrapers to identify themselves).

## Usage

```bash
python scraper.py          # enter a URL and a max page count when asked
python build_index.py      # builds embeddings.npy and chunks.json
python ask.py "your question here"
python ask.py --no-rag "your question here"   # plain LLM, for comparison
```

## Example

Scraped the Wikipedia article on MS Dhoni, then asked questions:

```
> python ask.py "When did Dhoni retire from international cricket?"
Based on the provided context, Dhoni formally announced his retirement from
international cricket on August 15, 2020. (He had previously retired from Test
cricket in December 2014 ...)

Sources:
 - https://en.wikipedia.org/wiki/MS_Dhoni

> python ask.py "who is pathirana"
I don't know.
```

The second question is not covered by the scraped pages, so the bot refuses instead of guessing. This is controlled by the prompt, which tells the model to answer only from the retrieved context.

## Design decisions

- **Polite scraping:** checks `robots.txt` (fetched with the project's own User-Agent), waits 1 second between requests, stays inside one site section, and skips images, PDFs and similar files.
- **Overlapping chunks:** 300 words with a 50-word overlap, so answers that sit on a chunk boundary are not lost.
- **Normalised vectors:** embeddings are normalised once, so a simple dot product gives cosine similarity.
- **Grounded answers:** the prompt restricts the model to the retrieved context and tells it to say "I don't know" otherwise. Source URLs are always shown.
- **Free-tier friendly:** embeddings are sent in small batches with automatic wait-and-retry when the rate limit (HTTP 429) is hit.

## Limitations

- Only static HTML pages are scraped. Sites that load content with JavaScript, or that block scrapers, will return little or nothing.
- Chunking is by fixed word count, not by section or meaning.
- Search is a brute-force NumPy comparison, which is fine for hundreds of chunks but not for millions.
- No automated accuracy evaluation yet; the RAG vs plain-LLM comparison is done by hand.
- Answers are only as good as the scraped pages.

## Future improvements

- Add an evaluation script with a set of test questions, measuring accuracy with and without RAG.
- Chunk by headings or sections instead of fixed word counts.
- Store vectors in a vector database (FAISS or Chroma) for larger crawls.
- Add a simple web interface.

## Data source

The example uses text from Wikipedia, which is available under the CC BY-SA license. Scrape only sites whose terms and `robots.txt` allow it.
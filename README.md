# Hadith RAG Assistant

A beginner-friendly Retrieval-Augmented Generation (RAG) project that lets you
ask questions about Hadith collections stored as JSON files. It uses
[Streamlit](https://streamlit.io/) for the chat interface, Jina for text
embeddings, FAISS for local similarity search, and Groq for answer generation.

The assistant is intended to answer from the Hadith excerpts it retrieves. It
tries to include the collection, chapter, and Hadith number in its answers. It
is a learning project, not a substitute for checking the original sources or
asking a qualified scholar.

## What happens when you ask a question?

1. The app searches a local FAISS index for relevant Hadith text.
2. The most relevant, less repetitive excerpts are passed to the language
   model.
3. The model generates an answer using the retrieved excerpts and the
   instructions in the project.

The ingestion pipeline reads the JSON files, creates one document per English
Hadith, splits long documents into chunks, and sends those chunks to Jina for
embeddings. The resulting vectors and their metadata are saved locally.

## Requirements

- Python 3.12 (the version used to validate this project)
- A [Jina API key](https://jina.ai/)
- A [Groq API key](https://console.groq.com/)
- Internet access when creating embeddings and generating answers

## Setup

Open a terminal in the project root (the directory containing `app.py`).

### 1. Create and activate a virtual environment

On macOS or Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install the dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Configure API keys

Create a file named `.env` in the project root with your own keys:

```dotenv
GROQ_API_KEY=your_groq_api_key
JINA_API_KEY=your_jina_api_key
```

Replace the example values with your actual keys. Keep `.env` private and never
commit it or paste its contents into chats or issue reports. The project loads
these variables when it starts.

### 4. Add Hadith collection files

Put one or more JSON files in `docs/`. The loader searches that directory and
its subdirectories recursively. For example:

```text
docs/
├── muslim.json
├── bukhari.json
└── collections/
    └── abu_dawud.json
```

Each file should be a JSON object with a `hadiths` list. The current loader
expects English text in `hadiths[].english.text`. It also uses the optional
English collection title, chapter titles, narrator, and Hadith number when
available. A compatible file has this general shape:

```json
{
  "metadata": {
    "english": {
      "title": "Example collection"
    }
  },
  "chapters": [
    {
      "id": 1,
      "english": "Example chapter"
    }
  ],
  "hadiths": [
    {
      "id": 100,
      "idInBook": 1,
      "chapterId": 1,
      "english": {
        "narrator": "Narrator name",
        "text": "The English translation of the Hadith."
      }
    }
  ]
}
```

This is an example of the expected structure, not a Hadith source. Use reliable
source data and verify the rights and permitted use of any collection you add.
Arabic fields are not currently indexed; this pipeline searches the English
translation only.

### 5. Start the chat app

```bash
streamlit run app.py
```

Streamlit prints a local URL (usually `http://localhost:8501`) that you can open
in your browser.

You can also run the command-line demo:

```bash
python main.py
```

## Indexing and updating sources

The first app start builds the FAISS index by embedding the loaded Hadiths. It
uses the Jina API, so this initial ingestion can take time and may be subject to
your account's rate limits. The batch size and conservative estimated
tokens-per-minute budget are configured in
[`hadiths_assistant/config.py`](hadiths_assistant/config.py).

The index is saved in `hadith_faiss_index/` in the project root. On later
starts, the app checks file hashes and reuses the saved index if the sources and
index settings have not changed. When a collection is added, edited, or
removed, the pipeline updates the affected collection rather than re-embedding
unchanged collections when it can. Restart the Streamlit app after changing
the JSON files so it checks for those changes.

The generated index is local and is excluded from Git. If you change the
embedding model or chunking settings, the pipeline detects the settings change
and rebuilds the index. Rebuilding can use a significant amount of embedding
API quota.

## Persistent chat history

Chat turns are saved in a local SQLite database named
`hadith_chat_history.db` in the project root. The app associates each thread
with a `conversation_id` in its URL. Refreshing the page, or restarting the app
and reopening that same URL, loads the saved conversation. Use **Start new
conversation** in the sidebar to create a separate thread; existing threads
remain in the database and can be reopened using their saved URLs.

Recent turns are passed to the RAG pipeline. For follow-up questions, the
assistant first uses that conversation context to form a standalone retrieval
query, then answers using the newly retrieved Hadith excerpts and recent chat
messages.

The database is local to this project and is ignored by Git. It is not
encrypted, synchronized between machines, or protected by user accounts. On a
deployed or shared app, do not treat a conversation URL as authentication:
anyone who can access a thread URL may be able to view that conversation. Back
up the SQLite file if you need to preserve chat history when moving or removing
the project directory.

## Project layout

```text
app.py                       Streamlit chat interface
main.py                      Command-line demo
hadith_chat_history.db       Local persistent conversation history
requirements.txt             Python dependencies
docs/                        Hadith JSON source files
hadith_faiss_index/           Generated local FAISS index
hadiths_assistant/
├── config.py                Data paths, model names, and RAG settings
├── document_loader.py       Loads Hadiths from JSON files
├── splitter.py              Splits long Hadith documents into chunks
├── embeddings.py            Jina embedding model setup
├── vector_store.py          Batched embeddings, FAISS storage, retrieval
├── pipeline.py              Index lifecycle, retrieval, and answer generation
├── llm.py                   Groq chat model setup
└── agents.py                Agent setup retained for the project
```

## Common issues

- **Missing API key:** Check that `.env` is in the project root and contains
  `GROQ_API_KEY` and `JINA_API_KEY`. Restart the app after editing it.
- **No JSON files found:** Confirm the collection files are under `docs/` and
  have the `.json` extension.
- **No Hadith text loaded:** Confirm each collection has a top-level `hadiths`
  list and that English text is in `hadiths[].english.text`.
- **Jina rate limit:** In `hadiths_assistant/config.py`, lower
  `EMBEDDING_BATCH_SIZE` and/or `EMBEDDING_TOKEN_BUDGET_PER_MINUTE`. A more
  conservative budget reduces request pressure but can make first-time
  ingestion slower. The budget is an estimate; provider accounting can differ.
- **Answers are incomplete or not relevant:** The assistant can only answer
  from the retrieved excerpts. Check that the right collections are loaded and
  that their English text and references are accurate.
- **A previous conversation does not appear:** Reopen the URL that contains
  that conversation's `conversation_id`. Opening the app's base URL creates a
  new thread.

## Current limitations

- Only English Hadith text is indexed.
- JSON files are loaded into memory during ingestion; very large corpora may
  need a streaming or database-backed loader.
- Similarity search can miss relevant narrations, and generated answers can
  still be imperfect. Verify references against the original collection.
- This assistant does not independently verify authenticity grades or issue
  religious rulings.

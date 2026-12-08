# Hadith RAG Assistant

A beginner-friendly Retrieval-Augmented Generation (RAG) project that lets you ask questions about Hadith collections stored as JSON files.

It uses **Streamlit** for the chat interface, **Jina AI** for text embeddings, **FAISS** for local similarity search, and **Google Gemini** for answer generation.

The assistant is designed to answer questions using retrieved Hadith excerpts from Sahih al-Bukhari and Sahih Muslim. It aims to provide relevant Hadith references, including collection, book, chapter, and Hadith number whenever available.

This is a learning project, not a substitute for checking original Hadith sources or consulting a qualified Islamic scholar.

## What happens when you ask a question?

1. The application receives your question through the Streamlit chat interface.
2. The RAG pipeline searches a local FAISS index for relevant Hadith excerpts.
3. The most relevant, less repetitive excerpts are selected and passed to Google Gemini.
4. Gemini generates an answer using the retrieved context and the project's system instructions.
5. The conversation is saved in a local SQLite database for persistent chat history.

The ingestion pipeline reads the JSON files, creates one document per English Hadith, splits long documents into chunks, and sends those chunks to Jina for embeddings. The resulting vectors and their metadata are saved locally.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.12 | Core programming language |
| Streamlit | Chat interface |
| LangChain | RAG pipeline and LLM integration |
| Google Gemini | Answer generation |
| Jina AI | Text embeddings |
| FAISS | Local vector database |
| SQLite | Persistent chat history |

## Requirements

- Python 3.12 (the version used to validate this project)
- A [Jina API key](https://jina.ai/)
- A [Google Gemini API key](https://aistudio.google.com/apikey)
- Internet access when creating embeddings and generating answers

## Setup

Open a terminal in the project root (the directory containing `app.py`).

### 1. Create and activate a virtual environment

**macOS or Linux:**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell:**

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

Create a file named `.env` in the project root with your own API keys:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
JINA_API_KEY=your_jina_api_key
```

Replace the example values with your actual API keys.

Keep your `.env` file private. Never commit it to GitHub or share its contents publicly.

The project loads these environment variables when it starts.

### 4. Add Hadith collection files

Put your JSON files inside the `docs/` directory.

The loader searches that directory and its subdirectories recursively.

Example:

```text
docs/
├── muslim.json
└── bukhari.json
```

Each file should be a JSON object with a `hadiths` list.

The current loader expects English text in `hadiths[].english.text`. It also uses the optional English collection title, chapter titles, narrator, and Hadith number when available.

A compatible file has this general structure:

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

This is an example of the expected structure, not a Hadith source.

Use reliable source data and verify the rights and permitted use of any collection you add.

**Note:** Arabic fields are not currently indexed. The retrieval pipeline searches English translations only.

### 5. Start the chat application

```bash
streamlit run app.py
```

Streamlit prints a local URL (usually `http://localhost:8501`) that you can open in your browser.

You can also run the command-line demo:

```bash
python main.py
```

## Indexing and Updating Sources

The first application start builds the FAISS index by embedding the loaded Hadiths.

It uses the Jina API, so initial ingestion can take time and may be subject to your account's rate limits.

The batch size and conservative estimated tokens-per-minute budget are configured in:

`hadiths_assistant/config.py`

The index is saved in `hadith_faiss_index/` in the project root.

On later starts, the application checks file hashes and reuses the saved index if the source files and index settings have not changed.

When a collection is added, edited, or removed, the pipeline updates the affected collection rather than re-embedding unchanged collections when possible.

Restart the Streamlit application after changing the JSON files so it can check for those changes.

The generated index is local and excluded from Git.

If you change the embedding model or chunking settings, the pipeline detects the settings change and rebuilds the index. Rebuilding can consume a significant amount of embedding API quota.

## Persistent Chat History

Chat conversations are saved in a local SQLite database named:

`hadith_chat_history.db`

The application associates each conversation with a `conversation_id` in its URL.

- Refreshing the page preserves the conversation.
- Restarting the application and reopening the same URL loads the saved conversation.
- Use **Start new conversation** in the sidebar to create a separate conversation.
- Existing conversations remain in the database and can be reopened using their saved URLs.

Recent conversation turns are passed to the RAG pipeline.

For follow-up questions, the assistant uses conversation history to understand the user's intent and form a standalone retrieval query. It then retrieves relevant Hadith excerpts and generates an answer using the retrieved context and recent conversation messages.

Chat history provides conversational continuity; it is not an independent source of Hadith information.

The database is local to the project and ignored by Git. It is not encrypted, synchronized between machines, or protected by user accounts.

On a deployed or shared application, do not treat a conversation URL as authentication. Anyone who can access a thread URL may be able to view that conversation.

Back up the SQLite file if you need to preserve chat history when moving or removing the project directory.

## Project Structure

```text
app.py                       Streamlit chat interface
main.py                      Command-line demo
hadith_chat_history.db       Local persistent conversation history
requirements.txt             Python dependencies
.env                         API keys and environment variables
docs/                        Hadith JSON source files
hadith_faiss_index/           Generated local FAISS index

hadiths_assistant/
├── config.py                Data paths, model names, and RAG settings
├── document_loader.py       Loads Hadiths from JSON files
├── splitter.py              Splits long Hadith documents into chunks
├── embeddings.py             Jina embedding model setup
├── vector_store.py           Batched embeddings, FAISS storage, retrieval
├── pipeline.py               Index lifecycle, retrieval, and answer generation
├── llm.py                    Google Gemini chat model setup
└── agents.py                 Agent setup retained for the project
```

## Common Issues

**Missing API key**

Check that `.env` is in the project root and contains:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
JINA_API_KEY=your_jina_api_key
```

Restart the application after editing it.

**Gemini API errors**

- Check that your Gemini API key is valid.
- Verify that the selected Gemini model is available to your API account.
- Check your API usage limits and rate limits.
- Make sure your internet connection is working.

**No JSON files found**

Confirm that your collection files are inside `docs/` and have the `.json` extension.

**No Hadith text loaded**

Confirm that each collection has a top-level `hadiths` list and that English text is available in `hadiths[].english.text`.

**Jina rate limit**

In `hadiths_assistant/config.py`, lower:

- `EMBEDDING_BATCH_SIZE`
- `EMBEDDING_TOKEN_BUDGET_PER_MINUTE`

A more conservative budget reduces request pressure but can make first-time ingestion slower.

**Answers are incomplete or irrelevant**

The assistant can only answer reliably when relevant Hadith excerpts are retrieved.

Check that:

- The correct collections are loaded.
- English Hadith text is available.
- Hadith references and metadata are accurate.
- Retrieval settings return relevant chunks.
- The system prompt enforces context-grounded answers.

**A previous conversation does not appear**

Reopen the URL containing that conversation's `conversation_id`.

Opening the application's base URL creates a new conversation.

## Current Limitations

- Only English Hadith text is indexed.
- Arabic fields are not currently included in retrieval.
- JSON files are loaded into memory during ingestion; very large collections may need a streaming or database-backed loader.
- Similarity search can miss relevant narrations.
- Generated answers can still be imperfect and should be checked against the original collections.
- Hadith numbering can vary between editions and numbering systems.
- The assistant does not independently verify authenticity grades or issue religious rulings.
- Gemini-generated responses depend on the quality and relevance of the retrieved context.

## Future Improvements

- Add Arabic Hadith retrieval and multilingual search.
- Implement intent classification to avoid unnecessary retrieval for casual conversations.
- Improve retrieval accuracy using hybrid search and reranking.
- Add stricter Hadith citation validation.
- Improve conversation memory and follow-up question handling.
- Add collection-specific filters for Sahih al-Bukhari and Sahih Muslim.

---

**Disclaimer:** This project is developed for educational and learning purposes. Always verify Hadith text and references against reliable original sources.
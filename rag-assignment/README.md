# mcp-docs-rag

A small RAG pipeline over the **Model Context Protocol specification (2026-07-28 revision)**.
You ask a question about MCP, it pulls the matching spec sections out of a local Chroma
collection, and a local model (Ollama, `qwen2.5:7b`) answers from those sections only.

## Why this document set

I'm working through the MCP spec for agent work, and the 2026-07-28 revision changed a lot:
the `initialize` handshake is gone, sessions are gone, `ping` is gone, and `server/discover`
is new. A model that has only seen older MCP docs will answer those from memory and get them
wrong, so this is a good test bed for retrieval.

- 30 `.mdx` pages from [`modelcontextprotocol/modelcontextprotocol`](https://github.com/modelcontextprotocol/modelcontextprotocol)
  (`docs/specification/2026-07-28`), copied into `data/spec-2026-07-28/`
- ~40,000 words, 104 chunks after cleaning
- `schema.mdx` (~37k words of generated JSON schema) is left out - it is a schema dump, not prose

## Files

| file | what it does |
| --- | --- |
| `rag.py` | the whole pipeline - chunk, embed, store, retrieve, generate |
| `data/spec-2026-07-28/` | the 30 spec pages |
| `results/comparison.md` | the with/without RAG transcripts |
| `data/spec-2026-07-28/` | fetched from `modelcontextprotocol/modelcontextprotocol` -> `docs/specification/2026-07-28` (all `.mdx` except `schema.mdx`) |

## How it works

1. **Clean and chunk** - strip the YAML frontmatter, JSX tags (`<Note>`,
   `<Warning>`, `<Card>` ...), link definitions and `<div>` markers, then split on blank lines
   with fenced code blocks kept whole. Blocks are packed greedily into chunks of ~450 words
   (about 550-600 tokens) with a 60-word overlap, so a fact sitting on a boundary is still
   in one of the chunks.
2. **Embed and store** - `BAAI/bge-small-en-v1.5` (384 dims,
   `normalize_embeddings=True`) into a persistent Chroma collection with cosine space. Each
   chunk keeps `source`, `title` and `chunk_index` in its metadata. Re-running `python rag.py ingest`
   rebuilds the collection.
3. **Retrieve** - hybrid. The question is embedded (with bge's query prefix)
   and Chroma returns the vector ranking; a BM25 index over the same chunk texts returns a
   keyword ranking; the two lists are min-max normalised and averaged 50/50. I added the BM25
   side because pure vector search kept missing the changelog page on questions that name an
   exact identifier ("initialize", "ping") - that chunk is a list of nine changes and its
   embedding averages all of them.
4. **Generate** - the retrieved chunks go into the prompt as numbered excerpts
   (`[1] Tools (server/tools.mdx, chunk 4) ...`). The system prompt says: answer only from
   the excerpts, cite them like `[1]`, say so if they don't cover the question.

## Run it

Run these from the repo root (`requirements.txt` there has the rag deps too):

```bash
pip install -r requirements.txt
ollama pull qwen2.5:7b

python rag-assignment/rag.py ingest                      # builds rag-assignment/chroma_db/
python rag-assignment/rag.py retrieve "what does server/discover do?"
python rag-assignment/rag.py ask "what does server/discover do?"
python rag-assignment/rag.py compare                     # writes results/comparison.md
```

`OLLAMA_MODEL` and `OLLAMA_HOST` override the model / server if you want something else.

## Retrieval check

`python rag.py retrieve "how does a client tell the server which protocol version it speaks" -k 3`:

```
[1] versioning (basic/versioning.mdx #0)            score=0.94  vec=0.831
[2] discover (server/discover.mdx #0)               score=0.81  vec=0.792
[3] streamable-http (basic/transports/streamable-http.mdx #8)  score=0.65  vec=0.691
```

`python rag.py retrieve "what does server/discover do" -k 3`:

```
[1] discover (server/discover.mdx #0)               score=0.89  vec=0.807
[2] versioning (basic/versioning.mdx #0)            score=0.66  vec=0.626
[3] stdio (basic/transports/stdio.mdx #1)           score=0.60  vec=0.595
```

## With RAG vs without RAG

Same six questions, same model, temperature 0.2. Full transcripts in
[`results/comparison.md`](results/comparison.md).

**Model used for the run in `results/`:** Qwen2.5-1.5B-Instruct (Q4_K_M) on CPU through
llama.cpp. The scripts default to `qwen2.5:7b` through Ollama (`OLLAMA_MODEL`); I ran the
comparison on a smaller quantised model because the machine I ran it on had no Ollama.

### Example 1 - how a client states its protocol version

Without RAG:

> The MCP (Multi-Protocol Client) client tells the server which protocol version it is
> speaking by sending a message that includes the version number. This is typically done
> through a protocol known as the "version negotiation" or "protocol versioning" mechanism.

With RAG (top source `basic/versioning.mdx` #0, score 1.00):

> An MCP client tells the server which protocol version it is speaking now by declaring the
> protocol version in its `_meta` field on every request.

### Example 2 - `server/discover`

Without RAG:

> The "server/discover" request is a protocol used in the Internet Protocol (IP) suite,
> specifically in the Internet Control Message Protocol (ICMP) subprotocol. ... the client
> sends the server/discover request to the server, and the server responds with an ICMP echo
> reply message.

With RAG (top source `server/discover.mdx` #0, score 0.85):

> The server/discover request lets a client query a server's supported protocol versions,
> capabilities, and identity before sending any other requests. Servers **MUST** implement it.

### Score across the six questions

| question | without RAG | with RAG |
| --- | --- | --- |
| how a client states its protocol version | wrong - invented "Multi-Protocol Client" | right - `_meta` on every request |
| what happened to `initialize` / `notifications/initialized` | wrong - WebRTC | wrong - answered with the sessions change instead |
| what MRTR and `resultType` are | wrong - medical imaging | right - Multi Round-Trip Requests |
| what `server/discover` does | wrong - ICMP | right - servers MUST implement it |
| what replaced the HTTP GET endpoint | wrong - "HTTP POST" | half right - removed in Streamable HTTP, but the replacement is `subscriptions/listen` |
| what replaced `ping` and `logging/setLevel` | wrong - "metrics" | wrong - said `server/discover` replaced them |

3 of 6 with RAG were right, 1 half right, 2 wrong; 0 of 6 without RAG were right.
The two with-RAG misses both had the right chunk in the prompt - the 1.5B model picked a
neighbouring change out of the changelog list instead of the one asked about.

## Notes

- Retrieval had to be fixed twice. With `all-MiniLM-L6-v2` + pure vector search, the
  changelog chunk did not show up at all for the `initialize` question. Switching to
  `bge-small-en-v1.5` helped; adding BM25 (and scoring the vector side over every chunk so
  candidates that only BM25 found still get a real similarity) is what put the right chunk in
  the top 5 for all six questions.
- The chunker keeps fenced code blocks in one piece - splitting them on blank lines broke
  JSON examples into fragments that embedded badly.
- `chroma_db/` is gitignored; `python rag.py ingest` rebuilds it in about a minute.

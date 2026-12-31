import argparse
import os
import re
from pathlib import Path

import chromadb
import numpy as np
import requests
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).parent
DOCS = ROOT / "data" / "spec-2026-07-28"
DB = ROOT / "chroma_db"
RESULTS = ROOT / "results" / "comparison.md"
COLLECTION = "mcp_spec"
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")
CANDIDATES = 10

FRONTMATTER_RE = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)
JSX_RE = re.compile(r"</?(?:Note|Warning|Info|Tip|CardGroup|Card|Tabs|Tab)\b[^>]*?>")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
DIV_RE = re.compile(r"^\s*<div[^>]*/>\s*$", re.MULTILINE)
REF_LINK_RE = re.compile(r"^\[[^\]]+\]:\s+\S+.*$", re.MULTILINE)
TITLE_RE = re.compile(r"\Atitle:\s*(.+)$", re.MULTILINE)

RAG_SYSTEM = """You answer questions about the Model Context Protocol (MCP) specification.

Rules:
- Answer ONLY from the numbered context excerpts in the user message.
- Cite the excerpts you used in square brackets, like [1] or [2][4].
- If the excerpts do not contain the answer, say "The spec excerpts I have do not cover that." Do not fill the gap with outside knowledge.
- Quote the exact wording from the excerpt where it helps.
- Keep it to 3-6 sentences."""

PLAIN_SYSTEM = "You are a helpful assistant. Answer the question from your own knowledge."

QUESTIONS = [
    "How does an MCP client tell the server which protocol version it is speaking now?",
    "What happened to the initialize request and the notifications/initialized notification?",
    "What is MRTR in MCP and what does resultType have to do with it?",
    "What does the server/discover request do and who has to implement it?",
    "What replaced the HTTP GET endpoint for server-to-client notifications?",
    "What replaced ping and logging/setLevel?",
]


def clean_mdx(raw):
    text = FRONTMATTER_RE.sub("", raw)
    text = HTML_COMMENT_RE.sub("", text)
    text = JSX_RE.sub("\n", text)
    text = DIV_RE.sub("", text)
    text = REF_LINK_RE.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def page_title(raw, fallback):
    m = TITLE_RE.search(raw[:400])
    return m.group(1).strip() if m else fallback


def split_blocks(text):
    blocks, current, in_code = [], [], False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            current.append(line)
            if not in_code:
                blocks.append("\n".join(current).strip())
                current = []
            continue
        if in_code:
            current.append(line)
        elif line.strip() == "":
            if current:
                blocks.append("\n".join(current).strip())
                current = []
        else:
            current.append(line)
    if current:
        blocks.append("\n".join(current).strip())
    return [b for b in blocks if b]


def split_big_block(block, target_words):
    lines = block.splitlines()
    parts, current, n = [], [], 0
    for line in lines:
        w = len(line.split())
        if current and n + w > target_words:
            parts.append("\n".join(current))
            current, n = [], 0
        current.append(line)
        n += w
    if current:
        parts.append("\n".join(current))
    return parts


def chunk_text(text, target_words=450, overlap_words=60):
    blocks = []
    for block in split_blocks(text):
        if len(block.split()) > target_words:
            blocks.extend(split_big_block(block, target_words))
        else:
            blocks.append(block)

    chunks, current, n = [], [], 0
    for block in blocks:
        w = len(block.split())
        if current and n + w > target_words:
            chunks.append("\n\n".join(current))
            overlap, ow = [], 0
            for b in reversed(current):
                bw = len(b.split())
                if ow + bw > overlap_words:
                    break
                overlap.insert(0, b)
                ow += bw
            current, n = overlap, ow
        current.append(block)
        n += w
    if current:
        chunks.append("\n\n".join(current))
    return chunks


def load_chunks(docs_dir):
    docs_dir = Path(docs_dir)
    chunks = []
    for path in sorted(docs_dir.rglob("*.mdx")):
        raw = path.read_text(encoding="utf-8")
        rel = path.relative_to(docs_dir).as_posix()
        title = page_title(raw, path.stem)
        for i, text in enumerate(chunk_text(clean_mdx(raw))):
            chunks.append(
                {
                    "id": f"{rel}::{i:03d}",
                    "text": text,
                    "source": rel,
                    "title": title,
                    "chunk_index": i,
                }
            )
    return chunks


def ingest(docs_path=DOCS, db_path=DB, batch_size=32):
    chunks = load_chunks(docs_path)
    if not chunks:
        raise SystemExit(f"no .mdx files under {docs_path}")

    model = SentenceTransformer(EMBED_MODEL)
    client = chromadb.PersistentClient(path=str(db_path))
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    collection = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})

    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        vectors = model.encode([c["text"] for c in batch], normalize_embeddings=True).tolist()
        collection.add(
            ids=[c["id"] for c in batch],
            documents=[c["text"] for c in batch],
            metadatas=[
                {"source": c["source"], "title": c["title"], "chunk_index": c["chunk_index"]}
                for c in batch
            ],
            embeddings=vectors,
        )
        print(f"  embedded {min(start + batch_size, len(chunks))}/{len(chunks)}")

    print(f"\nstored {len(chunks)} chunks in {db_path} (collection '{COLLECTION}', model {EMBED_MODEL})")
    return len(chunks)


_state = {}


def tokens(text):
    return re.findall(r"[a-z0-9_]+", text.lower())


def retriever():
    if not _state:
        client = chromadb.PersistentClient(path=str(DB))
        collection = client.get_collection(COLLECTION)
        stored = collection.get(include=["documents", "metadatas"])
        _state["collection"] = collection
        _state["model"] = SentenceTransformer(EMBED_MODEL)
        _state["ids"] = stored["ids"]
        _state["texts"] = stored["documents"]
        _state["metas"] = stored["metadatas"]
        _state["index"] = {cid: i for i, cid in enumerate(stored["ids"])}
        _state["bm25"] = BM25Okapi([tokens(t) for t in stored["documents"]])
    return _state


def retrieve(question, k=5):
    s = retriever()
    vector = s["model"].encode([QUERY_PREFIX + question], normalize_embeddings=True).tolist()
    result = s["collection"].query(query_embeddings=vector, n_results=len(s["ids"]))

    vec_ids = result["ids"][0][:CANDIDATES]
    vec_sim = dict(zip(result["ids"][0], (1 - d for d in result["distances"][0])))

    bm25_scores = s["bm25"].get_scores(tokens(question))
    bm25_top = list(np.argsort(-bm25_scores)[:CANDIDATES])

    candidates = list(dict.fromkeys([s["index"][i] for i in vec_ids] + bm25_top))
    v = np.array([vec_sim.get(s["ids"][c], 0.0) for c in candidates])
    b = np.array([bm25_scores[c] for c in candidates])
    v = (v - v.min()) / (v.max() - v.min() + 1e-9)
    b = (b - b.min()) / (b.max() - b.min() + 1e-9)
    score = 0.5 * v + 0.5 * b

    hits = []
    for i in np.argsort(-score)[:k]:
        c = candidates[i]
        meta = s["metas"][c]
        hits.append(
            {
                "text": s["texts"][c],
                "source": meta["source"],
                "title": meta["title"],
                "chunk_index": meta["chunk_index"],
                "score": float(score[i]),
                "vector_sim": float(vec_sim.get(s["ids"][c], 0.0)),
            }
        )
    return hits


def build_context(chunks):
    parts = []
    for i, chunk in enumerate(chunks, 1):
        parts.append(f"[{i}] {chunk['title']} ({chunk['source']}, chunk {chunk['chunk_index']})\n{chunk['text']}")
    return "\n\n---\n\n".join(parts)


def build_rag_messages(question, chunks):
    user = f"Context excerpts from the MCP specification:\n\n{build_context(chunks)}\n\nQuestion: {question}"
    return [
        {"role": "system", "content": RAG_SYSTEM},
        {"role": "user", "content": user},
    ]


def ask_ollama(messages, model=OLLAMA_MODEL, temperature=0.2):
    resp = requests.post(
        f"{OLLAMA_HOST}/api/chat",
        json={
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        },
        timeout=300,
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"].strip()


def answer_with_rag(question, k=5):
    chunks = retrieve(question, k)
    answer = ask_ollama(build_rag_messages(question, chunks))
    return {"answer": answer, "chunks": chunks}


def answer_without_rag(question):
    return ask_ollama(
        [
            {"role": "system", "content": PLAIN_SYSTEM},
            {"role": "user", "content": question},
        ]
    )


def compare(model=OLLAMA_MODEL, out=RESULTS):
    os.environ["OLLAMA_MODEL"] = model
    lines = ["# With RAG vs without RAG", "", f"Model: {model} (Ollama, temperature 0.2)", ""]

    for q in QUESTIONS:
        plain = answer_without_rag(q)
        rag = answer_with_rag(q)
        top = rag["chunks"][0]
        print(f"\nQ: {q}\n  without: {plain[:120]!r}\n  with:    {rag['answer'][:120]!r}")

        lines.append(f"## {q}\n")
        lines.append("**Without RAG**\n")
        lines.append(f"> {plain}\n")
        lines.append("**With RAG**\n")
        lines.append(f"> {rag['answer']}\n")
        lines.append(
            f"Top source: `{top['source']}` (chunk {top['chunk_index']}, score {top['score']:.2f})\n"
        )

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nwrote {out}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("ingest")

    p_ret = sub.add_parser("retrieve")
    p_ret.add_argument("question")
    p_ret.add_argument("-k", type=int, default=5)

    p_ask = sub.add_parser("ask")
    p_ask.add_argument("question")
    p_ask.add_argument("-k", type=int, default=5)

    p_cmp = sub.add_parser("compare")
    p_cmp.add_argument("--model", default=OLLAMA_MODEL)

    args = ap.parse_args()

    if args.cmd == "ingest":
        ingest()
    elif args.cmd == "retrieve":
        for i, hit in enumerate(retrieve(args.question, args.k), 1):
            print(
                f"\n[{i}] {hit['title']} ({hit['source']} #{hit['chunk_index']})  "
                f"score={hit['score']:.2f}  vec={hit['vector_sim']:.3f}"
            )
            print("-" * 70)
            print(hit["text"][:700])
    elif args.cmd == "ask":
        result = answer_with_rag(args.question, args.k)
        print(result["answer"])
        print("\nSources:")
        for i, chunk in enumerate(result["chunks"], 1):
            print(f"  [{i}] {chunk['title']} - {chunk['source']} (score {chunk['score']:.2f})")
    elif args.cmd == "compare":
        compare(args.model)


if __name__ == "__main__":
    main()

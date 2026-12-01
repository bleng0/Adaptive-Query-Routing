import argparse
import json

from app.config import DOCS_DIR, INDEX_DIR
from app.graph import build_graph, extract_triples, save_graph
from app.hybrid import HybridIndex
from app.ingest import chunk_documents, load_documents
from app.llm import OllamaClient


def main() -> None:
    parser = argparse.ArgumentParser(description="Build RouteLens hybrid and graph indexes")
    parser.add_argument("--skip-graph", action="store_true", help="Skip LLM triple extraction")
    args = parser.parse_args()

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    sections = load_documents(DOCS_DIR)
    chunks = chunk_documents(sections)
    (INDEX_DIR / "chunks.json").write_text(
        json.dumps([c.to_dict() for c in chunks], indent=2),
        encoding="utf-8",
    )

    client = OllamaClient()
    index = HybridIndex()
    index.build(chunks, client, INDEX_DIR)

    nodes = 0
    edges = 0
    skipped = 0
    if not args.skip_graph:
        triples, report = extract_triples(chunks, client, INDEX_DIR / "triples_cache.json")
        g = build_graph(triples)
        save_graph(g, INDEX_DIR)
        nodes = g.number_of_nodes()
        edges = g.number_of_edges()
        skipped = report["skipped_chunks"]
        print(f"Report: {report}")

    print(f"Built: {len(chunks)} chunks, {nodes} nodes, {edges} edges, {skipped} skipped")


if __name__ == "__main__":
    main()

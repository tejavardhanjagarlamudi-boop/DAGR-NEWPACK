#!/usr/bin/env python3
"""
Regenerate the ChromaDB embedding index for all blocks and predefined DAGs in the Library.

Run from project root:
  poetry run python scripts/generate_embeddings.py
  poetry run python scripts/generate_embeddings.py --packages packs.sample,packs.risk
  poetry run python scripts/generate_embeddings.py -v
"""

import argparse
from runtime.library import Library


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load all blocks from the Library and rebuild the ChromaDB embedding index."
    )
    parser.add_argument(
        "--packages",
        type=str,
        default=None,
        help="Comma-separated package names (e.g. packs.sample,packs.risk). Default: packs.sample, packs.risk",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Print block and DAG IDs after rebuilding.",
    )
    args = parser.parse_args()

    lib = Library()
    if args.packages:
        packages = [p.strip() for p in args.packages.split(",") if p.strip()]
        if packages:
            lib.set_packages(packages)  # reloads blocks/DAGs and rebuilds embeddings
    else:
        lib.get_embedding_store().build_from_library(lib)  # rebuild index from loaded blocks/DAGs

    blocks = lib.get_blocks()
    dags = lib.get_predefined_dags()
    print(f"Embeddings updated: {len(blocks)} blocks, {len(dags)} predefined DAGs indexed.")
    print("Persist path: .chroma/")

    if args.verbose:
        block_ids = [b.get_block_id() for b in blocks]
        dag_ids = list(lib.predefined_dags.keys())
        print(f"  Blocks: {', '.join(block_ids)}")
        print(f"  DAGs: {', '.join(dag_ids)}")


if __name__ == "__main__":
    main()

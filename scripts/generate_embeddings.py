#!/usr/bin/env python3
"""
Regenerate the ChromaDB embedding index for all blocks and predefined DAGs in the Library.

Run via Poetry (from anywhere):
  poetry run generate-embeddings
  poetry run generate-embeddings --packages packs.sample,packs.risk
  poetry run generate-embeddings -v

Run via Python (from project root):
  python scripts/generate_embeddings.py
  python scripts/generate_embeddings.py --packages packs.sample,packs.risk
  python scripts/generate_embeddings.py -v
"""
# When run as a script (not via Poetry entry point), ensure project root is on sys.path
if __name__ == "__main__":
    import sys
    from pathlib import Path
    _root = Path(__file__).resolve().parent.parent
    if str(_root) not in sys.path:
        sys.path.insert(0, str(_root))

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

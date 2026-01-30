"""
EmbeddingStore: a self-contained ChromaDB-backed store for blocks and DAGs.

Builds an embedding database from the Library (blocks + predefined DAGs) and provides
semantic search and listing APIs for use by the Library and agents.

Uses Azure OpenAI embeddings when AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY are set;
otherwise falls back to Chroma's default local embedding function.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, List, Literal, Optional, Union, cast

import numpy as np
import chromadb
from chromadb import Documents, EmbeddingFunction, Embeddings
from chromadb.config import Settings
from chromadb.utils import embedding_functions
from dotenv import load_dotenv

from runtime.dataframe_schema import DataFrameSchema
from runtime.embedding_models import (
    BlockDocumentInput,
    BlockIOChromaMetadata,
    BlockSearchResult,
    DAGDocumentInput,
    DAGSearchResult,
    LibrarySearchResult,
)

if TYPE_CHECKING:
    from runtime.library import Library

# Load .env from project root (parent of runtime/)
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

# ChromaDB ID prefixes to avoid collisions between blocks and DAGs
BLOCK_ID_PREFIX = "block:"
DAG_ID_PREFIX = "dag:"

# Azure OpenAI embedding config (optional)
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
AZURE_OPENAI_EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-ada-002")


def _parse_azure_endpoint_base(full_url: str) -> tuple[str, str]:
    """Parse a full Azure OpenAI URL into base endpoint and api_version."""
    base, version = "", ""
    # e.g. https://xxx.cognitiveservices.azure.com/openai/deployments/gpt-4o/chat/completions?api-version=2025-01-01-preview
    match = re.match(
        r"(https://[^/]+)/openai/deployments/[^/]+/[^?]+\?api-version=([^&]+)",
        full_url.strip(),
    )
    if match:
        base = match.group(1)
        version = match.group(2)
    return base, version


class AzureOpenAIEmbeddingFunction(EmbeddingFunction):
    """ChromaDB embedding function using Azure OpenAI embeddings."""

    def __init__(
        self,
        azure_endpoint: str,
        api_key: str,
        deployment: str = "text-embedding-ada-002",
        api_version: str = "2024-02-15-preview",
    ):
        from langchain_openai import AzureOpenAIEmbeddings
        from pydantic import SecretStr

        self._embeddings = AzureOpenAIEmbeddings(
            azure_endpoint=azure_endpoint,
            api_key=SecretStr(api_key),
            azure_deployment=deployment,
            api_version=api_version,
        )

    def __call__(self, input: Documents) -> Embeddings:
        vectors = self._embeddings.embed_documents(list(input))
        # Chroma expects List[ndarray]; LangChain returns List[List[float]]
        return [np.array(v, dtype=np.float32) for v in vectors]


def _get_embedding_function():  # type: ignore[no-any-return]
    """Return Azure OpenAI embedding function if configured, else Chroma default (local)."""
    endpoint = AZURE_OPENAI_ENDPOINT.strip()
    key = (AZURE_OPENAI_API_KEY or "").strip()
    if endpoint and key:
        base, version = _parse_azure_endpoint_base(endpoint)
        if not base:
            base = endpoint
        if not version:
            version = AZURE_OPENAI_API_VERSION
        return AzureOpenAIEmbeddingFunction(
            azure_endpoint=base,
            api_key=key,
            deployment=AZURE_OPENAI_EMBEDDING_DEPLOYMENT,
            api_version=version,
        )
    return embedding_functions.DefaultEmbeddingFunction()


def _normalize_dataframe_schema(schema: Any) -> Optional[DataFrameSchema]:
    """Convert dict or DataFrameSchema to DataFrameSchema."""
    if schema is None:
        return None
    if isinstance(schema, DataFrameSchema):
        return schema
    if isinstance(schema, dict):
        try:
            return DataFrameSchema.model_validate(schema)
        except Exception:
            return None
    return None


def _block_doc_inputs_from_library(library: "Library") -> List[BlockDocumentInput]:
    """Build BlockDocumentInput list from Library blocks."""
    from pydantic import BaseModel

    result: List[BlockDocumentInput] = []
    for block in library.get_blocks():
        mod = block.__class__.__module__
        pack = "unknown"
        if mod.startswith("packs."):
            parts = mod.split(".")
            pack = parts[1] if len(parts) > 1 else "unknown"
        inp = block.get_block_inputs()
        out = block.get_block_outputs()
        input_fields = list(inp.model_fields.keys()) if issubclass(inp, BaseModel) else []
        output_fields = list(out.model_fields.keys()) if issubclass(out, BaseModel) else []
        input_descriptions = block.get_input_descriptions()
        output_descriptions = block.get_output_descriptions()
        input_dataframe_schemas = block.get_block_input_dataframe_schemas()
        output_dataframe_schemas = block.get_block_output_dataframe_schemas()
        result.append(
            BlockDocumentInput(
                block_id=block.get_block_id(),
                name=block.get_block_name(),
                description=block.get_block_description(),
                pack=pack,
                input_fields=input_fields,
                output_fields=output_fields,
                input_descriptions=input_descriptions,
                output_descriptions=output_descriptions,
                input_dataframe_schemas=input_dataframe_schemas,
                output_dataframe_schemas=output_dataframe_schemas,
            )
        )
    return result


def _dag_doc_inputs_from_library(library: "Library") -> List[DAGDocumentInput]:
    """Build DAGDocumentInput list from Library predefined DAGs."""
    result: List[DAGDocumentInput] = []
    for dag_id, dag in library.predefined_dags.items():
        block_ids = list({n.blockId for n in dag.nodes.values()})
        result.append(
            DAGDocumentInput(
                dag_id=dag_id,
                node_count=len(dag.nodes),
                edge_count=len(dag.edges),
                block_ids=block_ids,
            )
        )
    return result


class EmbeddingStore:
    """
    Self-contained ChromaDB client and collection for DAGR library embeddings.

    - Persists to `persist_directory` (default: .chroma in cwd).
    - Uses Azure OpenAI embeddings when AZURE_OPENAI_* env vars are set; otherwise
      Chroma's DefaultEmbeddingFunction (all-MiniLM-L6-v2, runs locally).
    - Single collection `dagr_library` with metadata `kind`: "block" | "dag".

    API for Library and agents:
      - build_from_library(library)  (re)build the embedding DB from blocks and DAGs
      - search(query, kind=None, n_results=10)  semantic search; kind in ("block","dag") or None
      - get_block_ids()  all stored block IDs
      - get_dag_ids()    all stored DAG IDs
    """

    def __init__(
        self,
        persist_directory: str = ".chroma",
        collection_name: str = "dagr_library",
    ):
        self._persist_directory = Path(persist_directory)
        self._collection_name = collection_name
        self._client: Optional[Any] = None
        self._collection: Optional[Any] = None
        self._embedding_function = _get_embedding_function()

    def _ensure_client(self) -> Any:
        if self._client is None:
            self._persist_directory.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(
                path=str(self._persist_directory),
                settings=Settings(anonymized_telemetry=False),
            )
        return self._client

    def _get_collection(self) -> Any:
        client = self._ensure_client()
        coll = self._collection
        if coll is None:
            coll = client.get_or_create_collection(
                name=self._collection_name,
                embedding_function=self._embedding_function,
            )
            self._collection = coll
        return coll

    def build_from_library(self, library: "Library") -> None:
        """
        (Re)build the embedding database from the given Library.

        Recreates the collection and indexes all blocks and predefined DAGs.
        Safe to call multiple times (e.g. after set_packages or on startup).
        """
        client = self._ensure_client()
        try:
            client.delete_collection(name=self._collection_name)
        except Exception:
            pass
        coll = client.get_or_create_collection(
            name=self._collection_name,
            embedding_function=self._embedding_function,
        )
        self._collection = coll

        blocks = _block_doc_inputs_from_library(library)
        if blocks:
            coll.add(
                ids=[f"{BLOCK_ID_PREFIX}{b.block_id}" for b in blocks],
                documents=[b.to_document_text() for b in blocks],
                metadatas=[b.to_chroma_metadata().to_chroma_metadatas() for b in blocks],
            )
            # Add one document per input/output description for semantic search over I/O descriptions.
            # For DataFrame fields use schema-based description (table + columns); else use field_description.
            io_ids: List[str] = []
            io_docs: List[str] = []
            io_metadatas: List[dict] = []
            for b in blocks:
                meta = b.to_chroma_metadata()
                input_field_names = set(b.input_descriptions) | set(b.input_dataframe_schemas)
                for field_name in input_field_names:
                    field_desc = b.input_descriptions.get(field_name, "")
                    doc_text = field_desc or ""
                    schema = _normalize_dataframe_schema(b.input_dataframe_schemas.get(field_name))
                    if schema is not None:
                        doc_text = schema.to_document_text("input", b.name, field_name)
                    if doc_text:
                        io_ids.append(f"{BLOCK_ID_PREFIX}{b.block_id}:in:{field_name}")
                        io_docs.append(f"{b.name} input {field_name}: {doc_text}")
                        io_metadatas.append(
                            BlockIOChromaMetadata(
                                kind="block_io",
                                block_id=b.block_id,
                                name=b.name,
                                description=b.description,
                                pack=b.pack,
                                input_fields=meta.input_fields,
                                output_fields=meta.output_fields,
                                direction="input",
                                field_name=field_name,
                                field_description=doc_text,
                            ).to_chroma_metadatas()
                        )
                output_field_names = set(b.output_descriptions) | set(b.output_dataframe_schemas)
                for field_name in output_field_names:
                    field_desc = b.output_descriptions.get(field_name, "")
                    doc_text = field_desc or ""
                    schema = _normalize_dataframe_schema(b.output_dataframe_schemas.get(field_name))
                    if schema is not None:
                        doc_text = schema.to_document_text("output", b.name, field_name)
                    if doc_text:
                        io_ids.append(f"{BLOCK_ID_PREFIX}{b.block_id}:out:{field_name}")
                        io_docs.append(f"{b.name} output {field_name}: {doc_text}")
                        io_metadatas.append(
                            BlockIOChromaMetadata(
                                kind="block_io",
                                block_id=b.block_id,
                                name=b.name,
                                description=b.description,
                                pack=b.pack,
                                input_fields=meta.input_fields,
                                output_fields=meta.output_fields,
                                direction="output",
                                field_name=field_name,
                                field_description=doc_text,
                            ).to_chroma_metadatas()
                        )
            if io_ids:
                coll.add(ids=io_ids, documents=io_docs, metadatas=io_metadatas)

        dags = _dag_doc_inputs_from_library(library)
        if dags:
            coll.add(
                ids=[f"{DAG_ID_PREFIX}{d.dag_id}" for d in dags],
                documents=[d.to_document_text() for d in dags],
                metadatas=[d.to_chroma_metadata().to_chroma_metadatas() for d in dags],
            )

    def search(
        self,
        query: str,
        kind: Optional[Literal["block", "dag"]] = None,
        n_results: int = 10,
    ) -> List[LibrarySearchResult]:
        """
        Semantic search over blocks and DAGs.

        - query: free-text search (e.g. "ingest prices and positions", "VaR backtesting").
        - kind: restrict to "block", "dag", or None for both.
        - n_results: max hits to return.

        Returns a list of BlockSearchResult and/or DAGSearchResult, ordered by similarity.
        """
        coll = self._get_collection()
        if kind == "block":
            where: Optional[Any] = cast(Any, {"kind": {"$in": ["block", "block_io"]}})
        elif kind == "dag":
            where = {"kind": "dag"}
        else:
            where = None
        res = coll.query(
            query_texts=[query],
            n_results=n_results,
            where=where,
            include=["metadatas", "distances"],
        )
        out: List[LibrarySearchResult] = []
        seen_block_ids: set[str] = set()
        ids = res.get("ids") or [[]]
        metadatas = res.get("metadatas") or [[]]
        distances = res.get("distances") or [[]]
        block_hits: List[tuple[float, BlockSearchResult]] = []
        dag_hits: List[DAGSearchResult] = []
        for i, id_ in enumerate(ids[0] if ids else []):
            meta = (metadatas[0][i] if metadatas and i < len(metadatas[0]) else {}) or {}
            dist = (distances[0][i] if distances and i < len(distances[0]) else None) or 0.0
            if id_.startswith(BLOCK_ID_PREFIX):
                hit = BlockSearchResult.from_chroma_hit(id_, meta, dist)
                block_hits.append((hit.score, hit))
            else:
                dag_hits.append(DAGSearchResult.from_chroma_hit(id_, meta, dist))
        # Deduplicate block hits by block_id, keeping highest score
        for score, hit in sorted(block_hits, key=lambda x: -x[0]):
            if hit.block_id not in seen_block_ids:
                seen_block_ids.add(hit.block_id)
                out.append(hit)
        for d in dag_hits:
            out.append(d)
        # Restore order by score (descending)
        out.sort(key=lambda r: r.score if hasattr(r, "score") else 0.0, reverse=True)
        return out

    def get_block_ids(self) -> List[str]:
        """Return all stored block IDs (main block documents only, not I/O description docs)."""
        coll = self._get_collection()
        res = coll.get(where={"kind": "block"}, include=[])
        ids = res.get("ids") or []
        return [
            x.replace(BLOCK_ID_PREFIX, "", 1)
            for x in ids
            if x.startswith(BLOCK_ID_PREFIX) and ":in:" not in x and ":out:" not in x
        ]

    def get_dag_ids(self) -> List[str]:
        """Return all stored DAG IDs (from Chroma metadata)."""
        coll = self._get_collection()
        res = coll.get(where={"kind": "dag"}, include=[])
        ids = res.get("ids") or []
        return [x.replace(DAG_ID_PREFIX, "", 1) for x in ids if x.startswith(DAG_ID_PREFIX)]

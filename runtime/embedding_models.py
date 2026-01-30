"""
Pydantic models for ChromaDB embedding storage and search results.

These driver models define the shape of data stored in ChromaDB (ids, documents, metadatas)
and the structures returned from semantic search for use by the Library and agents.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field


# ----- ChromaDB storage: metadata / document structures -----


class BlockIOChromaMetadata(BaseModel):
    """Metadata for a block input/output description document. All values Chroma-safe."""

    kind: Literal["block_io"] = "block_io"
    block_id: str = Field(description="Block ID (for mapping hit back to block)")
    name: str = Field(description="Block name")
    description: str = Field(description="Block description")
    pack: str = Field(description="Pack name")
    input_fields: str = Field(description="JSON-encoded list of input field names")
    output_fields: str = Field(description="JSON-encoded list of output field names")
    direction: Literal["input", "output"] = Field(description="Input or output")
    field_name: str = Field(description="Field identifier")
    field_description: str = Field(description="Description of the field")

    def to_chroma_metadatas(self) -> dict[str, str | int | float | bool]:
        return self.model_dump()


class BlockChromaMetadata(BaseModel):
    """Metadata stored in ChromaDB for a block document. All values are Chroma-safe (str, int, float, bool)."""

    kind: Literal["block"] = "block"
    block_id: str
    name: str
    description: str
    pack: str
    input_fields: str = Field(description="JSON-encoded list of input field names")
    output_fields: str = Field(description="JSON-encoded list of output field names")

    def get_input_fields_list(self) -> List[str]:
        return json.loads(self.input_fields) if self.input_fields else []

    def get_output_fields_list(self) -> List[str]:
        return json.loads(self.output_fields) if self.output_fields else []

    def to_chroma_metadatas(self) -> dict[str, str | int | float | bool]:
        return self.model_dump()


class DAGChromaMetadata(BaseModel):
    """Metadata stored in ChromaDB for a DAG document. All values are Chroma-safe."""

    kind: Literal["dag"] = "dag"
    dag_id: str
    node_count: int
    edge_count: int
    block_ids: str = Field(description="JSON-encoded list of block IDs used in the DAG")

    def get_block_ids_list(self) -> List[str]:
        return json.loads(self.block_ids) if self.block_ids else []

    def to_chroma_metadatas(self) -> dict[str, str | int | float | bool]:
        return self.model_dump()


# ----- Inputs for building the store (from Library) -----


class BlockDocumentInput(BaseModel):
    """Input to add a block to the embedding store. Built from BlockTemplate."""

    block_id: str
    name: str
    description: str
    pack: str
    input_fields: List[str] = Field(default_factory=list)
    output_fields: List[str] = Field(default_factory=list)
    input_descriptions: Dict[str, str] = Field(default_factory=dict, description="Input identifier to description")
    output_descriptions: Dict[str, str] = Field(default_factory=dict, description="Output identifier to description")
    input_dataframe_schemas: Dict[str, Any] = Field(
        default_factory=dict,
        description="Input field name -> DataFrameSchema or dict for DataFrame fields",
    )
    output_dataframe_schemas: Dict[str, Any] = Field(
        default_factory=dict,
        description="Output field name -> DataFrameSchema or dict for DataFrame fields",
    )

    def to_document_text(self) -> str:
        in_f = ", ".join(self.input_fields) if self.input_fields else "none"
        out_f = ", ".join(self.output_fields) if self.output_fields else "none"
        return (
            f"{self.name}. {self.description} "
            f"Pack: {self.pack}. "
            f"Inputs: {in_f}. Outputs: {out_f}."
        )

    def to_chroma_metadata(self) -> BlockChromaMetadata:
        return BlockChromaMetadata(
            kind="block",
            block_id=self.block_id,
            name=self.name,
            description=self.description,
            pack=self.pack,
            input_fields=json.dumps(self.input_fields),
            output_fields=json.dumps(self.output_fields),
        )


class DAGDocumentInput(BaseModel):
    """Input to add a DAG to the embedding store. Built from DAG + Library."""

    dag_id: str
    node_count: int
    edge_count: int
    block_ids: List[str] = Field(default_factory=list)

    def to_document_text(self) -> str:
        blocks = ", ".join(self.block_ids) if self.block_ids else "none"
        return (
            f"Predefined DAG {self.dag_id} with {self.node_count} nodes and {self.edge_count} edges. "
            f"Uses blocks: {blocks}."
        )

    def to_chroma_metadata(self) -> DAGChromaMetadata:
        return DAGChromaMetadata(
            kind="dag",
            dag_id=self.dag_id,
            node_count=self.node_count,
            edge_count=self.edge_count,
            block_ids=json.dumps(self.block_ids),
        )


# ----- Search results (returned by EmbeddingStore.search) -----
class BlockSearchResult(BaseModel):
    """A block hit from semantic search over the embedding store."""

    block_id: str
    name: str
    description: str
    pack: str
    input_fields: List[str] = Field(default_factory=list)
    output_fields: List[str] = Field(default_factory=list)
    score: float = Field(description="Similarity score (higher is more similar)")

    @classmethod
    def from_chroma_hit(
        cls,
        id_: str,
        metadata: dict[str, Any],
        distance: Optional[float] = None,
    ) -> BlockSearchResult:
        # Chroma id is "block:{block_id}" or "block:{block_id}:in:{field}" / "block:{block_id}:out:{field}"
        if ":in:" in id_ or ":out:" in id_:
            block_id = metadata.get("block_id", "")
        else:
            block_id = id_.replace("block:", "", 1) if id_.startswith("block:") else id_
        input_fields = json.loads(metadata.get("input_fields") or "[]")
        output_fields = json.loads(metadata.get("output_fields") or "[]")
        score = 1.0 / (1.0 + (distance or 0.0))
        return cls(
            block_id=block_id,
            name=metadata.get("name", ""),
            description=metadata.get("description", ""),
            pack=metadata.get("pack", ""),
            input_fields=input_fields,
            output_fields=output_fields,
            score=round(score, 4),
        )


class DAGSearchResult(BaseModel):
    """A DAG hit from semantic search over the embedding store."""

    dag_id: str
    node_count: int
    edge_count: int
    block_ids: List[str] = Field(default_factory=list)
    score: float = Field(description="Similarity score (higher is more similar)")

    @classmethod
    def from_chroma_hit(
        cls,
        id_: str,
        metadata: dict[str, Any],
        distance: Optional[float] = None,
    ) -> DAGSearchResult:
        dag_id = id_.replace("dag:", "", 1) if id_.startswith("dag:") else id_
        block_ids = json.loads(metadata.get("block_ids") or "[]")
        score = 1.0 / (1.0 + (distance or 0.0))
        return cls(
            dag_id=dag_id,
            node_count=int(metadata.get("node_count", 0)),
            edge_count=int(metadata.get("edge_count", 0)),
            block_ids=block_ids,
            score=round(score, 4),
        )


LibrarySearchResult = Union[BlockSearchResult, DAGSearchResult]

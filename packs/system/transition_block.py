"""
Standard transition block for converting upstream block output into downstream block input.

Used between blocks in a DAG when data must be transformed from one block's output schema
to another block's input schema. The data transformation is described by an optional
text configuration (future: domain-specific language).
"""

from typing import Type, Dict, Any
from pydantic import BaseModel, Field
from template.block_template import BlockTemplate


class TransitionInputs(BaseModel):
    """Upstream output data passed into the transition (generic payload)."""
    data: Dict[str, Any] = Field(default_factory=dict, description="Output data from the upstream block")


class TransitionOutputs(BaseModel):
    """Downstream input data produced by the transition (generic payload)."""
    data: Dict[str, Any] = Field(default_factory=dict, description="Input data for the downstream block")


class TransitionConfig(BaseModel):
    """
    Optional data transformation configuration.
    For now a text block describing the mapping; in the future a DSL may be used.
    """
    data_transformation_config: str | None = Field(
        default=None,
        description="Text description of how to map upstream output to downstream input (future: DSL)"
    )


class TransitionBlock(BlockTemplate[TransitionInputs, TransitionOutputs, TransitionConfig]):
    """
    Standard block that sits between two blocks in a DAG to represent (and eventually
    perform) the transformation from upstream output to downstream input.

    Currently executes as a pass-through: output data equals input data. The
    data_transformation_config is descriptive only; when a DSL is implemented,
    execute() will apply that transformation.
    """

    def get_block_config(self) -> type[TransitionConfig]:
        return TransitionConfig

    def get_block_name(self) -> str:
        return "Transition"

    def get_block_id(self) -> str:
        return "transition"

    def get_block_description(self) -> str:
        return (
            "\\textbf{Converts upstream block output into downstream block input.} "
            "Optional \\texttt{data\\_transformation} configuration describes the mapping (future: a small DSL). "
            "Use this block when you need a typed handoff between DAG nodes without duplicating business logic."
        )

    def get_block_inputs(self) -> type[BaseModel]:
        return TransitionInputs

    def get_block_outputs(self) -> type[BaseModel]:
        return TransitionOutputs

    def execute(self, *args, **kwargs) -> TransitionOutputs:
        inputs = self._extract_inputs(*args, **kwargs)
        # Pass-through: output data = input data. Future: apply data_transformation_config (DSL).
        return TransitionOutputs(data=dict(inputs.data))

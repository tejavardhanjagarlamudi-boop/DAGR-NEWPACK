from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel, Field

class Block08Inputs(BaseModel):
    pass  # Add input fields as needed

class Block08Outputs(BaseModel):
    result: str = Field(description="Output result string")

class Block08Config(BaseModel):
    enabled: bool = True

class Block08(BlockTemplate[Block08Inputs, Block08Outputs, Block08Config]):
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[Block08Config]:
        return Block08Config
    
    def execute(self, *args, **kwargs) -> Block08Outputs:
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        if not config.enabled:
            return Block08Outputs(result="Block08 disabled")
        
        # Process inputs and return output
        return Block08Outputs(result="Block08 executed")
    
    def get_block_name(self) -> str:
        return "Sample 8"
    
    def get_block_description(self) -> str:
        return (
            "\\textbf{Sample demo block 8.} Part of the \\textbf{sample} pack for integration tests, UI smoke tests, and DAG walkthroughs. "
            "Implements a minimal input/output contract so pipelines can be validated end-to-end without domain-specific risk math. "
            "Ideal for screenshots and tutorials where readable \\textbf{block names} and \\textbf{descriptions} matter more than compute. "
            "Example equivalence: $a \\equiv b$. Pure \\LaTeX{} markup."
        )
    
    def get_block_inputs(self) -> Type[Block08Inputs]:
        return Block08Inputs
    
    def get_block_outputs(self) -> Type[Block08Outputs]:
        return Block08Outputs
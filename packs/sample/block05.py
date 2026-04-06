from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel, Field

class Block05Inputs(BaseModel):
    pass  # Add input fields as needed

class Block05Outputs(BaseModel):
    result: str = Field(description="Output result string")

class Block05Config(BaseModel):
    enabled: bool = True

class Block05(BlockTemplate[Block05Inputs, Block05Outputs, Block05Config]):
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[Block05Config]:
        return Block05Config
    
    def execute(self, *args, **kwargs) -> Block05Outputs:
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        if not config.enabled:
            return Block05Outputs(result="Block05 disabled")
        
        # Process inputs and return output
        return Block05Outputs(result="Block05 executed")
    
    def get_block_name(self) -> str:
        return "Sample 5"
    
    def get_block_description(self) -> str:
        return (
            "\\textbf{Sample demo block 5.} Part of the \\textbf{sample} pack for integration tests, UI smoke tests, and DAG walkthroughs. "
            "Implements a minimal input/output contract so pipelines can be validated end-to-end without domain-specific risk math. "
            "Suitable for demonstrating retries, idempotency checks, or logging without coupling to market data. "
            "Documentation-only example: $\\Delta t \\le \\varepsilon$. Pure \\LaTeX{} markup."
        )
    
    def get_block_inputs(self) -> Type[Block05Inputs]:
        return Block05Inputs
    
    def get_block_outputs(self) -> Type[Block05Outputs]:
        return Block05Outputs
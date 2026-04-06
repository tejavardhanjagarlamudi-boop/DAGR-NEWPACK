from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel, Field

class Block03Inputs(BaseModel):
    pass  # Add input fields as needed

class Block03Outputs(BaseModel):
    result: str = Field(description="Output result string")

class Block03Config(BaseModel):
    enabled: bool = True

class Block03(BlockTemplate[Block03Inputs, Block03Outputs, Block03Config]):
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[Block03Config]:
        return Block03Config
    
    def execute(self, *args, **kwargs) -> Block03Outputs:
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        if not config.enabled:
            return Block03Outputs(result="Block03 disabled")
        
        # Process inputs and return output
        return Block03Outputs(result="Block03 executed")
    
    def get_block_name(self) -> str:
        return "Sample 3"
    
    def get_block_description(self) -> str:
        return (
            "\\textbf{Sample demo block 3.} Part of the \\textbf{sample} pack for integration tests, UI smoke tests, and DAG walkthroughs. "
            "Implements a minimal input/output contract so pipelines can be validated end-to-end without domain-specific risk math. "
            "Execution is intentionally trivial so schedulers and serializers can be stress-tested independently of quantitative detail. "
            "Express toy identities like $V_{t+1} = V_t$ when documenting hypothetical flows. "
            "This string is pure \\LaTeX{} markup (\\textbf{bold} for emphasis)."
        )
    
    def get_block_inputs(self) -> Type[Block03Inputs]:
        return Block03Inputs
    
    def get_block_outputs(self) -> Type[Block03Outputs]:
        return Block03Outputs
from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel, Field

class Block04Inputs(BaseModel):
    pass  # Add input fields as needed

class Block04Outputs(BaseModel):
    result: str = Field(description="Output result string")

class Block04Config(BaseModel):
    enabled: bool = True

class Block04(BlockTemplate[Block04Inputs, Block04Outputs, Block04Config]):
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[Block04Config]:
        return Block04Config
    
    def execute(self, *args, **kwargs) -> Block04Outputs:
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        if not config.enabled:
            return Block04Outputs(result="Block04 disabled")
        
        # Process inputs and return output
        return Block04Outputs(result="Block04 executed")
    
    def get_block_name(self) -> str:
        return "Block04"
    
    def get_block_description(self) -> str:
        return "Block04"
    
    def get_block_inputs(self) -> Type[Block04Inputs]:
        return Block04Inputs
    
    def get_block_outputs(self) -> Type[Block04Outputs]:
        return Block04Outputs
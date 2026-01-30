from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel, Field

class Block02Inputs(BaseModel):
    pass  # Add input fields as needed

class Block02Outputs(BaseModel):
    result: str = Field(description="Output result string")

class Block02Config(BaseModel):
    enabled: bool = True

class Block02(BlockTemplate[Block02Inputs, Block02Outputs, Block02Config]):
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[Block02Config]:
        return Block02Config
    
    def execute(self, *args, **kwargs) -> Block02Outputs:
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        if not config.enabled:
            return Block02Outputs(result="Block02 disabled")
        
        # Process inputs and return output
        return Block02Outputs(result="Block02 executed")
    
    def get_block_name(self) -> str:
        return "Block02"
    
    def get_block_description(self) -> str:
        return "Block02"
    
    def get_block_inputs(self) -> Type[Block02Inputs]:
        return Block02Inputs
    
    def get_block_outputs(self) -> Type[Block02Outputs]:
        return Block02Outputs
from template.block_template import BlockTemplate
from typing import Type
from pydantic import BaseModel, Field

class Block01Inputs(BaseModel):
    result: str = Field(description="Input result string")

class Block01Outputs(BaseModel):
    result: str = Field(description="Output result string")

class Block01Config(BaseModel):
    enabled: bool = True

class Block01(BlockTemplate[Block01Inputs, Block01Outputs, Block01Config]):
    def __init__(self):
        super().__init__()
    
    def get_block_config(self) -> Type[Block01Config]:
        return Block01Config
    
    def execute(self, *args, **kwargs) -> Block01Outputs:
        inputs = self._extract_inputs(*args, **kwargs)
        config = self.get_config()
        
        if not config.enabled:
            return Block01Outputs(result="Block01 disabled")
        
        # Process inputs and return output
        return Block01Outputs(result="Block01 executed")
    
    def get_block_name(self) -> str:
        return "Block01"
    
    def get_block_description(self) -> str:
        return "Block01"
    
    def get_block_inputs(self) -> Type[Block01Inputs]:
        return Block01Inputs
    
    def get_block_outputs(self) -> Type[Block01Outputs]:
        return Block01Outputs


    
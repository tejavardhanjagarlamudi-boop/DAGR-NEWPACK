from template.block_template import BlockTemplate
from typing import Any, Type
from pydantic import BaseModel

class Block01 (BlockTemplate):
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        # Process inputs and return output
        output_class = self.get_block_outputs()
        return output_class(result="Block01 executed")
    
    def get_block_name(self) -> str:
        return "Block01"
    
    def get_block_description(self) -> str:
        return "Block01"
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class Block01Inputs(BaseModel):
            result: str
        return Block01Inputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class Block01Outputs(BaseModel):
            result: str
        return Block01Outputs


    
from abc import ABC, abstractmethod
from typing import Any, Type
from pydantic import BaseModel

class BlockTemplate (ABC):
    """
    Abstract base class for all blocks.
    
    All blocks must implement the following methods:
    - execute - The execute method is the main method that will be called to execute the block.
    - get_block_name - The get_block_name method is used to get the name of the block.
    - get_block_description - The get_block_description method is used to get the description of the block.
    - get_block_inputs - The get_block_inputs method is used to get the inputs of the block. It must return a BaseModel class (Type[BaseModel]).
    - get_block_outputs - The get_block_outputs method is used to get the outputs of the block. It must return a BaseModel class (Type[BaseModel]).
    
    """

    @abstractmethod
    def execute(self, *args, **kwargs) -> Any:
        raise NotImplementedError("execute method must be implemented")

    @abstractmethod
    def get_block_name(self) -> str:
        raise NotImplementedError("get_block_name method must be implemented")
    
    def get_block_id(self) -> str:
        """Returns block ID. Defaults to block name. Can be overridden for custom IDs."""
        return self.get_block_name()

    @abstractmethod
    def get_block_description(self) -> str:
        raise NotImplementedError("get_block_description method must be implemented")

    @abstractmethod
    def get_block_inputs(self) -> Type[BaseModel]:
        raise NotImplementedError("get_block_inputs method must be implemented")

    @abstractmethod
    def get_block_outputs(self) -> Type[BaseModel]:
        raise NotImplementedError("get_block_outputs method must be implemented")
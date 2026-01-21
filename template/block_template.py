from abc import ABC, abstractmethod
from typing import Any, Type, TypeVar, Generic, cast
from pydantic import BaseModel

# Type variables for generic block template
InputType = TypeVar('InputType', bound=BaseModel)
OutputType = TypeVar('OutputType', bound=BaseModel)

class BlockTemplate(ABC, Generic[InputType, OutputType]):
    """
    Abstract base class for all blocks.
    
    All blocks must implement the following methods:
    - execute - The execute method is the main method that will be called to execute the block.
    - get_block_name - The get_block_name method is used to get the name of the block.
    - get_block_description - The get_block_description method is used to get the description of the block.
    - get_block_inputs - The get_block_inputs method is used to get the inputs of the block. It must return a BaseModel class (Type[BaseModel]).
    - get_block_outputs - The get_block_outputs method is used to get the outputs of the block. It must return a BaseModel class (Type[BaseModel]).
    
    Blocks should be defined with generic type parameters:
    class MyBlock(BlockTemplate[MyInputs, MyOutputs]):
        ...
    """

    def _extract_inputs(self, *args, **kwargs) -> InputType:
        """
        Extract and validate inputs from args and kwargs.
        
        Handles multiple input formats:
        1. If first positional arg is a BaseModel instance → validate it's the correct type
        2. If first positional arg is a dict → validate using model_validate()
        3. If kwargs are provided → validate using model_validate() with kwargs
        4. If args[0] is dict and kwargs exist → merge and validate
        
        Returns:
            Validated BaseModel instance of the block's input type
        """
        input_schema_class = self.get_block_inputs()
        
        if not issubclass(input_schema_class, BaseModel):
            raise TypeError(f"Block {self.get_block_name()} get_block_inputs() must return a BaseModel class")
        
        # Case 1: First positional arg is a BaseModel instance
        if len(args) > 0 and isinstance(args[0], BaseModel):
            instance = args[0]
            # Validate it's the correct type
            if not isinstance(instance, input_schema_class):
                # Try to convert it
                return cast(InputType, input_schema_class.model_validate(instance.model_dump()))
            return cast(InputType, instance)
        
        # Case 2: First positional arg is a dict
        if len(args) > 0 and isinstance(args[0], dict):
            data = args[0].copy()
            # Merge with kwargs if provided
            if kwargs:
                data.update(kwargs)
            return cast(InputType, input_schema_class.model_validate(data))
        
        # Case 3: Only kwargs provided
        if kwargs:
            return cast(InputType, input_schema_class.model_validate(kwargs))
        
        # Case 4: No args or kwargs - return empty model
        return cast(InputType, input_schema_class.model_validate({}))

    @abstractmethod
    def execute(self, *args, **kwargs) -> BaseModel:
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
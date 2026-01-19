import importlib
import inspect
import pkgutil
from typing import List, Dict
from template.block_template import BlockTemplate

class Library:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Library, cls).__new__(cls)
        return cls._instance

    def __init__(self, packages: List[str] = ['packs.sample']):
        if not Library._initialized:
            self.blocks: Dict[str, BlockTemplate] = {}
            self.packages = packages
            self._load_blocks()
            Library._initialized = True

    def _load_blocks(self):
        """Automatically discover and load all classes that derive from BlockTemplate in the specified packages."""
        for package_name in self.packages:
            try:
                package = importlib.import_module(package_name)
                package_path = package.__path__
                
                # Iterate through all modules in the package
                for importer, modname, ispkg in pkgutil.iter_modules(package_path, package_name + "."):
                    if not ispkg:
                        try:
                            module = importlib.import_module(modname)
                            # Find all classes in the module that inherit from BlockTemplate
                            for name, obj in inspect.getmembers(module, inspect.isclass):
                                if (obj != BlockTemplate and 
                                    issubclass(obj, BlockTemplate) and 
                                    obj.__module__ == modname):
                                    # Instantiate and add the block
                                    block_instance = obj()
                                    self.add_block(block_instance)
                        except Exception as e:
                            # Skip modules that can't be imported or don't have valid blocks
                            continue
            except Exception as e:
                # Skip packages that can't be imported
                continue

    def add_block(self, block: BlockTemplate):
        """Add a block to the library, using block name as the key."""
        block_id = block.get_block_id()
        self.blocks[block_id] = block

    def get_blocks(self) -> List[BlockTemplate]:
        """Returns all blocks as an array of BlockTemplate objects."""
        return list(self.blocks.values())
    

    def set_packages(self, packages: List[str]):
        """Update the packages to search for blocks and reload."""
        self.packages = packages
        self.blocks = {}
        self._load_blocks()
    
    def get_block_by_id(self, block_id: str):
        """Returns block instance by blockId, or None if not found."""
        return self.blocks.get(block_id, None)
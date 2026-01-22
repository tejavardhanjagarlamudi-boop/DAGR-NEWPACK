import importlib
import inspect
import pkgutil
from typing import List, Dict, Optional
from template.block_template import BlockTemplate
from template.dag_template import DAGTemplate
from runtime.dag.dag import DAG

class Library:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Library, cls).__new__(cls)
        return cls._instance

    def __init__(self, packages: List[str] = ['packs.sample', 'packs.risk']):
        if not Library._initialized:
            self.blocks: Dict[str, BlockTemplate] = {}
            self.predefined_dags: Dict[str, DAG] = {}
            self.packages = packages
            self._load_blocks()
            self._load_predefined_dags()
            Library._initialized = True

    def _load_blocks(self):
        """Automatically discover and load all classes that derive from BlockTemplate in the specified packages."""
        for package_name in self.packages:
            try:
                package = importlib.import_module(package_name)
                package_path = package.__path__
                
                # Recursively walk through all modules and subpackages
                for importer, modname, ispkg in pkgutil.walk_packages(package_path, package_name + "."):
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
    
    def _load_predefined_dags(self):
        """Automatically discover and load predefined DAGs from the specified packages."""
        for package_name in self.packages:
            try:
                package = importlib.import_module(package_name)
                package_path = package.__path__
                
                # Check the package __init__.py file for DAG definitions
                try:
                    # Look for DAG definition classes in the package module itself
                    for name, obj in inspect.getmembers(package, inspect.isclass):
                        if (obj != DAGTemplate and 
                            issubclass(obj, DAGTemplate)):
                            try:
                                dag_instance = obj()
                                dag_id = dag_instance.get_dag_id()
                                dag = dag_instance.create_dag()
                                if isinstance(dag, DAG):
                                    self.add_predefined_dag(dag_id, dag)
                            except Exception as e:
                                # Skip DAGs that can't be instantiated or created
                                continue
                except Exception as e:
                    # Skip packages that don't have DAG definitions
                    continue
                
                # Also check submodules for DAG definitions
                for importer, modname, ispkg in pkgutil.iter_modules(package_path, package_name + "."):
                    if not ispkg:
                        try:
                            module = importlib.import_module(modname)
                            # Find all classes in the module that inherit from DAGTemplate
                            for name, obj in inspect.getmembers(module, inspect.isclass):
                                if (obj != DAGTemplate and 
                                    issubclass(obj, DAGTemplate) and 
                                    obj.__module__ == modname):
                                    try:
                                        dag_instance = obj()
                                        dag_id = dag_instance.get_dag_id()
                                        dag = dag_instance.create_dag()
                                        if isinstance(dag, DAG):
                                            self.add_predefined_dag(dag_id, dag)
                                    except Exception as e:
                                        # Skip DAGs that can't be instantiated or created
                                        continue
                        except Exception as e:
                            # Skip modules that can't be imported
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
        self.predefined_dags = {}
        self._load_blocks()
        self._load_predefined_dags()
    
    def get_block_by_id(self, block_id: str):
        """Returns block instance by blockId, or None if not found."""
        return self.blocks.get(block_id, None)
    
    def add_predefined_dag(self, dag_id: str, dag: DAG):
        """Add a predefined DAG to the library."""
        self.predefined_dags[dag_id] = dag
    
    def get_predefined_dags(self) -> List[DAG]:
        """Returns all predefined DAGs as an array of DAG objects."""
        return list(self.predefined_dags.values())
    
    def get_predefined_dag_by_id(self, dag_id: str) -> Optional[DAG]:
        """Returns predefined DAG instance by dag_id, or None if not found."""
        return self.predefined_dags.get(dag_id, None)
    
    def get_pack_names(self) -> List[str]:
        """Returns list of pack names from the packages list."""
        pack_names = []
        for package_name in self.packages:
            # Extract pack name from package path (e.g., 'packs.sample' -> 'sample')
            if package_name.startswith('packs.'):
                pack_name = package_name.split('.', 1)[1]
                pack_names.append(pack_name)
        return pack_names
    
    def get_blocks_by_pack(self, pack_name: str) -> List[BlockTemplate]:
        """Returns all blocks that belong to the specified pack."""
        pack_blocks = []
        expected_prefix = f"packs.{pack_name}."
        for block in self.blocks.values():
            # Get the module path of the block
            block_module = block.__class__.__module__
            if block_module.startswith(expected_prefix):
                pack_blocks.append(block)
        return pack_blocks
The DAGR Packs Mono Repo contains all the necessary DAGR analytics packages code and implementation.

# MVP (Current Phase)
- A single repo that will be used by the computing engine to perform all the analytics
- A runtime system that will be able to think about an arbitrary DAG consisting of the various blocks within the sample pack to be used.
- State machine-based execution with pre-execution validation
- RESTful API for DAG execution

# Future Restructuring post MVP
1. Figure out how to separate the code into individual packs

---

## Prerequisites

- Python 3.12 or 3.13 (see `pyproject.toml` for exact version requirements)
- Poetry (for dependency management)

## Installation

1. **Install Poetry** (if not already installed):
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. **Clone the repository** (if not already cloned):
   ```bash
   git clone <repository-url>
   cd dagr-packs
   ```

3. **Install dependencies**:
   ```bash
   poetry install
   ```

4. **Activate the virtual environment**:
   ```bash
   poetry shell
   ```

## Running the Server

### Start the FastAPI server:

```bash
poetry run dagr-serve
```

This binds to **8090** by default (same as the sample website’s API URL fallbacks). Override the port with the `PORT` environment variable if needed.

You can also run uvicorn yourself; you must pass the port because uvicorn’s default is still 8000:

```bash
poetry run uvicorn runtime.server:app --port 8090 --reload
```

The server will be at `http://localhost:8090` when using `dagr-serve` or the command above.

### Alternative: Run with custom host/port:

```bash
poetry run uvicorn runtime.server:app --host 0.0.0.0 --port 8080 --reload
```

### API Documentation

Once the server is running, you can access:
- **Interactive API docs (Swagger UI)**: http://localhost:8090/docs
- **Alternative API docs (ReDoc)**: http://localhost:8090/redoc

## Running Tests

Run all tests:
```bash
poetry run pytest
```

Run tests with verbose output:
```bash
poetry run pytest -v
```

Run a specific test file:
```bash
poetry run pytest tests/test_dag_execution.py
```

Run a specific test:
```bash
poetry run pytest tests/test_dag_execution.py::test_single_node_execution
```

## API Usage

### Health Check

```bash
curl http://localhost:8090/health
```

Response:
```json
{"status": "healthy"}
```

### Execute a DAG

**Example: Single Node DAG**

```bash
curl -X POST http://localhost:8090/execute \
  -H "Content-Type: application/json" \
  -d '{
    "nodes": [
      {
        "id": "node1",
        "name": "Test Node",
        "description": "A test node",
        "blockId": "Block01",
        "inputs": {"result": "test"}
      }
    ],
    "edges": []
  }'
```

**Example: Linear DAG (node1 -> node2 -> node3)**

```bash
curl -X POST http://localhost:8090/execute \
  -H "Content-Type: application/json" \
  -d '{
    "nodes": [
      {
        "id": "node1",
        "name": "First Node",
        "description": "First node in chain",
        "blockId": "Block01",
        "inputs": {"result": "input1"}
      },
      {
        "id": "node2",
        "name": "Second Node",
        "description": "Second node in chain",
        "blockId": "Block02",
        "inputs": {}
      },
      {
        "id": "node3",
        "name": "Third Node",
        "description": "Third node in chain",
        "blockId": "Block03",
        "inputs": {}
      }
    ],
    "edges": [
      {"source": "node1", "target": "node2"},
      {"source": "node2", "target": "node3"}
    ]
  }'
```

### Response Format

Successful execution returns:
```json
{
  "status": "COMPLETED",
  "execution_order": ["node1", "node2", "node3"],
  "results": {
    "node1": {
      "node_id": "node1",
      "status": "COMPLETED",
      "outputs": {...},
      "error": null,
      "execution_time_ms": 5
    },
    ...
  },
  "total_execution_time_ms": 15
}
```

Validation errors (400) return:
```json
{
  "detail": {
    "error_type": "validation_error",
    "message": "DAG validation failed: Missing blocks: NonExistentBlock",
    "missing_blocks": ["NonExistentBlock"],
    "validation_errors": ["Node 'node1' references block 'NonExistentBlock' which is not found in library"]
  }
}
```

### Semantic search (embedding store)

The Library builds a ChromaDB embedding index of all blocks and predefined DAGs (names, descriptions, input/output fields). This gives agents a way to find relevant blocks and DAGs by meaning.

**GET /search** — semantic search over blocks and DAGs

| Query param | Description |
|------------|-------------|
| `q`        | Search query (e.g. `ingest prices`, `VaR backtesting`) |
| `kind`     | Optional: `block` or `dag` to restrict to one type |
| `n`        | Max results (default 10, cap 100) |

```bash
curl "http://localhost:8090/search?q=ingest+prices+and+positions&kind=block&n=5"
```

Responses are `BlockSearchResult` (block_id, name, description, pack, input_fields, output_fields, score) or `DAGSearchResult` (dag_id, node_count, edge_count, block_ids, score).

**Library API** — from code:

```python
from runtime.library import Library

lib = Library()
store = lib.get_embedding_store()

# Rebuild index from current blocks/DAGs (e.g. after set_packages)
store.build_from_library(lib)

# Semantic search
for hit in store.search("ingest data", kind="block", n_results=5):
    print(hit.block_id, hit.name, hit.score)

# List indexed IDs
store.get_block_ids()
store.get_dag_ids()
```

The store persists under `.chroma/` by default and uses Chroma’s default embedding model (all-MiniLM-L6-v2, runs locally). The index is built at Library init and when `set_packages` is called.

## Execution States

The system uses a state machine for predictable execution:

**DAG States:**
- `VALIDATING` - Validating blocks and DAG structure
- `PENDING` - Validated and queued for execution
- `RUNNING` - Currently executing
- `COMPLETED` - Successfully completed
- `FAILED` - Execution or validation failed

**Node States:**
- `PENDING` - Ready to execute (after DAG validation)
- `RUNNING` - Currently executing
- `COMPLETED` - Successfully completed
- `FAILED` - Execution failed
- `SKIPPED` - Skipped due to dependency failure

## Project Structure

```
dagr-packs/
├── agent/              # Agent-related code
├── packs/              # Block packages
│   ├── sample/         # Sample blocks (Block01-Block10)
│   └── risk/           # Risk analysis blocks
├── runtime/            # Runtime system
│   ├── dag/            # DAG execution engine
│   │   ├── dag.py      # DAG, Node, Edge classes
│   │   ├── execution_engine.py  # Execution engine
│   │   └── exceptions.py       # Custom exceptions
│   ├── server.py         # FastAPI server
│   ├── library.py        # Block library
│   ├── models.py         # Pydantic models
│   ├── embedding_models.py  # Pydantic models for ChromaDB (blocks, DAGs, search results)
│   └── embedding_store.py   # EmbeddingStore: ChromaDB client + build/search API
├── template/            # Block template
│   └── block_template.py  # Base class for blocks
└── tests/              # Test suite
```

## Development

### Code Formatting

Format code with Black:
```bash
poetry run black .
```

### Type Checking

Run type checking with mypy:
```bash
poetry run mypy .
```

### Linting

Run linting with pylint:
```bash
poetry run pylint runtime tests
```

## Available Blocks

The system automatically discovers blocks from the `packs.sample` package. Currently available blocks:
- `Block01` through `Block10` (sample blocks)

Blocks are registered automatically when the Library is initialized. To add new blocks, create a class that inherits from `BlockTemplate` in the appropriate package directory.
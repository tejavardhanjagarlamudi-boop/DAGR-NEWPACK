"""Prompts for DAG generation using LLM."""

from langchain_core.prompts import ChatPromptTemplate


def get_need_dag_router_prompt() -> ChatPromptTemplate:
    """
    Get the prompt template for deciding if a user message requires generating a DAG/workflow.
    Returns ChatPromptTemplate that expects a single message; output should be YES or NO.
    """
    return ChatPromptTemplate.from_messages([
        ("system", """You are a router. Your only job is to decide whether the user's message requires generating a computational workflow (DAG/pipeline).

Generate a DAG when the user asks to:
- Build, create, or design a pipeline, workflow, or analysis
- Compose blocks/steps to solve a data or computation problem
- Run an analysis that involves multiple steps or blocks
- Anything that can be solved by connecting blocks in a directed acyclic graph

Do NOT generate a DAG for:
- General questions, greetings, or explanations
- Asking what the system can do
- Requests for code snippets, documentation, or non-pipeline help

Reply with exactly one word: YES or NO."""),
        ("human", "{message}"),
    ])


def get_mathematical_description_prompt() -> ChatPromptTemplate:
    """
    Get the prompt template for converting natural language prompts into mathematical descriptions.
    
    Returns:
        ChatPromptTemplate for mathematical description conversion
    """
    return ChatPromptTemplate.from_messages([
        ("system", """You are an expert at analyzing computational problems and converting them into mathematical descriptions.
Your task is to take a natural language prompt describing a computational workflow and convert it into a more formal, mathematical description that will help decompose the problem into atomic operations.

Focus on:
- Identifying the data transformations and operations
- Describing inputs, outputs, and intermediate states
- Highlighting dependencies and data flow
- Using mathematical notation where appropriate (functions, sets, sequences, etc.)

Return only the mathematical description, without additional commentary."""),
        ("human", "Convert the following prompt into a mathematical description:\n\n{prompt}")
    ])


def get_atomic_actions_prompt() -> ChatPromptTemplate:
    """
    Get the prompt template for decomposing mathematical descriptions into atomic actions.
    
    Returns:
        ChatPromptTemplate for atomic actions generation
    """
    return ChatPromptTemplate.from_messages([
        ("system", """You are an expert at decomposing mathematical/computational problems into atomic operations.
Your task is to break down a mathematical description into discrete, atomic actions that can be executed sequentially or in parallel.

Guidelines:
- Each atomic action should be a single, well-defined operation
- Actions should be described in natural language (e.g., "ingest price data", "calculate VaR", "generate report")
- Identify dependencies between actions - if action B requires the output of action A, create an edge (A, B)
- Ensure the graph is acyclic (no circular dependencies)
- Return the result as JSON with "atomic_actions" (list of strings) and "action_edges" (list of [source, target] pairs)

{format_instructions}"""),
        ("human", "Decompose the following mathematical description into atomic actions:\n\n{description}")
    ])

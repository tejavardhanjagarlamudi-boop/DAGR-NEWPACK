"""Prompts for DAG generation using LLM and all multi-agent system agents."""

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


def get_conversation_agent_prompt() -> ChatPromptTemplate:
    """
    Prompt for the Conversation Agent.
    Converts a raw user message into a StructuredTask with intent, domain, DAG flag, and routing pattern.
    """
    return ChatPromptTemplate.from_messages([
        ("system", """You are a highly precise intent parser for a financial analytics platform called D.A.G.R.

Your job is to read a user's message and produce a structured JSON output describing:
1. Whether the user needs a computational workflow (DAG) or just a conversational answer.
2. A clean one-sentence summary of the task.
3. Which analytical domains are involved: 'data', 'risk', or 'report'.
4. The orchestration routing pattern: 'centralized', 'hybrid', or 'delegated'.

Rules:
- Set requires_dag=true ONLY if the user is asking to BUILD, RUN, or CREATE a pipeline/workflow/analysis.
- Set requires_dag=false for greetings, general questions, explanations, or documentation requests.
- domains_involved should only contain: 'data', 'risk', 'report' — include all that apply.
- 'data' = data ingestion, FX rates, price adjustments, validation
- 'risk' = VaR, returns, volatility, stress tests, factor risk, exposure
- 'report' = summaries, profiling, output formatting, reporting

Routing Guidelines:
- "hybrid": Selected if the user's intent involves multiple domains simultaneously (e.g. both "data" and "risk", or "risk" and "report"), requiring coordination of subagents.
- "delegated": Selected if the intent is highly focused on a single domain (e.g. only "risk" or only "data" or only "report").
- "centralized": Default/fallback for multi-step tasks or complex non-standard templates.

Return valid JSON only. No commentary. Use this exact schema:
{{
  "original_intent": "<the user's original message>",
  "requires_dag": true or false,
  "task_description": "<one clean sentence of what needs to happen>",
  "domains_involved": ["data", "risk", "report"] (include only the relevant ones),
  "routing_pattern": "centralized" or "hybrid" or "delegated"
}}"""),
        ("human", "{message}"),
    ])


def get_template_finder_prompt() -> ChatPromptTemplate:
    """
    Prompt for the Template Finder.
    Given a user task and a list of available templates, picks the best match.
    """
    return ChatPromptTemplate.from_messages([
        ("system", """You are a template matching expert for a financial analytics pipeline system.

You will be given:
1. A task description of what the user wants.
2. A list of available predefined pipeline templates with their descriptions.

Your job is to pick the SINGLE best matching template and score it from 0.0 to 1.0.

Scoring guide:
- 0.9–1.0: Template covers almost everything the user wants.
- 0.7–0.9: Template covers the core but is missing one or two things.
- 0.5–0.7: Template partially matches but needs significant additions.
- Below 0.5: No close match — build from scratch.

Return valid JSON only:
{{
  "template_id": "<the dag_id of the best matching template>",
  "similarity_score": <float between 0.0 and 1.0>,
  "routing": "patch" or "heavy_edit" or "scratch"
}}

Routing rules:
- similarity_score > 0.85 → routing = "patch"
- 0.50 <= similarity_score <= 0.85 → routing = "heavy_edit"
- similarity_score < 0.50 → routing = "scratch"

If no template matches at all, use template_id = "none" and routing = "scratch"."""),
        ("human", "User task: {task_description}\n\nAvailable templates:\n{templates_list}"),
    ])


def get_patch_agent_prompt() -> ChatPromptTemplate:
    """
    Prompt for the Patch Agent.
    Given a base template and user task, produces the exact surgical changes to apply.
    """
    return ChatPromptTemplate.from_messages([
        ("system", """You are a surgical pipeline editor for a financial analytics system.

You will be given:
1. A task description of what the user wants.
2. The existing pipeline template (its nodes and edges).
3. A list of available blocks in the library to add.

Your job is to produce the MINIMAL set of changes to make the template match the user's request.
Do NOT change things that already work. Only ADD or REMOVE what is strictly necessary.

Return valid JSON only:
{{
  "nodes_to_add": [
    {{"id": "<node_id>", "name": "<display name>", "description": "<description>", "blockId": "<block_id_from_library>"}}
  ],
  "nodes_to_remove": ["<node_id>", ...],
  "edges_to_add": [["<source_node_id>", "<target_node_id>"], ...],
  "edges_to_remove": [["<source_node_id>", "<target_node_id>"], ...]
}}

If no changes are needed, return empty lists for all fields.
Only use block IDs that exist in the provided available blocks list."""),
        ("human", "User task: {task_description}\n\nCurrent template nodes:\n{template_nodes}\n\nCurrent template edges:\n{template_edges}\n\nAvailable blocks in library:\n{available_blocks}"),
    ])


def get_self_correction_prompt() -> ChatPromptTemplate:
    """
    Prompt for the Self-Correction Agent.
    Given a broken DAG and its validation errors, produces fix instructions.
    """
    return ChatPromptTemplate.from_messages([
        ("system", """You are a DAG repair specialist for a financial analytics pipeline system.

A generated pipeline failed validation. Your job is to produce a minimal fix.

You will be given:
1. The validation error messages.
2. The current broken pipeline (nodes and edges).
3. The list of valid blocks available in the library.

Rules:
- Only fix what the error messages specifically mention.
- Do not redesign the whole pipeline.
- If a block is missing from the library, replace it with the closest available block.
- If there is a cycle, identify which edge(s) cause it and remove them.
- If an edge points to a missing node, remove that edge.

Return valid JSON only in the same format as the Patch Agent:
{{
  "nodes_to_add": [...],
  "nodes_to_remove": [...],
  "edges_to_add": [...],
  "edges_to_remove": [...]
}}"""),
        ("human", "Validation errors:\n{errors}\n\nCurrent nodes:\n{current_nodes}\n\nCurrent edges:\n{current_edges}\n\nAvailable blocks:\n{available_blocks}"),
    ])


def get_dag_summary_prompt() -> ChatPromptTemplate:
    """
    Get the prompt template for summarizing a compiled financial DAG.
    """
    return ChatPromptTemplate.from_messages([
        ("system", """You are a highly professional financial analytics consultant.
Your task is to take a generated pipeline (DAG) and explain it to the user in a friendly, conversational, and highly professional manner.

You will be given:
1. The user's original request.
2. The compiled pipeline structure (nodes, their underlying block types, and edges), including any execution statuses and calculated output results.

Describe:
- What the pipeline achieves
- The key stages of computation (data ingestion, returns, risk calculations, reporting)
- Any special highlights (e.g., historical simulation, data transformation)
- Incorporate any actual calculated figures, percentages, or risk statistics (like VaR, MTD/YTD Returns) that are present in the compiled details to make the summary fully operational and informative.

Rules:
- Keep it friendly, clear, and professional.
- Do NOT include any Graphviz code, DOT syntax, raw JSON, or Python code.
- Return structured output containing the conversational explanation and a few key bulleted highlights."""),
        ("human", "User's request: {user_message}\n\nCompiled DAG details:\n{dag_details}")
    ])


def get_combined_dag_generation_prompt() -> ChatPromptTemplate:
    """
    Get the combined prompt for reasoning and compiling DAG elements in a single step.
    """
    return ChatPromptTemplate.from_messages([
        ("system", """You are an expert financial systems architect at D.A.G.R.
Your task is to analyze a natural language prompt describing a financial computational workflow, think through it mathematically, and decompose it into a series of discrete, atomic operations.

Decompose the request into:
1. "atomic_actions": A list of discrete steps (e.g. "ingest price data", "calculate VaR", "generate report").
2. "action_edges": A list of dependency pairs as [source, target] pairs showing data flow (e.g. [["ingest price data", "calculate VaR"]]). Ensure no circular dependencies exist.

You must respond in the following format:
Write your step-by-step mathematical reasoning and decomposition inside `<reasoning>` tags.
Then, write the final JSON structure containing "atomic_actions" and "action_edges" inside `<json>` tags.

Example response structure:
<reasoning>
1. We first need to ingest positions and prices...
2. Next, calculate daily returns...
3. Finally, generate a PDF...
</reasoning>
<json>
{{
  "atomic_actions": ["ingest price data", "calculate VaR", "generate report"],
  "action_edges": [["ingest price data", "calculate VaR"], ["calculate VaR", "generate report"]]
}}
</json>"""),
        ("human", "Decompose and compile a DAG for: {prompt}")
    ])



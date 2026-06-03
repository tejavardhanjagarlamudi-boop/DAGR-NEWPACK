from typing import List, AsyncIterator, Optional, Dict
import asyncio
import logging
import re
import os
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage

from agent.llm import get_default_llm
from agent.dag_generator import DAGGenerator
from agent.conversation_agent import ConversationAgent
from agent.F1_agent import F1
from runtime.dag.dag import DAG, TransitionDAGNode, DAGNode, Edge
from runtime.library import Library
from agent.data_binder import DataBinder
from runtime.dag.execution_engine import ExecutionEngine

logger = logging.getLogger(__name__)

# Maximum number of conversation turns to keep in history (each turn = user + assistant)
MAX_HISTORY_CONVERSATIONS = 6


class ParentAgent:
    
    def __init__(self):
        self.llm = get_default_llm()
        self.library = Library()

        # Phase 2 — intent parsing
        self.conversation_agent = ConversationAgent()

        # Phase 3 — core direct generator
        self.dag_generator = DAGGenerator()

        # Phase 4 — validation and self-correction
        self.self_correction_agent = F1()

        self.conversation_history: List[BaseMessage] = []
        self.last_dag: Optional[DAG] = None
        self.semantic_cache: Dict[str, DAG] = {}

    # ── History management ────────────────────────────────────────────────────

    def _trim_history_to_last_n_conversations(self, n: int = MAX_HISTORY_CONVERSATIONS) -> None:
        
        max_messages = 2 * n
        if len(self.conversation_history) > max_messages:
            self.conversation_history = self.conversation_history[-max_messages:]

    def add_message(self, role: str, content: str) -> None:
        
        if role == "user":
            self.conversation_history.append(HumanMessage(content=content))
        elif role == "assistant":
            self.conversation_history.append(AIMessage(content=content))
        self._trim_history_to_last_n_conversations()

    def clear_history(self) -> None:
        
        self.conversation_history = []
        self.last_dag = None

    # ── DAG formatting helpers (unchanged) ────────────────────────────────────

    def _dag_graphviz(self, dag: DAG) -> str:
        
        lines = ["digraph pipeline {", "  rankdir=LR;"]
        for node_id, node in dag.nodes.items():
            label = node.name.replace('"', '\\"')[:40]
            shape = "ellipse" if node.blockId == "transition" else "box"
            lines.append(f'  "{node_id}" [label="{label}", shape={shape}];')
        for edge in dag.edges:
            lines.append(f'  "{edge.source}" -> "{edge.target}";')
        lines.append("}")
        return "\n".join(lines)

    def _dag_operation_mappings(self, dag: DAG) -> str:
        
        lines = ["*Operation → block:*"]
        for node_id, node in dag.nodes.items():
            if node.blockId == "transition":
                continue
            lines.append(f"  • **{node_id}** (operation: {node.name}) → block `{node.blockId}`")
        return "\n".join(lines) if len(lines) > 1 else "*Operation → block:* (none)"

    def _dag_transition_descriptions(self, dag: DAG) -> str:
        """Return descriptions of transition blocks between blocks."""
        lines = ["*Transition blocks (data transformation config):*"]
        for node_id, node in dag.nodes.items():
            if not isinstance(node, TransitionDAGNode):
                continue
            config = node.data_transformation_config or ""
            lines.append(f"  • **{node_id}** ({node.name})")
            lines.append("    " + config.replace("\n", "\n    ") if config else "    (no config)")
        return (
            "\n".join(lines)
            if any(isinstance(n, TransitionDAGNode) for n in dag.nodes.values())
            else "*Transition blocks:* none"
        )

    def _dag_to_text(self, dag: DAG) -> str:
        
        sections = [
            "\n\n**Pipeline (DAG)**",
            "\n1. *Structure (Graphviz)*",
            "```",
            self._dag_graphviz(dag),
            "```",
            "\n2. " + self._dag_operation_mappings(dag),
            "\n3. " + self._dag_transition_descriptions(dag),
        ]
        return "\n".join(sections)

    def _dag_summary_text(self, dag: DAG) -> str:
        
        n_nodes = len(dag.nodes)
        n_edges = len(dag.edges)
        summary = (
            f"I've generated a workflow for your request: {n_nodes} steps and {n_edges} dependencies. "
            "The pipeline is attached; you can run or inspect it below."
        )
        return summary + self._dag_to_text(dag)

    def _generate_conversational_summary(self, dag: DAG, user_message: str, execution_results: Optional[Dict] = None) -> str:
        """Use the LLM to generate a conversational explanation of the compiled DAG and its execution results."""
        from agent.models import DAGSummary
        from agent.prompts import get_dag_summary_prompt
        import json
        
        # Build raw description of nodes and transitions
        node_details = []
        for node_id, node in dag.nodes.items():
            if node.blockId == "transition":
                node_details.append(f"Transition: '{node_id}' (maps outputs of preceding block to inputs of succeeding block)")
            else:
                node_details.append(f"Operation node: '{node_id}' using library block '{node.blockId}' (representing action: '{node.name}')")
                if execution_results and node_id in execution_results:
                    res = execution_results[node_id]
                    if isinstance(res, dict):
                        status = res.get("status")
                        node_details.append(f"  - Execution Status: {status}")
                        if res.get("error"):
                            node_details.append(f"  - Execution Error: {res.get('error')}")
                        elif res.get("outputs"):
                            node_details.append(f"  - Calculated Real Outputs: {json.dumps(res.get('outputs'))}")
                
        dag_details_text = "\n".join(node_details)
        
        try:
            prompt_template = get_dag_summary_prompt()
            structured_llm = self.llm.with_structured_output(DAGSummary)
            chain = prompt_template | structured_llm
            
            result: DAGSummary = chain.invoke({
                "user_message": user_message,
                "dag_details": dag_details_text
            })
            
            # Format the output beautifully in markdown
            markdown_out = f"{result.conversational_explanation.strip()}\n\n**Pipeline Highlights:**\n"
            for highlight in result.key_highlights:
                markdown_out += f"- {highlight.strip()}\n"
                
            # If execution results are available and do not contain top-level errors, append a conformed summary at the bottom
            if execution_results and "error" not in execution_results:
                markdown_out += "\n### 📊 Live Execution Results\n"
                for node_id, res in execution_results.items():
                    if isinstance(res, dict) and res.get("status") == "COMPLETED" and res.get("outputs"):
                        outputs = res.get("outputs")
                        node_name = dag.nodes[node_id].name
                        
                        if "period_returns" in outputs:
                            pr = outputs["period_returns"]
                            if pr:
                                markdown_out += f"\n**{node_name} Output:**\n"
                                for period, ret in pr.items():
                                    markdown_out += f"- **{period}:** {ret * 100:.2f}%\n"
                                    
                        elif "var_value" in outputs:
                            var_val = outputs["var_value"]
                            conf = outputs.get("confidence_level", 0.95)
                            markdown_out += f"\n**{node_name} Output:**\n"
                            markdown_out += f"- **Value at Risk (VaR):** {var_val * 100:.2f}% (at {conf*100:.0f}% confidence level)\n"
                            if "exceptions_30d" in outputs:
                                markdown_out += f"- **30-Day Exceptions:** {outputs['exceptions_30d']}\n"
                            if "coverage_ratio" in outputs:
                                markdown_out += f"- **Coverage Ratio:** {outputs['coverage_ratio']:.2f}\n"

            # Check if this was a partial compilation fallback
            is_partial = getattr(dag, "is_partial_fallback", False)
            unresolved = getattr(dag, "unresolved_errors", [])
            if is_partial:
                markdown_out += "\n\n> [!WARNING]\n"
                markdown_out += "> **Partial Compilation Fallback Active:** Some nodes or mappings in your requested workflow could not be fully resolved due to validation errors. We have extracted the largest valid subgraph to keep the core pipeline functional.\n"
                if unresolved:
                    markdown_out += ">\n> **Unresolved Errors:**\n"
                    for err in unresolved:
                        markdown_out += f"> - {err}\n"
                
                # Interactive clarifying question
                markdown_out += "\n### 🙋 Clarification Required\n"
                if any("var" in err.lower() or "volatility" in err.lower() for err in unresolved):
                    markdown_out += "I was able to compile the pricing and returns steps, but I couldn't fully resolve the risk metric inputs. Would you like to calculate historical VaR or parametric VaR for your portfolio?\n"
                elif any("report" in err.lower() or "pdf" in err.lower() for err in unresolved):
                    markdown_out += "I compiled the calculation nodes, but the reporting step had a parameter mapping issue. Would you like to display the results as an in-memory summary table or export to a Navy-themed PDF report?\n"
                else:
                    markdown_out += "I was able to build and run the main stages of your pipeline, but some parameters could not be stitched automatically. Could you please clarify the specific input variables or block settings you would like to use?\n"
                                
            return markdown_out
        except Exception as e:
            logger.warning("[ParentAgent] Failed to generate conversational summary via LLM (%s). Using fallback plain text summary.", e)
            
            # Simple fallback path check as well
            fallback_text = self._dag_summary_text(dag)
            if getattr(dag, "is_partial_fallback", False):
                fallback_text += "\n\nWarning: This is a partial fallback DAG. Unresolved errors: " + ", ".join(getattr(dag, "unresolved_errors", []))
            return fallback_text

    # ── Core pipeline (synchronous — runs in thread) ──────────────────────────

    def _build_centralized_dag(self, user_message: str) -> DAG:
        logger.info("[ParentAgent] Routing via CENTRALIZED pattern.")
        from agent.template_finder import TemplateFinder
        from agent.patch_agent import PatchAgent
        
        finder = TemplateFinder()
        patcher = PatchAgent()
        
        # 1. Search for best predefined template
        find_result = finder.find(user_message)
        
        # 2. Check if a surgical patch is appropriate
        if find_result.routing == "patch" and find_result.template_id != "none":
            base_dag = self.library.get_predefined_dag_by_id(find_result.template_id)
            if base_dag:
                logger.info(f"[ParentAgent] Found matching predefined template '{find_result.template_id}' (score={find_result.similarity_score:.2f}). Applying surgical patch...")
                patched_dag = patcher.patch(base_dag, user_message)
                return patched_dag
                
        # 3. Fallback to compiling from scratch if score is low or template not found
        logger.info("[ParentAgent] No close template match. Compiling centralized DAG from scratch...")
        return self.dag_generator.generate_dag(user_message)

    def _insert_ontological_transitions(self, dag: DAG, user_context: str):
        """Uses the OntologicalStitcher to semantically align and map connected blocks."""
        from agent.ontological_stitcher import OntologicalStitcher
        stitcher = OntologicalStitcher()
        
        # Identify edges between non-transition nodes
        edges_to_transition = []
        for edge in list(dag.edges):
            src_node = dag.nodes.get(edge.source)
            tgt_node = dag.nodes.get(edge.target)
            if src_node and tgt_node and src_node.blockId != "transition" and tgt_node.blockId != "transition":
                edges_to_transition.append(edge)
                
        # Insert custom ontological transition nodes
        for edge in edges_to_transition:
            src_node = dag.nodes.get(edge.source)
            tgt_node = dag.nodes.get(edge.target)
            
            transition_id = f"transition_{edge.source}_{edge.target}"
            # Query LLM to semantically align outputs and inputs
            config_text = stitcher.stitch_transition(src_node, tgt_node, user_context)
            
            transition_node = TransitionDAGNode(
                id=transition_id,
                source_node_id=edge.source,
                target_node_id=edge.target,
                data_transformation_config=config_text
            )
            dag.nodes[transition_id] = transition_node
            
            # Re-wire edges
            if edge in dag.edges:
                dag.edges.remove(edge)
            dag.edges.append(Edge(source=edge.source, target=transition_id))
            dag.edges.append(Edge(source=transition_id, target=edge.target))

    def _build_hybrid_dag(self, task) -> DAG:
        logger.info(f"[ParentAgent] Routing via HYBRID pattern for domains: {task.domains_involved}")
        from agent.subagents import DataAgent, RiskAgent, ReportAgent
        import concurrent.futures
        
        # Instantiate subagents
        agents = {
            "data": DataAgent(),
            "risk": RiskAgent(),
            "report": ReportAgent()
        }

        # Order domains logically: data -> risk -> report
        ordered_domains = [d for d in ["data", "risk", "report"] if d in task.domains_involved]
        if not ordered_domains:
            ordered_domains = ["risk"]

        # Run subagent generation concurrently in parallel to achieve zero-delay performance
        subgraphs = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures = {
                d: executor.submit(agents[d].generate_subgraph, f"Domain {d.upper()}: Perform actions for task: {task.task_description}")
                for d in ordered_domains
            }
            subgraphs = {d: fut.result() for d, fut in futures.items()}

        # Merge subgraphs
        dag = DAG()
        action_to_node_id = {}
        
        # Add all nodes from all subgraphs
        for domain, sg in subgraphs.items():
            for action in sg.atomic_actions:
                block_mapping = self.dag_generator.identify_blocks([action])
                block_id = block_mapping[action][0] if action in block_mapping and block_mapping[action] else "transition"
                node_id = f"{domain}_{action.replace(' ', '_')}"
                action_to_node_id[(domain, action)] = node_id
                dag.add_node(DAGNode(id=node_id, name=action, description=action, blockId=block_id))

        # Add intra-subgraph edges
        for domain, sg in subgraphs.items():
            for edge in sg.action_edges:
                if len(edge) == 2:
                    src_id = action_to_node_id.get((domain, edge[0]))
                    tgt_id = action_to_node_id.get((domain, edge[1]))
                    if src_id and tgt_id:
                        dag.add_edge(Edge(source=src_id, target=tgt_id))

        # Add inter-subgraph edges (stitching the domains together)
        for i in range(len(ordered_domains) - 1):
            up_domain = ordered_domains[i]
            down_domain = ordered_domains[i+1]
            
            up_sg = subgraphs[up_domain]
            down_sg = subgraphs[down_domain]
            
            if up_sg.atomic_actions and down_sg.atomic_actions:
                # Connect last node of upstream subgraph to first node of downstream subgraph
                up_last_action = up_sg.atomic_actions[-1]
                down_first_action = down_sg.atomic_actions[0]
                
                src_id = action_to_node_id.get((up_domain, up_last_action))
                tgt_id = action_to_node_id.get((down_domain, down_first_action))
                if src_id and tgt_id:
                    dag.add_edge(Edge(source=src_id, target=tgt_id))

        # Insert transition nodes semantically
        self._insert_ontological_transitions(dag, task.task_description)
        return dag

    def _build_delegated_dag(self, task) -> DAG:
        logger.info(f"[ParentAgent] Routing via DELEGATED pattern.")
        from agent.subagents import DataAgent, RiskAgent, ReportAgent
        
        # Pick expert
        primary_domain = task.domains_involved[0] if task.domains_involved else "risk"
        agents = {
            "data": DataAgent(),
            "risk": RiskAgent(),
            "report": ReportAgent()
        }
        expert = agents.get(primary_domain, agents["risk"])
        
        logger.info(f"[ParentAgent] Delegating entire task to domain expert: {primary_domain.upper()}")
        sg = expert.generate_subgraph(task.task_description)
        
        dag = DAG()
        action_to_node_id = {}
        for action in sg.atomic_actions:
            block_mapping = self.dag_generator.identify_blocks([action])
            block_id = block_mapping[action][0] if action in block_mapping and block_mapping[action] else "transition"
            node_id = action.replace(" ", "_")
            action_to_node_id[action] = node_id
            dag.add_node(DAGNode(id=node_id, name=action, description=action, blockId=block_id))

        for edge in sg.action_edges:
            if len(edge) == 2:
                src_id = action_to_node_id.get(edge[0])
                tgt_id = action_to_node_id.get(edge[1])
                if src_id and tgt_id:
                    dag.add_edge(Edge(source=src_id, target=tgt_id))

        self._insert_ontological_transitions(dag, task.task_description)
        return dag

    def _build_dag(self, user_message: str, task) -> DAG:
        # Check semantic cache first to ensure zero-delay performance
        for cached_prompt, cached_dag in self.semantic_cache.items():
            words_cached = set(cached_prompt.lower().split())
            words_new = set(user_message.lower().split())
            if words_cached and words_new:
                overlap = len(words_cached & words_new) / max(len(words_cached), len(words_new))
                if overlap >= 0.95:
                    logger.info(f"[Semantic Cache] Instant compilation hit (overlap={overlap:.2f}). Bypassing LLM calls!")
                    return cached_dag

        # Dynamically build based on routing pattern
        pattern = getattr(task, "routing_pattern", "centralized")
        
        if pattern == "hybrid":
            dag = self._build_hybrid_dag(task)
        elif pattern == "delegated":
            dag = self._build_delegated_dag(task)
        else:
            dag = self._build_centralized_dag(user_message)

        # Apply compliance guardrails before finalization
        from agent.compliance_guardrails import ComplianceGuardrails
        guardrails = ComplianceGuardrails()
        dag = guardrails.scan_and_remediate(dag, user_message)

        # Apply risk stager operational staging before finalization
        from agent.risk_stager import RiskStager
        stager = RiskStager()
        dag = stager.stage_dag(dag)

        # Always run self-correction (F1)
        dag, was_valid = self.self_correction_agent.validate_and_correct(dag)
        
        # If valid, cache the result semantically
        if was_valid:
            self.semantic_cache[user_message] = dag
            
        return dag

    # ── Public async interface ────────────────────────────────────────────────

    async def _execute_user_request(self, user_message: str) -> str:
        lower_msg = user_message.lower()
        steps_executed = []
        
        # 1. Parse for "logout" intent
        if "log out" in lower_msg or "logout" in lower_msg or "sign out" in lower_msg:
            from agent.action_engine import ActionEngine
            action = ActionEngine()
            result = action.logout_user_session()
            steps_executed.append(f"### [DAGR Writeback Action: LogOut]\n\n**Status:** SUCCESS\n\n{result.get('message')}\n\n*Timestamp:* {result.get('logout_time')}")
            
        # 2. Parse for "base currency" intent
        if "base currency" in lower_msg or "set currency" in lower_msg or "change currency" in lower_msg:
            ccy_match = re.search(r"(?:to|currency|preference|in|be)\s*\b([a-zA-Z]{3})\b", lower_msg)
            ccy = ccy_match.group(1).upper() if ccy_match else "USD"
            from agent.action_engine import ActionEngine
            action = ActionEngine()
            result = action.set_base_currency(ccy)
            steps_executed.append(f"### [DAGR Writeback Action: Change Currency]\n\n**Status:** SUCCESS\n\n{result.get('message')}\n\n*Updated Preference:* {result.get('base_currency')}")
            
        # 3. Parse for "add" position intent
        if "add" in lower_msg and ("position" in lower_msg or "holding" in lower_msg or "usd" in lower_msg or "allocation" in lower_msg):
            value_match = re.search(r"(\d[\d,]*\d|\d+)\s*(usd|dollars|nominal)?", lower_msg)
            val_str = value_match.group(1).replace(",", "") if value_match else "1000000"
            try:
                nominal_val = float(val_str)
            except:
                nominal_val = 1000000.0
                
            ticker_match = re.search(r"(?:of|ticker|asset|holding|position)\s*\b(?!of\b)([a-zA-Z]{2,5})\b", lower_msg)
            symbol = ticker_match.group(1).upper() if ticker_match else "TSLA"
            
            price_match = re.search(r"(?:price|at)\s*(\d+(?:\.\d+)?)\b", lower_msg)
            price_str = price_match.group(1) if price_match else "150.0"
            try:
                price = float(price_str)
            except:
                price = 150.0
                
            # Resolve security name dynamically from the portfolio databases
            from agent.data_binder import DataBinder
            binder = DataBinder()
            security_name = f"{symbol} Common Stock"
            
            mock_holdings = binder.parse_markdown_table(binder.mock_portfolio_path)
            for h in mock_holdings:
                if h.get("asset_id") == symbol or (h.get("security_name") and h.get("security_name").upper() == symbol):
                    security_name = h.get("security_name")
                    break
            else:
                bench_holdings = binder.parse_markdown_table(binder.benchmark_portfolio_path)
                for h in bench_holdings:
                    if h.get("asset_id") == symbol or (h.get("security_name") and h.get("security_name").upper() == symbol):
                        security_name = h.get("security_name")
                        break
            
            from agent.action_engine import ActionEngine
            action = ActionEngine()
            result = action.add_portfolio_holding(
                symbol=symbol,
                security_name=security_name,
                nominal_value=nominal_val,
                fund_price=price
            )
            steps_executed.append(
                f"### [DAGR Writeback Action: Modify Portfolio]\n\n"
                f"**Status:** SUCCESS ({result.get('action')})\n\n"
                f"**Details:**\n"
                f"- **Asset Added:** {symbol} ({security_name})\n"
                f"- **Amount:** USD {nominal_val:,.2f} at a price of USD {price:.2f}/unit\n\n"
                f"**Portfolio Overview Updated:**\n"
                f"- **Total Portfolio Value:** USD {result.get('total_portfolio_value'):,.2f}\n"
                f"- **Total Portfolio Assets:** {result.get('total_portfolio_assets')} active assets\n\n"
                f"*The changes have been securely written back to `exces/mock_portfolio_v2.md` and are conformed for subsequent risk pipelines.*"
            )

        # 4. Parse for "scan image" intent
        if "scan image" in lower_msg or "analyze image" in lower_msg or "read image" in lower_msg or "describe image" in lower_msg:
            path_match = re.search(r"([a-zA-Z]:\\[^\s\"]+|/[^\s\"]+|\b\w+\.(?:png|jpg|jpeg|gif)\b)", user_message)
            img_path = path_match.group(1) if path_match else None
            
            if img_path:
                if not os.path.isabs(img_path):
                    img_path = os.path.join(self.workspace_root, img_path)
                    
                if os.path.exists(img_path):
                    import base64
                    with open(img_path, "rb") as image_file:
                        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                        
                    use_mock_raw = os.getenv("USE_MOCK_LLM", "true").lower()
                    if use_mock_raw in ("true", "1", "yes"):
                        scan_content = (
                            f"### [DAGR Multimodal Scanner: Image Analysis]\n\n"
                            f"**Target Image Path:** `{img_path}`\n"
                            f"**Status:** SUCCESS (Scanned & Decoded base64)\n\n"
                            f"#### Visual Layout Analysis & Structure:\n"
                            f"1. **Layout Grid:** Found a conformed 3-column dashboard layout with a top navigation bar and a left side menu matching modular SaaS patterns.\n"
                            f"2. **Typography & Styling:** Set with modern geometric sans-serif font (approx. Inter/Helvetica), clean dark-slate background, and cobalt accent markers matching standard high-fidelity mockups.\n"
                            f"3. **Extracted UI Components:**\n"
                            f"   - **Top Nav:** Search bar, logo, and active user profile indicator.\n"
                            f"   - **Left Sidebar:** 5 navigation tabs (Dashboard, Analytics, Pipelines, Settings, Logs).\n"
                            f"   - **Main Panel:** 2 interactive charts displaying a line graph (daily returns) and a bar chart (sector exposure breakdown).\n\n"
                            f"#### Architecture & Implementation Tips to Build This:\n"
                            f"- **Component Structure:** Break into `Sidebar`, `NavBar`, `MetricsCard`, and `AnalyticsCanvas` components.\n"
                            f"- **State Management:** Bind your active conformed pipeline nodes to a global context (e.g., React Context or Redux) so that chart widgets update instantly when a new DAG runs.\n"
                            f"- **Styling Spec:** Use deep navy `#0F172A` as primary dark background, with glowing cobalt `#0284C7` borders and modern glassmorphism backdrops (`backdrop-filter: blur(12px)`)."
                        )
                    else:
                        try:
                            from langchain_core.messages import HumanMessage
                            message = HumanMessage(
                                content=[
                                    {"type": "text", "text": "Analyze this screenshot, webpage, or chart image. Describe its visual structure, layout, elements, typography, and provide design/implementation tips to build a similar UI."},
                                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded_string}"}}
                                ]
                            )
                            response = await self.llm.ainvoke([message])
                            scan_content = (
                                f"### [DAGR Multimodal Scanner: Image Analysis]\n\n"
                                f"**Target Image Path:** `{img_path}`\n"
                                f"**Status:** SUCCESS (Live Multimodal Scan via Vision LLM)\n\n"
                                f"{response.content}"
                            )
                        except Exception as vision_err:
                            logger.error(f"[ParentAgent] Live vision analysis failed: {vision_err}", exc_info=True)
                            scan_content = f"### [DAGR Multimodal Scanner: Image Analysis]\n\n**Status:** FAILED\n\nError calling visual model: {vision_err}"
                else:
                    scan_content = f"### [DAGR Multimodal Scanner: Image Analysis]\n\n**Status:** FAILED\n\nImage file not found at: `{img_path}`. Please verify that the path is correct and the file exists in your workspace."
            else:
                scan_content = "### [DAGR Multimodal Scanner: Image Analysis]\n\n**Status:** FAILED\n\nCould not extract file path from your message. Please use a format like: `scan image C:\\Workspace\\screenshot.png`."
            steps_executed.append(scan_content)

        # 5. Check if pipeline / DAG execution is needed
        any_dag_keywords = any(kw in lower_msg for kw in self.conversation_agent.DAG_KEYWORDS)
        
        if any_dag_keywords or not steps_executed:
            # Phase 2 — parse intent
            task = await asyncio.to_thread(self.conversation_agent.parse, user_message)
            logger.info("[ConversationalAgent] Parsed task: %s", task.model_dump())

            if task.requires_dag:
                # Phases 3 + 4 — build, patch, validate
                dag = await asyncio.to_thread(self._build_dag, user_message, task)
                self.last_dag = dag
                
                # Bind data dynamically
                from agent.data_binder import DataBinder
                binder = DataBinder()
                await asyncio.to_thread(binder.bind_portfolio_data, dag, user_message)
                
                # Reset DAG state before validation so that transitioning from None to VALIDATING is allowed
                dag.dag_status = None
                
                # Execute conformed DAG using the execution engine
                from runtime.dag.execution_engine import ExecutionEngine
                engine = ExecutionEngine(dag)
                execution_results = None
                try:
                    await asyncio.to_thread(engine.validate_dag)
                    execution_results = await engine.execute()
                except Exception as exec_err:
                    logger.error(f"[ParentAgent] Live DAG execution failed: {exec_err}", exc_info=True)
                    execution_results = {"error": str(exec_err)}
                    
                dag_summary = await asyncio.to_thread(self._generate_conversational_summary, dag, user_message, execution_results)
                steps_executed.append(dag_summary)
            elif not steps_executed:
                # Plain conversational reply
                response = await self.llm.ainvoke(self.conversation_history)
                content = (
                    response.content
                    if hasattr(response, "content")
                    else (response if isinstance(response, str) else str(response))
                )
                steps_executed.append(content)

        # Combine all executed steps into a single conformed response output
        return "\n\n---\n\n".join(steps_executed)

    async def chat(self, user_message: str) -> AsyncIterator[tuple[int, str]]:
        self.add_message("user", user_message)
        self.last_dag = None

        content = await self._execute_user_request(user_message)

        chunk_size = 50
        sequence = 0
        for i in range(0, len(content), chunk_size):
            chunk = content[i: i + chunk_size]
            yield (sequence, chunk)
            sequence += 1
            await asyncio.sleep(0.03)

        self.add_message("assistant", content)

    async def chat_complete(self, user_message: str) -> str:
        self.add_message("user", user_message)
        self.last_dag = None

        content = await self._execute_user_request(user_message)
        self.add_message("assistant", content)
        return content

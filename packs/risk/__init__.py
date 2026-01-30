from template.dag_template import DAGTemplate
from runtime.dag.dag import DAG, DAGNode, Edge


class RiskPortfolioReturnsDAG(DAGTemplate):
    """Portfolio returns and performance analysis workflow."""
    
    def get_dag_id(self) -> str:
        return "risk_portfolio_returns"
    
    def create_dag(self) -> DAG:
        """Creates a portfolio returns and performance analysis DAG."""
        dag = DAG()
        
        # Create nodes
        node1 = DAGNode(
            id="data_ingestion",
            name="Data Ingestion",
            description="Ingest prices, FX rates, positions, transactions, benchmarks",
            blockId="DataIngestionBlock",
            inputs={}
        )
        
        node2 = DAGNode(
            id="data_validation",
            name="Data Validation",
            description="Validate data quality per validator catalogue",
            blockId="DataValidationBlock",
            inputs={}
        )
        
        node3 = DAGNode(
            id="price_adjustment",
            name="Price Adjustment",
            description="Apply corporate actions and total return factors",
            blockId="PriceAdjustmentBlock",
            inputs={}
        )
        
        node4 = DAGNode(
            id="fx_conversion",
            name="FX Conversion",
            description="Convert multi-currency positions to base currency",
            blockId="FXConversionBlock",
            inputs={}
        )
        
        node5 = DAGNode(
            id="returns_calculation",
            name="Returns Calculation",
            description="Calculate absolute returns (HPR, TWRR)",
            blockId="ReturnsCalculationBlock",
            inputs={}
        )
        
        node6 = DAGNode(
            id="irr_xirr",
            name="IRR/XIRR",
            description="Calculate IRR/XIRR for cash-flow based returns",
            blockId="IRRXIRRBlock",
            inputs={}
        )
        
        node7 = DAGNode(
            id="cagr",
            name="CAGR",
            description="Calculate Compound Annual Growth Rate",
            blockId="CAGRBlock",
            inputs={}
        )
        
        node8 = DAGNode(
            id="alpha_calculation",
            name="Alpha Calculation",
            description="Calculate Jensen alpha vs benchmark",
            blockId="AlphaCalculationBlock",
            inputs={}
        )
        
        node9 = DAGNode(
            id="expected_return",
            name="Expected Return",
            description="Calculate ex-ante expected return (CAPM)",
            blockId="ExpectedReturnBlock",
            inputs={}
        )
        
        # Add nodes
        dag.add_node(node1)
        dag.add_node(node2)
        dag.add_node(node3)
        dag.add_node(node4)
        dag.add_node(node5)
        dag.add_node(node6)
        dag.add_node(node7)
        dag.add_node(node8)
        dag.add_node(node9)
        
        # Create edges
        dag.add_edge(Edge(source="data_ingestion", target="data_validation"))
        dag.add_edge(Edge(source="data_validation", target="price_adjustment"))
        dag.add_edge(Edge(source="price_adjustment", target="fx_conversion"))
        dag.add_edge(Edge(source="fx_conversion", target="returns_calculation"))
        dag.add_edge(Edge(source="returns_calculation", target="irr_xirr"))
        dag.add_edge(Edge(source="returns_calculation", target="cagr"))
        dag.add_edge(Edge(source="irr_xirr", target="alpha_calculation"))
        dag.add_edge(Edge(source="cagr", target="alpha_calculation"))
        dag.add_edge(Edge(source="alpha_calculation", target="expected_return"))
        
        return dag


class RiskDistributionDAG(DAGTemplate):
    """Risk distribution and tail metrics analysis."""
    
    def get_dag_id(self) -> str:
        return "risk_distribution"
    
    def create_dag(self) -> DAG:
        """Creates a risk distribution analysis DAG."""
        dag = DAG()
        
        node1 = DAGNode(
            id="returns_calc",
            name="Returns Calculation",
            description="Calculate returns series",
            blockId="ReturnsCalculationBlock",
            inputs={}
        )
        
        node2 = DAGNode(
            id="volatility",
            name="Volatility",
            description="Calculate realized/rolling volatility",
            blockId="VolatilityBlock",
            inputs={}
        )
        
        node3 = DAGNode(
            id="drawdown",
            name="Drawdown",
            description="Calculate max drawdown and drawdown series",
            blockId="DrawdownBlock",
            inputs={}
        )
        
        node4 = DAGNode(
            id="distribution_stats",
            name="Distribution Stats",
            description="Calculate skew, kurtosis, percentiles",
            blockId="DistributionStatsBlock",
            inputs={}
        )
        
        dag.add_node(node1)
        dag.add_node(node2)
        dag.add_node(node3)
        dag.add_node(node4)
        
        dag.add_edge(Edge(source="returns_calc", target="volatility"))
        dag.add_edge(Edge(source="returns_calc", target="drawdown"))
        dag.add_edge(Edge(source="volatility", target="distribution_stats"))
        dag.add_edge(Edge(source="drawdown", target="distribution_stats"))
        
        return dag


class RiskVaRESDAG(DAGTemplate):
    """Value at Risk and Expected Shortfall calculation with backtesting."""
    
    def get_dag_id(self) -> str:
        return "risk_var_es"
    
    def create_dag(self) -> DAG:
        """Creates a VaR & ES analysis DAG."""
        dag = DAG()
        
        node1 = DAGNode(
            id="price_adj",
            name="Price Adjustment",
            description="Apply corporate actions",
            blockId="PriceAdjustmentBlock",
            inputs={}
        )
        
        node2 = DAGNode(
            id="fx_conv",
            name="FX Conversion",
            description="Convert to base currency",
            blockId="FXConversionBlock",
            inputs={}
        )
        
        node3 = DAGNode(
            id="var_historical",
            name="VaR Historical Simulation",
            description="Calculate Historical Simulation VaR",
            blockId="VaRHistoricalSimulationBlock",
            inputs={}
        )
        
        node4 = DAGNode(
            id="expected_shortfall",
            name="Expected Shortfall",
            description="Calculate Expected Shortfall (CVaR)",
            blockId="ExpectedShortfallBlock",
            inputs={}
        )
        
        node5 = DAGNode(
            id="var_backtesting",
            name="VaR Backtesting",
            description="Kupiec backtesting for VaR",
            blockId="VaRBacktestingBlock",
            inputs={}
        )
        
        dag.add_node(node1)
        dag.add_node(node2)
        dag.add_node(node3)
        dag.add_node(node4)
        dag.add_node(node5)
        
        dag.add_edge(Edge(source="price_adj", target="var_historical"))
        dag.add_edge(Edge(source="fx_conv", target="var_historical"))
        dag.add_edge(Edge(source="var_historical", target="expected_shortfall"))
        dag.add_edge(Edge(source="expected_shortfall", target="var_backtesting"))
        
        return dag


class RiskFactorDAG(DAGTemplate):
    """Factor exposure and tracking error analysis."""
    
    def get_dag_id(self) -> str:
        return "risk_factor"
    
    def create_dag(self) -> DAG:
        """Creates a factor risk analysis DAG."""
        dag = DAG()
        
        node1 = DAGNode(
            id="factor_exposure",
            name="Factor Exposure",
            description="Calculate factor exposures",
            blockId="FactorExposureBlock",
            inputs={}
        )
        
        node2 = DAGNode(
            id="returns_calc",
            name="Returns Calculation",
            description="Calculate returns series",
            blockId="ReturnsCalculationBlock",
            inputs={}
        )
        
        node3 = DAGNode(
            id="tracking_error",
            name="Tracking Error",
            description="Calculate ex-ante tracking error",
            blockId="TrackingErrorBlock",
            inputs={}
        )
        
        node4 = DAGNode(
            id="factor_contribution",
            name="Factor Contribution",
            description="Calculate factor contribution to risk",
            blockId="FactorContributionBlock",
            inputs={}
        )
        
        dag.add_node(node1)
        dag.add_node(node2)
        dag.add_node(node3)
        dag.add_node(node4)
        
        dag.add_edge(Edge(source="factor_exposure", target="tracking_error"))
        dag.add_edge(Edge(source="returns_calc", target="tracking_error"))
        dag.add_edge(Edge(source="tracking_error", target="factor_contribution"))
        
        return dag


class RiskSensitivityDAG(DAGTemplate):
    """Duration, convexity, and beta sensitivity analysis."""
    
    def get_dag_id(self) -> str:
        return "risk_sensitivity"
    
    def create_dag(self) -> DAG:
        """Creates a sensitivity analysis DAG."""
        dag = DAG()
        
        node1 = DAGNode(
            id="duration_convexity",
            name="Duration & Convexity",
            description="Calculate duration, convexity, DV01",
            blockId="DurationConvexityBlock",
            inputs={}
        )
        
        node2 = DAGNode(
            id="beta_calculation",
            name="Beta Calculation",
            description="Calculate portfolio beta",
            blockId="BetaCalculationBlock",
            inputs={}
        )
        
        dag.add_node(node1)
        dag.add_node(node2)
        
        # Parallel execution - no edges between them
        
        return dag


class RiskStressTestDAG(DAGTemplate):
    """Historical stress scenario analysis."""
    
    def get_dag_id(self) -> str:
        return "risk_stress_test"
    
    def create_dag(self) -> DAG:
        """Creates a stress testing DAG."""
        dag = DAG()
        
        node1 = DAGNode(
            id="price_adj",
            name="Price Adjustment",
            description="Apply corporate actions",
            blockId="PriceAdjustmentBlock",
            inputs={}
        )
        
        node2 = DAGNode(
            id="fx_conv",
            name="FX Conversion",
            description="Convert to base currency",
            blockId="FXConversionBlock",
            inputs={}
        )
        
        node3 = DAGNode(
            id="stress_test",
            name="Stress Test",
            description="Apply historical stress scenarios",
            blockId="StressTestBlock",
            inputs={}
        )
        
        dag.add_node(node1)
        dag.add_node(node2)
        dag.add_node(node3)
        
        dag.add_edge(Edge(source="price_adj", target="stress_test"))
        dag.add_edge(Edge(source="fx_conv", target="stress_test"))
        
        return dag


class RiskExposureDAG(DAGTemplate):
    """Exposure and concentration analysis."""
    
    def get_dag_id(self) -> str:
        return "risk_exposure"
    
    def create_dag(self) -> DAG:
        """Creates an exposure and concentration analysis DAG."""
        dag = DAG()
        
        node1 = DAGNode(
            id="fx_conv",
            name="FX Conversion",
            description="Convert to base currency",
            blockId="FXConversionBlock",
            inputs={}
        )
        
        node2 = DAGNode(
            id="exposure_analysis",
            name="Exposure Analysis",
            description="Calculate exposure by asset, sector, region",
            blockId="ExposureAnalysisBlock",
            inputs={}
        )
        
        node3 = DAGNode(
            id="concentration_analysis",
            name="Concentration Analysis",
            description="Calculate concentration metrics (HHI, top N holdings)",
            blockId="ConcentrationAnalysisBlock",
            inputs={}
        )
        
        dag.add_node(node1)
        dag.add_node(node2)
        dag.add_node(node3)
        
        dag.add_edge(Edge(source="fx_conv", target="exposure_analysis"))
        dag.add_edge(Edge(source="exposure_analysis", target="concentration_analysis"))
        
        return dag


class RiskCompleteDAG(DAGTemplate):
    """Complete risk analysis workflow combining all capabilities."""
    
    def get_dag_id(self) -> str:
        return "risk_complete"
    
    def create_dag(self) -> DAG:
        """Creates a complete risk analysis DAG combining all workflows."""
        dag = DAG()
        
        # Data ingestion and validation
        node1 = DAGNode(id="data_ingestion", name="Data Ingestion", description="Ingest data", blockId="DataIngestionBlock", inputs={})
        node2 = DAGNode(id="data_validation", name="Data Validation", description="Validate data", blockId="DataValidationBlock", inputs={})
        node3 = DAGNode(id="data_profiling", name="Data Profiling", description="Profile data", blockId="DataProfilingBlock", inputs={})
        
        # Price adjustment and FX conversion
        node4 = DAGNode(id="price_adjustment", name="Price Adjustment", description="Adjust prices", blockId="PriceAdjustmentBlock", inputs={})
        node5 = DAGNode(id="fx_conversion", name="FX Conversion", description="Convert FX", blockId="FXConversionBlock", inputs={})
        
        # Returns calculation
        node6 = DAGNode(id="returns_calculation", name="Returns Calculation", description="Calculate returns", blockId="ReturnsCalculationBlock", inputs={})
        
        # Risk distribution (parallel)
        node7 = DAGNode(id="volatility", name="Volatility", description="Calculate volatility", blockId="VolatilityBlock", inputs={})
        node8 = DAGNode(id="drawdown", name="Drawdown", description="Calculate drawdown", blockId="DrawdownBlock", inputs={})
        node9 = DAGNode(id="irr_xirr", name="IRR/XIRR", description="Calculate IRR/XIRR", blockId="IRRXIRRBlock", inputs={})
        node10 = DAGNode(id="cagr", name="CAGR", description="Calculate CAGR", blockId="CAGRBlock", inputs={})
        node11 = DAGNode(id="alpha_calculation", name="Alpha", description="Calculate alpha", blockId="AlphaCalculationBlock", inputs={})
        
        # VaR & ES
        node12 = DAGNode(id="var_historical", name="VaR Historical", description="Calculate VaR", blockId="VaRHistoricalSimulationBlock", inputs={})
        node13 = DAGNode(id="expected_shortfall", name="Expected Shortfall", description="Calculate ES", blockId="ExpectedShortfallBlock", inputs={})
        node14 = DAGNode(id="var_backtesting", name="VaR Backtesting", description="Backtest VaR", blockId="VaRBacktestingBlock", inputs={})
        
        # Factor risk
        node15 = DAGNode(id="factor_exposure", name="Factor Exposure", description="Calculate factor exposure", blockId="FactorExposureBlock", inputs={})
        node16 = DAGNode(id="tracking_error", name="Tracking Error", description="Calculate tracking error", blockId="TrackingErrorBlock", inputs={})
        
        # Sensitivity (parallel)
        node17 = DAGNode(id="duration_convexity", name="Duration & Convexity", description="Calculate duration/convexity", blockId="DurationConvexityBlock", inputs={})
        node18 = DAGNode(id="beta_calculation", name="Beta", description="Calculate beta", blockId="BetaCalculationBlock", inputs={})
        
        # Stress test
        node19 = DAGNode(id="stress_test", name="Stress Test", description="Apply stress scenarios", blockId="StressTestBlock", inputs={})
        
        # Exposure
        node20 = DAGNode(id="exposure_analysis", name="Exposure Analysis", description="Analyze exposure", blockId="ExposureAnalysisBlock", inputs={})
        node21 = DAGNode(id="concentration_analysis", name="Concentration Analysis", description="Analyze concentration", blockId="ConcentrationAnalysisBlock", inputs={})
        
        # Add all nodes
        for node in [node1, node2, node3, node4, node5, node6, node7, node8, node9, node10, node11, 
                     node12, node13, node14, node15, node16, node17, node18, node19, node20, node21]:
            dag.add_node(node)
        
        # Create edges
        dag.add_edge(Edge(source="data_ingestion", target="data_validation"))
        dag.add_edge(Edge(source="data_validation", target="data_profiling"))
        dag.add_edge(Edge(source="data_profiling", target="price_adjustment"))
        dag.add_edge(Edge(source="price_adjustment", target="fx_conversion"))
        dag.add_edge(Edge(source="fx_conversion", target="returns_calculation"))
        
        # Returns calculation to parallel risk metrics
        dag.add_edge(Edge(source="returns_calculation", target="volatility"))
        dag.add_edge(Edge(source="returns_calculation", target="drawdown"))
        dag.add_edge(Edge(source="returns_calculation", target="irr_xirr"))
        dag.add_edge(Edge(source="returns_calculation", target="cagr"))
        dag.add_edge(Edge(source="returns_calculation", target="alpha_calculation"))
        
        # VaR & ES chain
        dag.add_edge(Edge(source="price_adjustment", target="var_historical"))
        dag.add_edge(Edge(source="fx_conversion", target="var_historical"))
        dag.add_edge(Edge(source="var_historical", target="expected_shortfall"))
        dag.add_edge(Edge(source="expected_shortfall", target="var_backtesting"))
        
        # Factor risk
        dag.add_edge(Edge(source="factor_exposure", target="tracking_error"))
        dag.add_edge(Edge(source="returns_calculation", target="tracking_error"))
        
        # Sensitivity (parallel - no edges)
        
        # Stress test
        dag.add_edge(Edge(source="price_adjustment", target="stress_test"))
        dag.add_edge(Edge(source="fx_conversion", target="stress_test"))
        
        # Exposure
        dag.add_edge(Edge(source="fx_conversion", target="exposure_analysis"))
        dag.add_edge(Edge(source="exposure_analysis", target="concentration_analysis"))
        
        return dag


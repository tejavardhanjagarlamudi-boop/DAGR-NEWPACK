from template.block_template import BlockTemplate
from typing import Type, Optional, List
from pydantic import BaseModel
import numpy as np
import pandas as pd
from scipy.optimize import fsolve, newton
from datetime import datetime, timedelta


class IRRXIRRBlock(BlockTemplate):
    """
    Calculates Internal Rate of Return (IRR) and Extended IRR (XIRR) for cash-flow based returns.
    
    This block solves for the discount rate that makes the Net Present Value (NPV) of cash flows equal to zero.
    It handles both regular interval (IRR) and irregular interval (XIRR) cash flow series.
    
    IRR/XIRR Equation:
    NPV = Σ(CF_i / (1 + r)^t_i) = 0
    where CF_i = cash flow at time t_i, r = IRR/XIRR
    
    Calculation Methods:
    1. IRR: Assumes equal time periods between cash flows
    2. XIRR: Uses actual day count between cash flows for irregular intervals
    
    Solver Algorithm:
    - Newton-Raphson method with bracketed fallback
    - Maximum iterations: 100
    - Tolerance: 1e-10
    - Initial guess: -0.99 to 0.99 range
    
    Pre-Conditions:
    - Requires at least one sign change in cash-flow series (positive and negative flows)
    - Returns null with reason if insufficient_flows, multiple_roots, or no_convergence
    
    Failure Cases:
    - insufficient_flows: All cash flows have same sign
    - multiple_roots: Multiple solutions exist (rare)
    - no_convergence: Solver fails to converge within iterations
    """
    
    def execute(self, inputs: BaseModel, *args, **kwargs) -> BaseModel:
        """
        Execute IRR/XIRR calculation with Newton-Raphson solver.
        
        Processing steps:
        1. Load cash flows, dates, and initial value
        2. Check for sign changes (pre-condition)
        3. Calculate time periods (IRR vs XIRR)
        4. Set up NPV equation
        5. Solve using Newton-Raphson with fallback
        6. Validate solution
        7. Return IRR/XIRR value or null with reason
        """
        output_class = self.get_block_outputs()
        
        cash_flows = inputs.cash_flows if hasattr(inputs, 'cash_flows') else []
        dates = inputs.dates if hasattr(inputs, 'dates') else []
        initial_value = inputs.initial_value if hasattr(inputs, 'initial_value') else 0.0
        
        if not cash_flows or len(cash_flows) < 2:
            return output_class(
                irr_value=None,
                xirr_value=None,
                reason="insufficient_flows"
            )
        
        # Convert to numpy arrays
        cash_flows_array = np.array(cash_flows, dtype=float)
        
        # Check for sign changes (pre-condition)
        positive_flows = np.sum(cash_flows_array > 0)
        negative_flows = np.sum(cash_flows_array < 0)
        
        if positive_flows == 0 or negative_flows == 0:
            return output_class(
                irr_value=None,
                xirr_value=None,
                reason="insufficient_flows"
            )
        
        # Calculate IRR (regular intervals)
        irr_value = None
        irr_reason = None
        
        try:
            def npv_irr(rate):
                """NPV function for IRR (equal periods)."""
                periods = np.arange(len(cash_flows_array))
                return np.sum(cash_flows_array / ((1 + rate) ** periods))
            
            # Try Newton-Raphson
            try:
                irr_value = newton(npv_irr, 0.0, maxiter=100, tol=1e-10)
            except:
                # Try bracketed method
                try:
                    # Find bracket
                    for guess in np.linspace(-0.99, 0.99, 100):
                        try:
                            irr_value = fsolve(npv_irr, guess, xtol=1e-10)[0]
                            if abs(npv_irr(irr_value)) < 1e-10:
                                break
                        except:
                            continue
                except:
                    irr_reason = "no_convergence"
            
            # Validate solution
            if irr_value is not None:
                if abs(npv_irr(irr_value)) > 1e-6:
                    irr_reason = "no_convergence"
                    irr_value = None
                elif irr_value < -1.0 or irr_value > 10.0:
                    irr_reason = "multiple_roots"
                    irr_value = None
        except Exception as e:
            irr_reason = "no_convergence"
        
        # Calculate XIRR (irregular intervals)
        xirr_value = None
        xirr_reason = None
        
        if dates and len(dates) == len(cash_flows):
            try:
                # Convert dates to datetime
                date_objects = [pd.to_datetime(d) for d in dates]
                start_date = date_objects[0]
                
                # Calculate days from start
                days_from_start = [(d - start_date).days / 365.25 for d in date_objects]
                
                def npv_xirr(rate):
                    """NPV function for XIRR (irregular periods)."""
                    return np.sum(cash_flows_array / ((1 + rate) ** np.array(days_from_start)))
                
                # Try Newton-Raphson
                try:
                    xirr_value = newton(npv_xirr, 0.0, maxiter=100, tol=1e-10)
                except:
                    # Try bracketed method
                    try:
                        for guess in np.linspace(-0.99, 0.99, 100):
                            try:
                                xirr_value = fsolve(npv_xirr, guess, xtol=1e-10)[0]
                                if abs(npv_xirr(xirr_value)) < 1e-10:
                                    break
                            except:
                                continue
                    except:
                        xirr_reason = "no_convergence"
                
                # Validate solution
                if xirr_value is not None:
                    if abs(npv_xirr(xirr_value)) > 1e-6:
                        xirr_reason = "no_convergence"
                        xirr_value = None
                    elif xirr_value < -1.0 or xirr_value > 10.0:
                        xirr_reason = "multiple_roots"
                        xirr_value = None
            except Exception as e:
                xirr_reason = "no_convergence"
        
        # Determine final reason
        reason = None
        if irr_value is None and xirr_value is None:
            reason = irr_reason or xirr_reason or "insufficient_flows"
        
        return output_class(
            irr_value=float(irr_value) if irr_value is not None else None,
            xirr_value=float(xirr_value) if xirr_value is not None else None,
            reason=reason
        )
    
    def get_block_name(self) -> str:
        return "IRRXIRRBlock"
    
    def get_block_description(self) -> str:
        return (
            "Calculates Internal Rate of Return (IRR) and Extended IRR (XIRR) for cash-flow based returns by solving "
            "NPV = Σ(CF_i / (1 + r)^t_i) = 0. IRR assumes equal time periods between cash flows, while XIRR uses actual "
            "day count for irregular intervals. Implements Newton-Raphson solver with bracketed fallback, maximum "
            "100 iterations, and tolerance 1e-10. Requires at least one sign change in cash-flow series (pre-condition). "
            "Returns null with reason if insufficient_flows (all same sign), multiple_roots (multiple solutions), or "
            "no_convergence (solver fails). Validates solutions and ensures reasonable rate bounds."
        )
    
    def get_block_inputs(self) -> Type[BaseModel]:
        class IRRXIRRInputs(BaseModel):
            cash_flows: List[float]
            dates: List[str]
            initial_value: float
        return IRRXIRRInputs
    
    def get_block_outputs(self) -> Type[BaseModel]:
        class IRRXIRROutputs(BaseModel):
            irr_value: Optional[float] = None
            xirr_value: Optional[float] = None
            reason: Optional[str] = None
        return IRRXIRROutputs

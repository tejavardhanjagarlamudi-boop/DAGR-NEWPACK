import os
import re
import json
import pandas as pd
from typing import Dict, Any, List
from datetime import datetime

class ActionEngine:
    """
    Implements DAGR-style Action-Writebacks. Exposes secure, atomic
    state mutation tools that write back to files, databases, and system configurations.
    """
    
    def __init__(self, workspace_root: str = None):
        if workspace_root is None:
            # Dynamically resolve project root (parent directory of agent/)
            workspace_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.workspace_root = workspace_root
        self.exces_dir = os.path.join(workspace_root, "exces")
        self.mock_portfolio_path = os.path.join(self.exces_dir, "mock_portfolio_v2.md")
        self.session_path = os.path.join(workspace_root, "runtime", "session.json")
        self.settings_path = os.path.join(workspace_root, "runtime", "settings.json")
        
        # Ensure runtime directory exists
        os.makedirs(os.path.join(workspace_root, "runtime"), exist_ok=True)

    def _parse_full_markdown_file(self) -> Dict[str, Any]:
        """Loads and parses the structure of mock_portfolio_v2.md."""
        if not os.path.exists(self.mock_portfolio_path):
            raise FileNotFoundError(f"Portfolio file not found at {self.mock_portfolio_path}")
            
        with open(self.mock_portfolio_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Parse out holdings section
        holdings_regex = r"(## Portfolio Holdings \(\d+ Assets\)\n\n\|.*?\|.*?\|\n)([\s\S]*?)(?=\n\n---|\Z)"
        match = re.search(holdings_regex, content)
        
        # Let's fallback to manual parse if regex doesn't match perfectly
        lines = content.split('\n')
        holdings_section_index = -1
        for idx, line in enumerate(lines):
            if "## Portfolio Holdings" in line:
                holdings_section_index = idx
                break
                
        if holdings_section_index == -1:
            raise ValueError("Could not locate 'Portfolio Holdings' section in file.")
            
        # Extract headers and values
        table_lines = []
        for line in lines[holdings_section_index + 2:]:
            stripped = line.strip()
            if stripped.startswith('|'):
                table_lines.append(stripped)
            elif stripped == "" and len(table_lines) > 2:
                break
                
        headers = [h.strip() for h in table_lines[0].split('|')[1:-1]]
        records = []
        for line in table_lines[2:]:
            cols = [c.strip() for c in line.split('|')[1:-1]]
            if len(cols) != len(headers):
                continue
            record = {}
            for h, val in zip(headers, cols):
                if val == '-' or val == '':
                    record[h] = None
                else:
                    try:
                        if '.' in val:
                            record[h] = float(val)
                        else:
                            record[h] = int(val)
                    except ValueError:
                        record[h] = val
            records.append(record)
            
        return {
            "records": records,
            "headers": headers,
            "pre_lines": lines[:holdings_section_index],
            "post_lines": lines[holdings_section_index + len(table_lines) + 2:]
        }

    def add_portfolio_holding(
        self, 
        symbol: str, 
        security_name: str, 
        nominal_value: float, 
        fund_price: float,
        sector_gics: str = "Technology",
        industry_gics: str = "Software - Application",
        rating: str = "NR"
    ) -> Dict[str, Any]:
        """
        Action: Mutates mock_portfolio_v2.md, adding or updating an active asset position.
        Automatically recalculates unit counts, updates overview metrics (asset count, value).
        """
        # Load and parse file
        parsed = self._parse_full_markdown_file()
        records = parsed["records"]
        headers = parsed["headers"]
        
        # Check if asset already exists
        existing = next((r for r in records if r.get("asset_id") == symbol), None)
        units = nominal_value / fund_price
        
        if existing:
            # Update nominal value and security units
            existing["nominal_value"] = float(existing.get("nominal_value", 0.0) + nominal_value)
            existing["security_units"] = float(existing.get("security_units", 0.0) + units)
            existing["fund_price"] = float(fund_price)
            action_performed = "UPDATED"
        else:
            # Create new row record
            new_record = {
                "asset_id": symbol,
                "id_type": "ISIN" if len(symbol) >= 12 else "TICKER",
                "date": "2025-01-01",
                "fund_price": float(fund_price),
                "price_currency": "USD",
                "asset_class": "Equity",
                "asset_type": "Common Stock",
                "security_name": security_name,
                "rating": rating,
                "sector_gics": sector_gics,
                "industry_gics": industry_gics,
                "internal_classification": "Equity",
                "nominal_value": float(nominal_value),
                "security_units": float(units),
                "coupon_rate": "-",
                "maturity_date": "-",
                "duration": "-"
            }
            records.append(new_record)
            action_performed = "ADDED"
            
        # Recalculate Portfolio Overview total assets and total value
        total_assets = len(records)
        total_value = sum(float(r.get("nominal_value", 0.0)) for r in records if r.get("nominal_value"))
        
        # Format the Holdings section back to markdown
        holdings_table_lines = [
            f"## Portfolio Holdings ({total_assets} Assets)",
            "",
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join(["---"] * len(headers)) + " |"
        ]
        for r in records:
            cols = []
            for h in headers:
                val = r.get(h)
                if val is None:
                    cols.append("-")
                elif isinstance(val, float):
                    cols.append(f"{val:.2f}")
                else:
                    cols.append(str(val))
            holdings_table_lines.append("| " + " | ".join(cols) + " |")
            
        # Re-build the full file contents, modifying the Portfolio Overview table
        pre_lines = parsed["pre_lines"]
        for idx, line in enumerate(pre_lines):
            if "**Total Value**" in line:
                pre_lines[idx] = f"| **Total Value** | USD {total_value:,.2f} |"
            elif "**Total Assets**" in line:
                pre_lines[idx] = f"| **Total Assets** | {total_assets} |"
                
        # Re-write file
        full_content = "\n".join(pre_lines) + "\n\n" + "\n".join(holdings_table_lines) + "\n\n---\n\n## Summary\n\n| Asset Class | Count | Value (USD) | Weight |\n|-------------|-------|-------------|--------|\n"
        equity_count = sum(1 for r in records if r.get("asset_class") == "Equity")
        equity_val = sum(float(r.get("nominal_value", 0.0)) for r in records if r.get("asset_class") == "Equity")
        fi_count = sum(1 for r in records if r.get("asset_class") == "Fixed Income")
        fi_val = sum(float(r.get("nominal_value", 0.0)) for r in records if r.get("asset_class") == "Fixed Income")
        
        full_content += f"| Equity | {equity_count} | {equity_val:,.2f} | {equity_val/total_value*100:.0f}% |\n"
        if fi_count > 0:
            full_content += f"| Fixed Income | {fi_count} | {fi_val:,.2f} | {fi_val/total_value*100:.0f}% |\n"
        full_content += f"| **Total** | **{total_assets}** | **{total_value:,.2f}** | **100%** |\n"
        
        with open(self.mock_portfolio_path, 'w', encoding='utf-8') as f:
            f.write(full_content)
            
        return {
            "status": "success",
            "action": action_performed,
            "asset_id": symbol,
            "security_name": security_name,
            "nominal_value": float(existing["nominal_value"] if existing else nominal_value),
            "total_portfolio_value": total_value,
            "total_portfolio_assets": total_assets
        }

    def logout_user_session(self) -> Dict[str, Any]:
        """
        Action: Terminates the user session by writing to self.session_path.
        """
        current_user = os.getenv("USER") or os.getenv("USERNAME") or "SystemUser"
        session_data = {
            "authenticated": False,
            "user": current_user,
            "logout_time": str(datetime.now())
        }
        with open(self.session_path, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, indent=4)
            
        return {
            "status": "success",
            "message": "User session has been terminated successfully. Session state updated to unauthenticated.",
            "logout_time": session_data["logout_time"]
        }

    def set_base_currency(self, base_currency: str) -> Dict[str, Any]:
        """
        Action: Updates base currency preference of the platform.
        """
        settings_data = {
            "base_currency": base_currency.upper(),
            "updated_at": str(datetime.now())
        }
        with open(self.settings_path, 'w', encoding='utf-8') as f:
            json.dump(settings_data, f, indent=4)
            
        return {
            "status": "success",
            "message": f"Global system base currency updated successfully to {base_currency.upper()}.",
            "base_currency": base_currency.upper()
        }

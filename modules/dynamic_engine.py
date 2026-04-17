import pandas as pd
import numpy as np

class DynamicEngine:
    def __init__(self):
        pass

    def execute_dna(self, df, formula):
        """
        Executes a string formula on the dataframe.
        SAFEGUARDS:
        - Only allows access to 'df', 'pd', 'np'.
        """
        if not formula or not isinstance(formula, str):
            return None

        # Sandbox context
        local_scope = {"df": df, "pd": pd, "np": np}
        
        try:
            # We use eval for simple expressions. 
            # For complex logic involving statements, we'd need exec but eval is safer for "formulas"
            result = eval(formula, {"__builtins__": None}, local_scope)
            return result
        except SyntaxError:
            # Maybe it needs Exec? (e.g. assignments). We skip for now.
            return None
        except KeyError as e:
            return f"MISSING_COL: {str(e)}"
        except Exception as e:
            return f"ERROR: {str(e)}"

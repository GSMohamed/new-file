
import unittest
import pandas as pd
import numpy as np
import sys
import os

# Add parent dir to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.cleaner import DataCleaner

class TestAdvancedFeatures(unittest.TestCase):
    def setUp(self):
        self.cleaner = DataCleaner()
        
    def test_synthetic_generation_small_data(self):
        # Create small dataframe
        df = pd.DataFrame({
            'A': range(10),
            'B': range(10, 20)
        })
        
        # Test synthetic generation (should boost size)
        df_boosted = self.cleaner._step0_synthetic_generation(df, "en")
        self.assertGreater(len(df_boosted), len(df))
        self.assertTrue(len(df_boosted) >= 500 or len(df_boosted) >= 20) 
        
    def test_semantic_harmonization(self):
        df = pd.DataFrame({
            'Country': ['USA', 'U.S.A.', 'U.S.A', 'USA', 'UK', 'U.K.']
        })
        
        # Test harmonization
        df_cleaned = self.cleaner._step9_text_cleaning(df, "en", harmonize=True)
        # USA and U.S.A. should ideally be merged or at least stripped
        # My implementation strips dots, so U.S.A. -> USA
        self.assertTrue('USA' in df_cleaned['Country'].values)
        self.assertTrue('U.S.A.' not in df_cleaned['Country'].values)
        self.assertTrue('UK' in df_cleaned['Country'].values)
        
    def test_deep_learning_imputation_placeholder(self):
        # Create dataframe with missing values suitable for DL (needs > 50 rows)
        df = pd.DataFrame(np.random.rand(100, 3), columns=['A', 'B', 'C'])
        df.loc[0:10, 'A'] = np.nan
        
        # Check if it runs without crashing
        try:
            df_imputed = self.cleaner._step4_predictive_imputation(df, "en", use_deep_learning=True)
            self.assertEqual(df_imputed['A'].isnull().sum(), 0)
        except ImportError:
            print("Skipping DL test as libraries might be missing")
        except Exception as e:
            self.fail(f"Deep Learning imputation crashed: {e}")

if __name__ == '__main__':
    unittest.main()

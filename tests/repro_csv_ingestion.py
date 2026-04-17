
import pandas as pd
import io
import unittest

class TestSmartIngestion(unittest.TestCase):
    def smart_load(self, file_buffer):
        try:
            # 1. Standard Load
            df = pd.read_csv(file_buffer)
            
            # 2. Check for "Standard Failure" (Everything in 1 column or Unnamed)
            # Conditions:
            # A. Only 1 column (and file > 10 bytes)
            # B. >50% columns start with "Unnamed"
            
            bad_structure = False
            if len(df.columns) < 2 and df.shape[0] > 0:
                # Could be a single column file, but check if row 0 has separators?
                # Let's assume 1-col is suspicious for our context
                bad_structure = True
            
            unnamed = [c for c in df.columns if 'Unnamed' in str(c)]
            if len(unnamed) > 0.5 * len(df.columns):
                bad_structure = True
                
            if bad_structure:
                # Retry
                file_buffer.seek(0)
                df = pd.read_csv(file_buffer, sep=None, engine='python')
                
            return df
        except Exception as e:
            print(e)
            return None

    def test_semicolon(self):
        csv_content = "ID;Name;Value\n1;A;100\n2;B;200"
        f = io.StringIO(csv_content)
        df = self.smart_load(f)
        self.assertEqual(len(df.columns), 3)
        self.assertIn("ID", df.columns)

    def test_comma(self):
        csv_content = "ID,Name,Value\n1,A,100\n2,B,200"
        f = io.StringIO(csv_content)
        df = self.smart_load(f)
        self.assertEqual(len(df.columns), 3)
        self.assertIn("ID", df.columns)

if __name__ == '__main__':
    unittest.main()

import os
import sys

# чтобы `pytest tests/test_ids.py` находил ids.py из корня testing_system
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

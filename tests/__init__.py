"""Test package. Lets `python3 -m unittest tests` discover every test_*.py file in this folder."""
import os


def load_tests(loader, standard_tests, pattern):
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    return loader.discover(start_dir=here, pattern="test_*.py", top_level_dir=root)

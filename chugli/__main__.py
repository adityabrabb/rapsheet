"""Lets "python -m chugli" work without installing anything."""
import sys

from .cli import main

sys.exit(main())

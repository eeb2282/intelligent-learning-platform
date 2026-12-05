#!/usr/bin/env python3
import os
import sys
from pathlib import Path

VENDOR = Path(__file__).resolve().parent / ".vendor"  # optional: packages downloaded with pip --target
if VENDOR.is_dir():
    sys.path.insert(0, str(VENDOR))


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ilp_site.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()

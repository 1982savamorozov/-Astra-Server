#!/usr/bin/python3
import sys
sys.stdout.buffer.write(b"X" * 20000)
sys.stdout.buffer.flush()

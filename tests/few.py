"""Imported before anything else: numpy takes every core it finds, and two files of tests run at once wait for one another for ever. Whoever wants more says so outside."""
import os

for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'): os.environ.setdefault(name, '2')

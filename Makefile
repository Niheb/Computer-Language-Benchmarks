py ?= python3
.PHONY: all bench build measure verify jit scaling compiler goose-compare site report manifest test check

all: bench
bench: build measure verify jit scaling compiler manifest report site test

build:
	$(py) bench_pipeline.py --build
measure:
	$(py) bench_pipeline.py --measure
verify:
	$(py) bench_pipeline.py --verify
jit:
	$(py) bench_pipeline.py --jit
scaling:
	$(py) bench_pipeline.py --scaling
compiler:
	$(py) bench_pipeline.py --compiler
site:
	$(py) bench_pipeline.py --site
report:
	$(py) bench_pipeline.py --report
manifest:
	$(py) bench_pipeline.py --manifest
goose-compare:
	$(py) bench_pipeline.py --goose-compiler
test:
	$(py) -m unittest discover -s tests -v
check:
	$(py) -m unittest discover -s tests -v
	$(py) verify_all.py

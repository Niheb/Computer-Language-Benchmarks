py ?= python3
.PHONY: all bench build measure verify jit scaling compiler goose-compare site report manifest test check

all: bench
bench: build measure verify jit scaling compiler manifest report site test

build:
	$(py) scripts/bench_pipeline.py --build
measure:
	$(py) scripts/bench_pipeline.py --measure
verify:
	$(py) scripts/bench_pipeline.py --verify
jit:
	$(py) scripts/bench_pipeline.py --jit
scaling:
	$(py) scripts/bench_pipeline.py --scaling
compiler:
	$(py) scripts/bench_pipeline.py --compiler
site:
	$(py) scripts/bench_pipeline.py --site
report:
	$(py) scripts/bench_pipeline.py --report
manifest:
	$(py) scripts/bench_pipeline.py --manifest
goose-compare:
	$(py) scripts/bench_pipeline.py --goose-compiler
test:
	$(py) -m unittest discover -s tests -v
check:
	$(py) -m unittest discover -s tests -v
	$(py) scripts/verify_all.py

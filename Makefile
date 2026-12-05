.PHONY: all clean check test

all:
	latexmk -xelatex -interaction=nonstopmode main.tex

clean:
	latexmk -C

check:
	python3 tools/verify_guideline.py

test:
	python3 -m unittest discover -s tests -v

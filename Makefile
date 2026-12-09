.PHONY: conformance
conformance:
	pip install -r conformance/requirements.txt
	python -m unittest discover -s conformance/tests -t .
	python -m conformance

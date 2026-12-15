# Install the pinned packages first; this target installs nothing (see README.md section 6):
#   pip install -r conformance/requirements.txt
.PHONY: conformance
conformance:
	python -m unittest discover -s conformance/tests -t .
	python -m conformance

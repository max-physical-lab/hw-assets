.PHONY: cad
cad:
	mkdir -p out
	cd ../../../parts && env -u VIRTUAL_ENV uv run python ../design/reference-models/mini-4r7/chips.py
	khana run export.py
	khana check assembly.py --out out

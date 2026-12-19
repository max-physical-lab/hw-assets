.PHONY: cad
cad:
	mkdir -p out
	cp "$$(cd ../../../parts && env -u VIRTUAL_ENV uv run hwparts resolve 'part:resistor?package=0805')" out/chip.step
	khana run export.py
	khana check assembly.py --out out

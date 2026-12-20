.PHONY: cad
cad:
	mkdir -p out
	cp "$$(cd ../../../parts && env -u VIRTUAL_ENV uv run hwparts resolve 'part:resistor?package=0805')" out/resistor.step
	cp ../../../library/electronics/to-252-2.step out/dpak.step
	echo '3eb4c99603a4fe837c2fe9308bc174769ded87a785a0df48d2dc441432ee8b4c  out/dpak.step' | shasum -a 256 -c -
	khana run export.py
	khana check assembly.py --out out

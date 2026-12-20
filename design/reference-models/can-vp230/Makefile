.PHONY: cad
cad:
	mkdir -p out
	cp "$$(cd ../../../parts && env -u VIRTUAL_ENV uv run hwparts resolve 'part:resistor?package=0805')" out/resistor.step
	test -f out/so.step || cp ../../../library/electronics/soic-8-3.9x4.9-p1.27.step out/so.step
	test -f out/yellow.step || cp ../../../library/electronics/header-1x2.step out/yellow.step
	echo '07f46cff378d30e6c27dfd5a03092c795323f86d91c71fc7e743f4f418dc553a  out/so.step' | shasum -a 256 -c -
	echo 'ea4d0799007ebdd3945072bf255d673d2fe87eb05fda85fd8d7993ad9397da41  out/yellow.step' | shasum -a 256 -c -
	khana run export.py
	khana check assembly.py --out out

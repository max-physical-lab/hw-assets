.PHONY: cad
cad:
	mkdir -p out
	cp "$$(cd ../../../parts && env -u VIRTUAL_ENV uv run hwparts resolve 'part:resistor?package=0603')" out/resistor.step
	cp "$$(cd ../../../parts && env -u VIRTUAL_ENV uv run hwparts resolve 'part:capacitor?package=0603')" out/capacitor.step
	test -f out/header-1x10.step || cp ../../../library/electronics/header-1x10.step out/header-1x10.step
	echo 'a2f7a9c513c3be0cbd5de8cdd22fdbf1c2e3510c72d682fd089d252fe71b9dc7  out/header-1x10.step' | shasum -a 256 -c -
	khana run export.py
	khana check assembly.py --out out

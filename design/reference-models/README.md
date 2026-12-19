# Reference model sources

Editable generators, checks and previews for the catalogued board and enclosure live here. The STEP files are stored in the asset library and are discoverable through `hwparts find`.

- `pcb-66x41/` generates `library:stm32g474-board-66x41-approx` and `library:stm32g474-board-66x41-bare-approx`. Original history is at https://github.com/max-physical-lab/pcb-66x41, commit `aef6f4d482ae8aafa1de9a620f82bdff345780e2`.
- `limyee-q10/` generates `library:limyee-q10-enclosure-approx`. Original history is at https://github.com/max-physical-lab/limyee-q10, commit `21e086974198f6f1d1269240c8a4f2e180832dca`.
- [dc-dc-70x39](dc-dc-70x39/) generates `library:dc-dc-70x39-approx` and `library:dc-dc-70x39-open-approx`. The closed envelope is 70 × 39 × 30 mm. Both versions share the bottom centre datum. The board revision and mounting pattern are unverified.

See each model's README and catalog entry for estimated dimensions and unconfirmed identification. Run the export command in the model folder to regenerate. Generated files stay local until explicitly updated in the catalog.

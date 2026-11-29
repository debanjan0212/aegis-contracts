# The same commands run on a laptop and in CI.
.PHONY: install lint test schemas lock check

install:  ## everything the checks need, by exact version and checksum
	pip install --require-hashes -r requirements.lock
	pip install --no-deps --no-build-isolation -e .

lint:
	ruff check .
	ruff format --check .
	@test "$$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)" = "$$(sed -n 's/.*"version": "\(.*\)".*/\1/p' package.json)" \
		|| { echo "pyproject.toml and package.json name different versions"; exit 1; }

test:
	pytest -q

schemas:  ## rewrite schemas/ and ts/ from messages.py. The TypeScript half needs Node.js and `npm ci` first
	python -m aegis_contracts.schema > schemas/aegis-contracts.schema.json
	npx --no-install json2ts --input schemas/aegis-contracts.schema.json --output ts/index.d.ts \
		--unreachableDefinitions --no-additionalProperties \
		--bannerComment "/* Generated from aegis_contracts/messages.py by make schemas. Do not edit by hand. */"

lock:  ## after changing dependencies in pyproject.toml (needs uv)
	uv pip compile pyproject.toml --extra identity --extra dev --universal --generate-hashes --python-version 3.11 -o requirements.lock

check: lint test

FAMILY ?= ..

.PHONY: install uninstall test test-family test-callers explore-example publish-site
install:
	@python3 install.py

uninstall:
	@python3 install.py --uninstall

# Offline suite with simulated providers.
test:
	@python3 -m unittest discover -s tests -v

# Also run the handoff through real Shogun, Niten and Kagami clones next to this one.
test-family:
	@SHINOBI_TEST_SHOGUN="$(abspath $(FAMILY))/shogun/.claude/skills/shogun/shogun.py" \
	SHINOBI_TEST_NITEN="$(abspath $(FAMILY))/niten/skills/niten/scripts/niten.py" \
	SHINOBI_TEST_KAGAMI="$(abspath $(FAMILY))/kagami" \
	python3 -m unittest discover -s tests -v

# Test Kurama with this checkout as Shinobi.
test-callers:
	@set -eu; family=$$(mktemp -d); trap 'rm -rf "$$family"' EXIT; \
	for name in shogun niten kagami kurama; do ln -s "$(abspath $(FAMILY))/$$name" "$$family/$$name"; done; \
	ln -s "$(CURDIR)" "$$family/shinobi"; \
	(cd "$$family/kurama" && TEST_FAMILY="$$family" python3 -m unittest discover -s tests)

# The code path view of the invented run log, in a new temporary Git repository. ARGS="outline retro_command" prints text.
explore-example:
	@set -eu; repo=$$(mktemp -d)/retro; cp -R tests/fixtures/retro "$$repo"; \
	git -C "$$repo" init -q; git -C "$$repo" add -A; \
	git -C "$$repo" -c user.name=example -c user.email=example@example.invalid commit -qm example; \
	echo "The example repository is $$repo." >&2; \
	python3 skills/shinobi/scripts/explore.py --repo "$$repo" $${ARGS:-serve}

# Publish just the committed static files; concurrent updates fail a normal fast-forward push.
publish-site:
	@set -eu; \
	tree=$$(git rev-parse HEAD:site); \
	if git fetch --quiet origin refs/heads/gh-pages 2>/dev/null; then \
	  parent=$$(git rev-parse FETCH_HEAD); \
	  if test "$$tree" = "$$(git rev-parse "$$parent^{tree}")"; then echo "Site is already published."; exit 0; fi; \
	  commit=$$(git commit-tree "$$tree" -p "$$parent" -m "Publish field guide from $$(git rev-parse --short HEAD)"); \
	else \
	  commit=$$(git commit-tree "$$tree" -m "Publish field guide from $$(git rev-parse --short HEAD)"); \
	fi; \
	git push origin "$$commit:refs/heads/gh-pages"

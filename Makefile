# Managed by shr-foundation. Change the source there: the next sync overwrites local edits.
# Repository-specific targets go in Makefile.local, included at the end.

# ---- base ------------------------------------------------------------------
SHELL := /usr/bin/env bash
.DEFAULT_GOAL := help

.PHONY: help
help: ## List the targets
	@grep -hE '^[a-zA-Z0-9_.-]+:.*## ' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*## "}; {printf "  %-24s %s\n", $$1, $$2}'

.PHONY: setup
setup:: ## Install the git hooks and the tools pinned in .tool-versions
	@command -v pre-commit >/dev/null || { echo "install pre-commit first (pipx install pre-commit)"; exit 1; }
	pre-commit install
	@if command -v mise >/dev/null && [ -f .tool-versions ]; then mise install; fi

.PHONY: lint
lint:: ## Run every pre-commit hook on every file
	pre-commit run --all-files

.PHONY: links
links: ## Check the relative Markdown links
	python3 scripts/check-links.py

.PHONY: test
test:: ## Run the tests of every stack (stacks add their own)
	@true

.PHONY: build
build:: ## Build every stack (stacks add their own)
	@true

.PHONY: check
check:: lint links test ## Everything the pull request checks run

# ---- golang ----------------------------------------------------------------
# Pinned so that a check gives the same answer on every run; bump it with the Go toolchain.
GOVULNCHECK_VERSION ?= v1.11.0

.PHONY: go-download go-fmt go-vet go-lint go-dupl go-test go-integration go-build go-vuln
setup:: go-download

go-download: ## Go: download the modules
	go mod download

go-fmt: ## Go: formatting check (also a pre-commit hook)
	@out=$$(gofmt -l .); if [ -n "$$out" ]; then echo "$$out"; exit 1; fi

go-vet: ## Go: go vet
	go vet ./...

go-lint: ## Go: golangci-lint, gosec included (also a pre-commit hook)
	golangci-lint run ./...

go-dupl: ## Go: duplicated code, tests included (also a pre-commit hook)
	golangci-lint run --enable-only dupl ./...

go-test: ## Go: unit tests with the race detector
	go test -race ./...

go-integration: ## Go: integration tests (build tag integration)
	go test -race -tags integration ./...

go-build: ## Go: build every package
	go build ./...

go-vuln: ## Go: known vulnerabilities reachable from the code
	go run golang.org/x/vuln/cmd/govulncheck@$(GOVULNCHECK_VERSION) ./...

test:: go-test go-integration
build:: go-build

# ---- terraform-provider ----------------------------------------------------
.PHONY: tfp-acc tfp-docs tfp-release-check
tfp-acc: ## Terraform provider: acceptance tests through OpenTofu (TF_ACC)
	TF_ACC=1 TF_ACC_TERRAFORM_PATH="$$(command -v tofu)" TF_ACC_PROVIDER_NAMESPACE=ferreira-labs \
	  go test ./... -run '^TestAcc' -count=1 -timeout 30m

tfp-docs: ## Terraform provider: regenerate docs/ from the schema and examples/ (tfplugindocs)
	go run github.com/hashicorp/terraform-plugin-docs/cmd/tfplugindocs@latest generate --provider-name "$$(basename $$(go list -m) | sed 's/^terraform-provider-//')"

tfp-release-check: ## Terraform provider: build a goreleaser snapshot for this platform (no publish, no signing)
	goreleaser build --snapshot --clean --single-target

test:: tfp-acc

-include Makefile.local

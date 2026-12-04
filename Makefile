.PHONY: help check

help:
	@printf '%s\n' \
	  'make check  Run local IAM migration checks'

check:
	@./scripts/check.sh

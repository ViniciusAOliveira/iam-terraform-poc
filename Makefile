.PHONY: help check legacy-demo legacy-show legacy-clean

help:
	@printf '%s\n' \
	  'make check        Validate the starter project' \
	  'make legacy-demo  Generate local synthetic IAM state' \
	  'make legacy-show  Display local synthetic IAM state' \
	  'make legacy-clean Remove local synthetic IAM state'

check:
	@./scripts/check.sh

legacy-demo:
	@./legacy/bash/manage_iam.sh apply

legacy-show:
	@./legacy/bash/manage_iam.sh show

legacy-clean:
	@./legacy/bash/manage_iam.sh destroy

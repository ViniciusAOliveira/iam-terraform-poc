# GitOps lab

This workspace is the hands-on Argo CD path. It deliberately separates the application source from Argo CD control-plane configuration:

- `apps/demo/base`: shared Kubernetes resources.
- `apps/demo/overlays/*`: Kustomize environment variations.
- `argocd/projects`: restricted AppProject template.
- `argocd/applications`: Argo CD Application template.

## Before starting

- Complete decision D-007 (who bootstraps Argo CD) and D-004 (local or cloud execution).
- Use a disposable Kubernetes cluster and a Git remote containing this repository. Do not use production credentials or clusters for the exercises.
- Install and pin the Kubernetes, Kustomize, and Argo CD CLI/server versions according to your selected lab platform. Review the upstream install instructions before installing anything.
- Run `make check` (or `bash scripts/check.sh`) to render both overlays before creating an Argo CD Application.

## First reconciliation exercise

1. Install Argo CD in the selected lab cluster and confirm its API components are healthy. Keep the server private; use port-forwarding for a local exercise rather than exposing it publicly.
2. Copy the two `.yaml.template` files to temporary `.yaml` files outside the repository. Set the same repository URL and destination server in both, and set a reviewed branch, tag, or commit in the Application.
3. Inspect the AppProject restrictions. The project is limited to one source, one destination namespace, and the Namespace, Deployment, and Service resource kinds used by this demo. Create the namespace only through this project.
4. Apply the AppProject first, then the Application, to the Argo CD namespace. Review the rendered diff and sync manually.
5. Confirm the Application reports `Synced` and `Healthy`; inspect the Deployment, Service, labels, probes, and Pod Security Admission enforcement in `demo-environment-a`.
6. Make a harmless change to the app in Git. Observe the OutOfSync diff, then sync it. For a drift exercise, change a managed field with `kubectl` and observe that it is reported; do not enable self-heal until you understand its effect.
7. Repeat with `environment-b` only after you can explain the promotion and isolation policy.

Never commit filled-in templates, credentials, cluster tokens, or generated manifests containing secrets. These files are learning examples, not a production-ready platform bootstrap. See `docs/03-learning-path.md` for the enterprise operations exercises and their acceptance criteria.

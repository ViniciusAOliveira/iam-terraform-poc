# GitOps lab

This workspace is the hands-on Argo CD path. It deliberately separates the application source from Argo CD control-plane configuration:

- `apps/demo/base`: shared Kubernetes resources.
- `apps/demo/overlays/*`: Kustomize environment variations.
- `argocd/projects`: restricted AppProject template.
- `argocd/applications`: Argo CD Application template.

## Before starting

- D-004 is decided: run locally first, then add a CSP after provider selection and approval.
- D-007 and D-009 are decided for this phase: manually bootstrap Argo CD in Minikube. This does not select a production bootstrap model.
- Use a disposable Minikube cluster and a Git remote containing this repository. Do not use production credentials or clusters for the exercises.
- Confirm `kubectl config current-context` is `minikube` and `kubectl get nodes` reports `Ready` before installing Argo CD. Do not install into an unhealthy cluster.
- The lab bootstrap below pins Argo CD `v3.6.3`; review the [official release](https://github.com/argoproj/argo-cd/releases/tag/v3.6.3) before installing.
- Run `make check` (or `bash scripts/check.sh`) to render both overlays before creating an Argo CD Application.

## Local bootstrap

Run these commands from the repository root in WSL. The Argo CD server is installed only in the local Minikube cluster and is accessed with a temporary port-forward; do not expose it publicly.

```bash
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply --server-side --force-conflicts -n argocd \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.3/manifests/install.yaml
kubectl rollout status deployment/argocd-server -n argocd --timeout=5m
kubectl wait --for=condition=Ready pods --all -n argocd --timeout=5m
```

In a second WSL terminal, start the port-forward and keep it running:

```bash
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

Open `https://localhost:8080`. Retrieve the initial admin password only in your terminal; never commit it or paste it into Git:

```bash
kubectl -n argocd get secret argocd-initial-admin-secret \
  -o jsonpath='{.data.password}' | base64 -d; echo
```

## First reconciliation exercise

1. In the repository root, render both overlays using `make check`.
2. Fill the templates in temporary files and apply the Project before the Application:

   ```bash
   workdir="$(mktemp -d)"
   trap 'rm -rf "$workdir"' EXIT
   repo_url="$(git remote get-url origin)"
   revision="$(git rev-parse --abbrev-ref HEAD)"
   destination_server="https://kubernetes.default.svc"

   sed \
     -e "s|REPLACE_WITH_REPOSITORY_URL|${repo_url}|g" \
     -e "s|REPLACE_WITH_DESTINATION_SERVER|${destination_server}|g" \
     gitops/argocd/projects/demo-environment-a.yaml.template \
     > "$workdir/project.yaml"
   sed \
     -e "s|REPLACE_WITH_REPOSITORY_URL|${repo_url}|g" \
     -e "s|REPLACE_WITH_REVISION|${revision}|g" \
     -e "s|REPLACE_WITH_DESTINATION_SERVER|${destination_server}|g" \
     gitops/argocd/applications/demo-environment-a.yaml.template \
     > "$workdir/application.yaml"

   kubectl apply -f "$workdir/project.yaml"
   kubectl apply -f "$workdir/application.yaml"
   ```

3. Inspect the AppProject restrictions. It is limited to one source, one destination namespace, and the Namespace, Deployment, and Service resource kinds used by this demo.
4. In the Argo CD UI, manually sync `demo-environment-a`. Confirm it reports `Synced` and `Healthy`; inspect the Deployment, Service, labels, probes, and Pod Security Admission enforcement.
5. Make a harmless change to the app in Git. Observe the OutOfSync diff, then sync it. For a drift exercise, change a managed field with `kubectl` and observe that it is reported; do not enable self-heal until you understand its effect.
6. Repeat with `environment-b` only after you can explain the promotion and isolation policy.

## Troubleshooting image pulls in Minikube

If a pod is stuck in `ImagePullBackOff`, inspect its events and the node state:

```bash
kubectl get pods -A -o wide
kubectl get events -A --sort-by=.lastTimestamp
kubectl get nodes
```

In WSL, Minikube's container runtime may not trust an enterprise TLS-inspection CA even when Docker can reach the registry. Never disable TLS verification. If the registry pull succeeds through Docker, load that exact image into Minikube:

```bash
image="quay.io/argoproj/argocd:v3.6.3"
docker pull "$image"
minikube image load "$image"
```

Use the image reference reported by the pod event, then wait for the pod to retry and become Ready. If Docker cannot fetch the image either, stop and resolve approved registry/proxy trust rather than bypassing certificate checks.

Never commit filled-in templates, credentials, cluster tokens, or generated manifests containing secrets. These files are learning examples, not a production-ready platform bootstrap. See `docs/03-learning-path.md` for the enterprise operations exercises and their acceptance criteria.

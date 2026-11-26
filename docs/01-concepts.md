# Core concepts and ownership boundary

## The central rule

**Terraform provisions platform and IAM resources. Argo CD reconciles Kubernetes application resources from Git.**

## Terraform owns

- Cloud IAM users and groups when appropriate for the chosen scenario.
- Cloud roles, policies, and role assignments.
- EKS/AKS clusters and supporting cloud infrastructure once real-cloud work is approved.
- Cloud-to-Kubernetes workload identity foundations.
- Installation or bootstrapping of Argo CD if the chosen architecture assigns that responsibility to Terraform.
- State, plans, imports, drift detection, and controlled apply operations.

## Argo CD owns

- Kubernetes Deployments, Services, ConfigMaps, namespaces, and application-scoped RBAC when approved.
- Environment-specific Kubernetes configuration stored in Git.
- Continuous comparison of Git desired state with cluster live state.
- Synchronization, health reporting, drift visibility, and rollback through Git history.

## Important boundary cases

| Resource | Default owner | Reason |
|---|---|---|
| Cloud IAM policy | Terraform | It is a cloud control-plane resource. |
| Cloud service account / managed identity | Terraform | It participates in cloud IAM and lifecycle. |
| Kubernetes ServiceAccount | Argo CD | It is a Kubernetes object, unless bootstrapping requires another owner. |
| Workload identity binding | Split, documented boundary | Cloud-side binding is Terraform; Kubernetes-side annotation/object is GitOps. |
| Argo CD installation | Decision required | Terraform/Helm bootstrap or manual/local installation are both possible for a POC. |
| Application manifests | Argo CD | They belong to GitOps reconciliation. |

## CI/CD versus GitOps

CI validates and packages changes. For Terraform, CI may produce a plan and a protected apply. For applications, CI validates/tests manifests or builds images; a Git change then drives Argo CD. A pipeline should not routinely run `kubectl apply` against objects owned by Argo CD.

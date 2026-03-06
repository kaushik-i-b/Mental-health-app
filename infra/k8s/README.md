# k3s Deployment Layout

This directory maps to the 3-node target architecture:

- Node A (`node-role.kubernetes.io/api=true`): API + auth + policy engine (`api.yaml`)
- Node B (`node-role.kubernetes.io/inference=true`): LLM/STT/TTS runtime (`inference.yaml`)
- Node C (`node-role.kubernetes.io/data=true`): PostgreSQL, Redis, Qdrant (`data.yaml`)

Apply manifests:

```bash
kubectl apply -f infra/k8s/namespace.yaml
kubectl apply -f infra/k8s/data.yaml
kubectl apply -f infra/k8s/inference.yaml
kubectl apply -f infra/k8s/api.yaml
kubectl apply -f infra/k8s/network-policy.yaml
```

Create required secrets before deploying API and DB workloads.

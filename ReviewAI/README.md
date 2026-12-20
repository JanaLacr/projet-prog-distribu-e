
# ReviewAI – Customer Intelligence Platform

## 1. Présentation du projet

ReviewAI est une application distribuée d'analyse intelligente des avis clients, réalisée dans le cadre du Master MLSD et du cours de programmation distribuée.

L'objectif est de permettre aux entreprises d'analyser automatiquement les commentaires de leurs clients grâce au Machine Learning, de visualiser leur satisfaction et de générer des alertes lorsqu'un avis négatif est détecté.

## 2. Fonctionnalités

- Ajout et consultation des avis clients.
- Classification automatique des sentiments : positif, négatif ou neutre.
- Affichage du score de confiance du modèle.
- Tableau de bord interactif avec React.
- Génération automatique de notifications pour les avis négatifs.
- Stockage persistant des avis et des notifications.
- Communications synchrones REST et gRPC.
- Architecture événementielle avec Redis Streams.
- Sécurisation des communications avec Istio et HTTPS.

## 3. Architecture

```mermaid
flowchart TD
    U[Navigateur] -->|HTTPS| G[Gateway Traefik]
    G --> F[Frontend React / Nginx]
    G -->|REST| R[Review Service]
    G -->|REST| N[Notification Service]
    R -->|gRPC + mTLS| S[Sentiment Service / ML]
    R -->|Avis et Outbox| P[(PostgreSQL)]
    R -->|Publication événement| E[(Redis Streams)]
    E -->|Consommation événement| N
    N -->|Stockage notifications| E
```

### Microservices

| Service | Responsabilité | Communication |
|---|---|---|
| Review Service | Gestion et stockage des avis | REST, gRPC, Redis |
| Sentiment Service | Analyse des sentiments par Machine Learning | gRPC |
| Notification Service | Génération des alertes pour les avis négatifs | Redis Streams, REST |

Le Review Service utilise le pattern Transactional Outbox pour enregistrer l'avis et l'événement associé dans PostgreSQL avant de publier cet événement dans Redis Streams.

## 4. Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python 3.12 | Développement backend |
| FastAPI | API REST |
| gRPC / Protocol Buffers | Communication interservices |
| Scikit-learn 1.10.0 | Machine Learning |
| React et Vite | Frontend |
| Nginx | Serveur frontend |
| Docker | Conteneurisation |
| Kubernetes | Orchestration |
| Helm | Installation des composants |
| Traefik 3.8.1 | API Gateway / Ingress |
| PostgreSQL 16 | Base de données |
| Redis 7.4 | Architecture événementielle |
| Istio 1.32.2 | Service Mesh et sécurité |
| GitHub | Gestion du code source |

## 5. Modèle de Machine Learning

Le modèle repose sur une vectorisation TF-IDF et une régression logistique pour classifier les avis clients en trois catégories.

- Positif
- Négatif
- Neutre

Le dataset d'entraînement initial contient 200 000 avis. Un échantillon équilibré de 15 000 avis, soit 5 000 par classe, a été utilisé pour l'entraînement.

L'évaluation a été réalisée sur un jeu de test de 5 000 avis.

### Résultats

| Métrique | Valeur |
|---|---:|
| Accuracy | 69,58 % |
| F1-score macro | 0,6687 |
| F1-score négatif | 0,75 |
| F1-score neutre | 0,46 |
| F1-score positif | 0,79 |

La classe neutre est la plus difficile à classifier. Cette limite constitue une piste d'amélioration du modèle.

Le modèle préentraîné `model.joblib` est fourni dans le projet. Il n'est donc pas nécessaire de relancer l'entraînement pour utiliser l'application.

Pour réentraîner le modèle, placer les fichiers d'origine `train.jsonl` et `test.jsonl` dans le dossier `data/`, installer les dépendances Python et exécuter :

```powershell
python services/sentiment-service/train.py
```

Les datasets ne sont pas inclus dans le dépôt.

## 6. Structure du projet

```text
ReviewAI/
├── services/
│   ├── review-service/
│   ├── sentiment-service/
│   └── notification-service/
├── kubernetes/
├── frontend/
├── proto/
├── tests/
├── .gitignore
└── README.md
```

## 7. Images Docker Hub

Les quatre images applicatives sont disponibles pour les architectures Linux AMD64 et ARM64.

| Image | Version |
|---|---|
| janalacrr/review-service | 1.4 |
| janalacrr/sentiment-service | 1.1 |
| janalacrr/notification-service | 1.1 |
| janalacrr/reviewai-frontend | 1.2 |

## 8. Installation et déploiement

### Prérequis

- Git
- Docker Desktop ou cluster Kubernetes compatible
- kubectl
- Helm
- OpenSSL
- PowerShell pour les commandes ci-dessous

L'environnement de développement utilisé est Windows ARM64 avec Docker Desktop Kubernetes.

Vérifier que le cluster local fonctionne :

```powershell
kubectl config current-context
kubectl get nodes
kubectl get storageclass
```

Le cluster doit disposer d'une StorageClass par défaut pour les volumes persistants.

### Cloner le projet

```powershell
git clone https://github.com/JanaLacr/projet-prog-distribu-e.git
cd projet-prog-distribu-e/ReviewAI
```

Les étapes suivantes sont prévues pour une première installation sur un cluster local. Ne pas recréer les Secrets d'une installation existante sans tenir compte des données persistantes.

### Installer Traefik

```powershell
helm repo add traefik https://traefik.github.io/charts
helm repo update
helm upgrade --install traefik traefik/traefik --version 43.2.0 -n traefik --create-namespace --set service.spec.type=ClusterIP --set providers.kubernetesIngress.enabled=true --wait
```

### Installer Istio

```powershell
helm repo add istio https://blob.istio.io/istio-release/charts
helm repo update
helm upgrade --install istio-base istio/base --version 1.32.2 -n istio-system --create-namespace --set defaultRevision=default
helm upgrade --install istiod istio/istiod --version 1.32.2 -n istio-system --set global.hub=docker.io/istio --wait --timeout 5m
```

### Créer le Secret PostgreSQL

```powershell
$DB_PASSWORD = [guid]::NewGuid().ToString("N")
kubectl create secret generic postgres-secret -n default --from-literal=POSTGRES_DB=reviewai --from-literal=POSTGRES_USER=reviewai --from-literal="POSTGRES_PASSWORD=$DB_PASSWORD"
```

Le mot de passe n'est pas stocké dans le dépôt GitHub.

### Générer le certificat TLS local

Sous Windows avec OpenSSL fourni par Git :

```powershell
$openssl = "C:\Program Files\Git\usr\bin\openssl.exe"
$tlsDir = Join-Path $env:LOCALAPPDATA "ReviewAI\tls"
New-Item -ItemType Directory -Force -Path $tlsDir
```

Adapter le chemin d'OpenSSL si nécessaire.

```powershell
& $openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 30 -keyout "$tlsDir\tls.key" -out "$tlsDir\tls.crt" -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"
kubectl create secret tls reviewai-tls -n default --cert="$tlsDir\tls.crt" --key="$tlsDir\tls.key"
```

### Déployer les comptes de service et RBAC

```powershell
kubectl apply -n default -f kubernetes/service-accounts.yaml
kubectl apply -n default -f kubernetes/rbac.yaml
```

### Déployer PostgreSQL et Redis

```powershell
kubectl apply -n default -f kubernetes/postgres-pvc.yaml
kubectl apply -n default -f kubernetes/postgres-deployment.yaml
kubectl apply -n default -f kubernetes/postgres-service.yaml

kubectl apply -n default -f kubernetes/redis-pvc.yaml
kubectl apply -n default -f kubernetes/redis-deployment.yaml
kubectl apply -n default -f kubernetes/redis-service.yaml
```

```powershell
kubectl rollout status deployment/postgres -n default --timeout=300s
kubectl rollout status deployment/redis -n default --timeout=300s
```

### Déployer les microservices et le frontend

```powershell
kubectl apply -n default -f kubernetes/
```

Cette commande applique également les configurations Ingress, Service Mesh et mTLS.

### Vérifier le déploiement

```powershell
kubectl get pods -n default
kubectl get deployments -n default
kubectl get services -n default
kubectl get pvc -n default
kubectl get ingress -n default
```

Les six pods applicatifs doivent être opérationnels. Les pods Review Service et Sentiment Service comportent deux conteneurs en raison de l'injection du proxy Istio.

## 9. Accéder à l'application

```powershell
kubectl port-forward -n traefik service/traefik 8443:443
```

Conserver ce terminal ouvert.

Ouvrir dans le navigateur :

https://localhost:8443/

Le certificat étant autosigné, le navigateur peut afficher un avertissement de confiance.

Pour vérifier le certificat et la réponse HTTPS :

```powershell
curl.exe --cacert "$tlsDir\tls.crt" -I https://localhost:8443/
```

## 10. Tests de fonctionnement

### PostgreSQL

```powershell
kubectl exec deployment/postgres -- psql -U reviewai -d reviewai -c "SELECT COUNT(*) FROM reviews;"
```

### Redis

```powershell
kubectl exec deployment/redis -- redis-cli ping
kubectl exec deployment/redis -- redis-cli XRANGE reviewai:events - +
```

### gRPC

```powershell
kubectl exec deployment/review-service -c review-service -- python -c "import grpc, sentiment_pb2, sentiment_pb2_grpc; channel = grpc.insecure_channel('sentiment-service:50051'); stub = sentiment_pb2_grpc.SentimentServiceStub(channel); print(stub.AnalyzeSentiment(sentiment_pb2.SentimentRequest(text='Excellent produit, je recommande vivement !'), timeout=10))"
```

Résultat attendu : sentiment positif.

### Notifications

```powershell
kubectl logs deployment/notification-service | Select-String "Evenement recu|ALERTE"
```

## 11. Sécurité

Les mécanismes suivants ont été mis en place :

- ServiceAccounts dédiés aux composants.
- RBAC avec une politique d'observation en lecture seule.
- Désactivation du montage automatique des tokens Kubernetes pour les applications.
- Exécution des conteneurs avec des utilisateurs non-root.
- Désactivation de l'élévation des privilèges et réduction des capacités Linux.
- Stockage des identifiants PostgreSQL dans un Secret Kubernetes.
- Chiffrement mTLS entre Review Service et Sentiment Service.
- Autorisation Istio basée sur l'identité du ServiceAccount.
- Accès HTTPS via Traefik.

### Vérification d'Istio

```powershell
kubectl get peerauthentication,authorizationpolicy -n default
```

### Vérification du chiffrement mTLS

Après un appel gRPC autorisé :

```powershell
kubectl exec deployment/sentiment-service -c istio-proxy -- pilot-agent request GET stats/prometheus | Select-String 'connection_security_policy="mutual_tls"' | Select-String 'source_workload="review-service"'
```

### Test d'accès non autorisé

```powershell
kubectl apply -f tests/istio-auth-test.yaml
kubectl wait --for=condition=Ready pod/reviewai-auth-test --timeout=180s
```

```powershell
kubectl exec reviewai-auth-test -c test-client -- python -c "import grpc, sentiment_pb2, sentiment_pb2_grpc; channel = grpc.insecure_channel('sentiment-service:50051'); stub = sentiment_pb2_grpc.SentimentServiceStub(channel); print(stub.AnalyzeSentiment(sentiment_pb2.SentimentRequest(text='Excellent produit'), timeout=10))"
```

Résultat attendu : `PERMISSION_DENIED` avec le message `RBAC: access denied`.

```powershell
kubectl delete pod reviewai-auth-test
```

## 12. Limites et perspectives

- Améliorer la classification des avis neutres.
- Étendre le chiffrement mTLS aux autres composants.
- Renforcer l'isolation réseau avec un CNI compatible NetworkPolicy.
- Utiliser un certificat reconnu pour un déploiement public.
- Renforcer l'authentification et la durabilité de Redis.
- Ajouter une surveillance centralisée avec Prometheus et Grafana.
- Envisager un déploiement cloud et une pipeline CI/CD.

Le projet est actuellement déployé et testé sur un cluster Kubernetes local. Il ne constitue pas encore une infrastructure de production entièrement sécurisée.

## 13. Conclusion

ReviewAI illustre l'intégration du Machine Learning dans une architecture distribuée associant des communications synchrones et asynchrones, la conteneurisation, l'orchestration Kubernetes, la persistance des données et la sécurisation des échanges.

## 14. Références techniques

- https://kubernetes.io/docs/
- https://docs.docker.com/
- https://istio.io/latest/docs/
- https://doc.traefik.io/traefik/
- https://redis.io/docs/
- https://scikit-learn.org/stable/

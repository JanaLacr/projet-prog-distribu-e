

# ReviewAI – Customer Intelligence Platform

**Projet réalisé par :**
- Jana Laouchir
- Assia Aouimeur

**Formation :** Master MLSD

**Matière :** Programmation distribuée

**Année universitaire :** 2026-2027

## 1. Présentation du projet

ReviewAI est une application distribuée d'analyse intelligente des avis clients, réalisée dans le cadre du Master MLSD et du cours de programmation distribuée.


L'objectif du projet est de permettre aux entreprises d'exploiter automatiquement les commentaires de leurs clients grâce au Machine Learning, de mesurer leur satisfaction et de générer des alertes lorsqu'un avis négatif est détecté.

L'application repose sur une architecture microservices combinant des communications synchrones et asynchrones, ainsi que plusieurs technologies de conteneurisation, d'orchestration et de sécurisation des échanges.

## 2. Fonctionnalités

- Ajout et consultation des avis clients.
- Analyse automatique des sentiments.
- Classification des avis en trois catégories : positif, négatif et neutre.
- Affichage du score de confiance du modèle.
- Tableau de bord interactif avec React.
- Visualisation de la répartition des sentiments.
- Génération automatique de notifications pour les avis négatifs.
- Stockage persistant des avis et des notifications.
- Communication interservices avec REST et gRPC.
- Traitement événementiel avec Redis Streams.
- Sécurisation des communications avec Istio, mTLS et HTTPS.

## 3. Architecture du projet

```mermaid
flowchart TD
    U[Navigateur utilisateur] -->|HTTPS| G[Gateway Traefik]
    G --> F[Frontend React / Nginx]
    G -->|REST| R[Review Service]
    G -->|REST| N[Notification Service]
    R -->|gRPC + mTLS| S[Sentiment Service / Machine Learning]
    R -->|Avis et Outbox| P[(PostgreSQL)]
    R -->|Publication événement| E[(Redis Streams)]
    E -->|Consommation événement| N
    N -->|Stockage notifications| E
```

### 3.1 Review Service

Le Review Service est le microservice principal de l'application.

Ses responsabilités sont :

- Recevoir les avis clients via une API REST.
- Envoyer les commentaires au Sentiment Service pour analyse.
- Enregistrer les résultats dans PostgreSQL.
- Publier des événements dans Redis Streams.
- Fournir les données nécessaires au tableau de bord.

### 3.2 Sentiment Service

Le Sentiment Service contient le modèle de Machine Learning.

Il reçoit les commentaires via gRPC et retourne :

- Le sentiment détecté.
- Le score de confiance associé à la prédiction.

### 3.3 Notification Service

Le Notification Service consomme les événements publiés dans Redis Streams.

Lorsqu'un avis négatif est détecté, il génère automatiquement une alerte destinée à attirer l'attention de l'entreprise.

### 3.4 Architecture événementielle

Le Review Service publie un événement `review.analyzed` lorsqu'un avis est analysé.

Le Notification Service récupère cet événement grâce à un groupe de consommateurs Redis Streams.

Le pattern Transactional Outbox permet d'enregistrer l'avis et l'événement associé dans une même transaction PostgreSQL avant la publication dans Redis. Ce mécanisme contribue à améliorer la fiabilité des échanges.

## 4. Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python 3.12 | Développement backend |
| FastAPI | Création des API REST |
| gRPC | Communication interservices |
| Protocol Buffers | Sérialisation des messages gRPC |
| Scikit-learn 1.10.0 | Machine Learning |
| Joblib | Sauvegarde du modèle |
| React | Interface utilisateur |
| Vite | Construction du frontend |
| Nginx | Serveur frontend |
| Docker | Conteneurisation |
| Docker Hub | Publication des images |
| Kubernetes | Orchestration des conteneurs |
| Helm | Installation des composants |
| Traefik 3.8.1 | API Gateway / Ingress |
| PostgreSQL 16 | Base de données relationnelle |
| Redis 7.4 | Architecture événementielle |
| Istio 1.32.2 | Service Mesh |
| OpenSSL | Génération du certificat TLS |
| Git et GitHub | Gestion du code source |

## 5. Machine Learning

### 5.1 Source des données

Le dataset utilisé est `SetFit/amazon_reviews_multi_fr`, issu du Multilingual Amazon Reviews Corpus (MARC).

Il contient des avis clients rédigés en français et associés à des notes issues de la plateforme Amazon.

Source du dataset :

https://huggingface.co/datasets/SetFit/amazon_reviews_multi_fr

Référence scientifique :

Keung, P., Lu, Y., Szarvas, G. et Smith, N. (2020). The Multilingual Amazon Reviews Corpus.

https://www.amazon.science/publications/the-multilingual-amazon-reviews-corpus

### 5.2 Préparation des données

Le jeu d'entraînement initial contient 200 000 avis.

Pour entraîner le modèle, un échantillon équilibré de 15 000 avis a été sélectionné :

| Classe | Nombre d'avis |
|---|---:|
| Positif | 5 000 |
| Négatif | 5 000 |
| Neutre | 5 000 |
| Total | 15 000 |

L'évaluation du modèle a été réalisée sur un jeu de test indépendant de 5 000 avis.

### 5.3 Méthode d'apprentissage

Le modèle repose sur :

- TF-IDF pour transformer les commentaires textuels en représentations numériques.
- Une régression logistique pour classifier les sentiments.
- Joblib pour sauvegarder le modèle entraîné et permettre sa réutilisation.

### 5.4 Résultats du modèle

| Métrique | Résultat |
|---|---:|
| Accuracy | 69,58 % |
| F1-score macro | 0,6687 |
| F1-score négatif | 0,75 |
| F1-score neutre | 0,46 |
| F1-score positif | 0,79 |

Matrice de confusion :

| Classe réelle / prédite | Négatif | Neutre | Positif |
|---|---:|---:|---:|
| Négatif | 1 436 | 475 | 89 |
| Neutre | 259 | 567 | 174 |
| Positif | 117 | 407 | 1 476 |

Le modèle obtient de meilleures performances sur les avis positifs et négatifs que sur les avis neutres. La classification de la classe neutre constitue donc une piste d'amélioration.

### 5.5 Exemples de prédictions

| Commentaire | Sentiment | Confiance |
|---|---|---:|
| Excellent produit, je recommande vivement ! | Positif | 98,52 % |
| Le produit est correct, sans plus. | Neutre | 70,38 % |
| Tres decu, mauvaise qualite, je ne recommande pas. | Négatif | 96,42 % |

Les scores de confiance correspondent aux prédictions individuelles et ne doivent pas être confondus avec l'accuracy globale du modèle.

### 5.6 Reproduire l'entraînement

Le modèle préentraîné `model.joblib` est déjà fourni dans le projet. Il n'est pas nécessaire de relancer l'entraînement pour utiliser ReviewAI.

Pour reproduire l'entraînement, créer le dossier de données :

```powershell
New-Item -ItemType Directory -Force data
```

Télécharger les fichiers d'origine :

```powershell
Invoke-WebRequest -Uri "https://huggingface.co/datasets/SetFit/amazon_reviews_multi_fr/resolve/main/train.jsonl" -OutFile "data/train.jsonl"

Invoke-WebRequest -Uri "https://huggingface.co/datasets/SetFit/amazon_reviews_multi_fr/resolve/main/test.jsonl" -OutFile "data/test.jsonl"
```

Installer les dépendances Python :

```powershell
python -m pip install -r services/sentiment-service/requirements.txt
```

Lancer l'entraînement :

```powershell
python services/sentiment-service/train.py
```

Le modèle sera sauvegardé dans :

```text
services/sentiment-service/model.joblib
```

Après un nouvel entraînement, il est nécessaire de reconstruire l'image Docker du Sentiment Service pour utiliser le nouveau modèle dans Kubernetes.

Les datasets originaux ne sont pas inclus dans le dépôt GitHub.

## 6. Structure du projet

```text
ReviewAI/
├── services/
│   ├── review-service/
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   ├── sentiment-service/
│   │   ├── main.py
│   │   ├── train.py
│   │   ├── model.joblib
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   └── notification-service/
│       ├── main.py
│       ├── requirements.txt
│       └── Dockerfile
├── kubernetes/
├── frontend/
├── proto/
├── tests/
├── .gitignore
└── README.md
```

## 7. Images Docker Hub

Les quatre images applicatives sont publiées sur Docker Hub.

Elles sont disponibles pour les deux architectures Linux AMD64 et ARM64, afin de faciliter leur utilisation sur différents ordinateurs.

| Image Docker | Version |
|---|---|
| janalacrr/review-service | 1.4 |
| janalacrr/sentiment-service | 1.1 |
| janalacrr/notification-service | 1.1 |
| janalacrr/reviewai-frontend | 1.2 |

## 8. Installation et déploiement

### 8.1 Prérequis

- Git.
- Docker Desktop ou un cluster Kubernetes compatible.
- kubectl.
- Helm.
- OpenSSL.
- PowerShell pour les commandes présentées.

Le projet a été développé et testé sur Windows ARM64 avec Docker Desktop Kubernetes.

Vérifier le contexte Kubernetes et l'état du cluster :

```powershell
kubectl config current-context
kubectl get nodes
kubectl get storageclass
```

Une StorageClass par défaut est nécessaire pour les volumes persistants PostgreSQL et Redis.

### 8.2 Cloner le projet

```powershell
git clone https://github.com/JanaLacr/projet-prog-distribu-e.git
cd projet-prog-distribu-e/ReviewAI
```

Les étapes suivantes sont prévues pour une première installation sur un cluster local. Sur un cluster déjà configuré, ne pas recréer les Secrets sans prendre en compte les données existantes.

### 8.3 Installer Traefik

```powershell
helm repo add traefik https://traefik.github.io/charts
helm repo update
helm upgrade --install traefik traefik/traefik --version 43.2.0 -n traefik --create-namespace --set service.spec.type=ClusterIP --set providers.kubernetesIngress.enabled=true --wait
```

### 8.4 Installer Istio

```powershell
helm repo add istio https://blob.istio.io/istio-release/charts
helm repo update
helm upgrade --install istio-base istio/base --version 1.32.2 -n istio-system --create-namespace --set defaultRevision=default
helm upgrade --install istiod istio/istiod --version 1.32.2 -n istio-system --set global.hub=docker.io/istio --wait --timeout 5m
```

### 8.5 Créer le Secret PostgreSQL

```powershell
$DB_PASSWORD = [guid]::NewGuid().ToString("N")

kubectl create secret generic postgres-secret -n default --from-literal=POSTGRES_DB=reviewai --from-literal=POSTGRES_USER=reviewai --from-literal="POSTGRES_PASSWORD=$DB_PASSWORD"
```

Les identifiants PostgreSQL sont stockés dans un Secret Kubernetes et ne sont pas publiés sur GitHub.

### 8.6 Générer le certificat TLS

Sous Windows, OpenSSL peut être utilisé depuis l'installation de Git. Adapter son chemin si nécessaire.

```powershell
$openssl = "C:\Program Files\Git\usr\bin\openssl.exe"
$tlsDir = Join-Path $env:LOCALAPPDATA "ReviewAI\tls"

New-Item -ItemType Directory -Force -Path $tlsDir
```

Générer le certificat autosigné :

```powershell
& $openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 30 -keyout "$tlsDir\tls.key" -out "$tlsDir\tls.crt" -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"
```

Créer le Secret TLS :

```powershell
kubectl create secret tls reviewai-tls -n default --cert="$tlsDir\tls.crt" --key="$tlsDir\tls.key"
```

### 8.7 Déployer les ServiceAccounts et RBAC

```powershell
kubectl apply -n default -f kubernetes/service-accounts.yaml
kubectl apply -n default -f kubernetes/rbac.yaml
```

### 8.8 Déployer PostgreSQL

```powershell
kubectl apply -n default -f kubernetes/postgres-pvc.yaml
kubectl apply -n default -f kubernetes/postgres-deployment.yaml
kubectl apply -n default -f kubernetes/postgres-service.yaml
```

### 8.9 Déployer Redis

```powershell
kubectl apply -n default -f kubernetes/redis-pvc.yaml
kubectl apply -n default -f kubernetes/redis-deployment.yaml
kubectl apply -n default -f kubernetes/redis-service.yaml
```

Attendre la disponibilité des bases :

```powershell
kubectl rollout status deployment/postgres -n default --timeout=300s
kubectl rollout status deployment/redis -n default --timeout=300s
```

### 8.10 Déployer l'ensemble de l'application

```powershell
kubectl apply -n default -f kubernetes/
```

Cette commande déploie les microservices, le frontend, les Services Kubernetes, l'Ingress et les politiques de sécurité.

### 8.11 Vérifier le déploiement

```powershell
kubectl get pods -n default
kubectl get deployments -n default
kubectl get services -n default
kubectl get pvc -n default
kubectl get ingress -n default
```

Les six pods applicatifs doivent être opérationnels.

Review Service et Sentiment Service disposent chacun de deux conteneurs : le conteneur applicatif et le proxy Istio.

## 9. Accéder à l'application

Exécuter :

```powershell
kubectl port-forward -n traefik service/traefik 8443:443
```

Conserver ce terminal ouvert.

L'interface ReviewAI est disponible à l'adresse :

https://localhost:8443/

Le certificat étant autosigné, le navigateur peut afficher un avertissement de confiance.

Pour vérifier la réponse HTTPS avec le certificat local :

```powershell
curl.exe --cacert "$tlsDir\tls.crt" -I https://localhost:8443/
```

## 10. Tests de fonctionnement

### 10.1 Test PostgreSQL

```powershell
kubectl exec deployment/postgres -- psql -U reviewai -d reviewai -c "SELECT COUNT(*) FROM reviews;"
```

### 10.2 Test Redis

```powershell
kubectl exec deployment/redis -- redis-cli ping
```

Résultat attendu :

```text
PONG
```

### 10.3 Vérifier les événements Redis

```powershell
kubectl exec deployment/redis -- redis-cli XRANGE reviewai:events - +
```

### 10.4 Tester la communication gRPC

```powershell
kubectl exec deployment/review-service -c review-service -- python -c "import grpc, sentiment_pb2, sentiment_pb2_grpc; channel = grpc.insecure_channel('sentiment-service:50051'); stub = sentiment_pb2_grpc.SentimentServiceStub(channel); print(stub.AnalyzeSentiment(sentiment_pb2.SentimentRequest(text='Excellent produit, je recommande vivement !'), timeout=10))"
```

Résultat attendu :

```text
sentiment: "positive"
confidence: 0.98518707424542729
```

### 10.5 Tester les notifications

Depuis le tableau de bord, ajouter un avis négatif.

Consulter les logs :

```powershell
kubectl logs deployment/notification-service | Select-String "Evenement recu|ALERTE"
```

Vérifier les notifications enregistrées :

```powershell
kubectl exec deployment/redis -- redis-cli HLEN reviewai:notifications
```

## 11. Sécurité du cluster

### 11.1 Mesures de sécurité

Les mécanismes suivants ont été mis en place :

- ServiceAccounts dédiés à chaque composant.
- RBAC avec une politique d'observation en lecture seule.
- Désactivation du montage automatique des tokens Kubernetes pour les applications.
- Exécution des conteneurs applicatifs avec des utilisateurs non-root.
- Désactivation de l'élévation des privilèges.
- Réduction des capacités Linux.
- Stockage des identifiants PostgreSQL dans un Secret Kubernetes.
- Chiffrement mTLS entre Review Service et Sentiment Service.
- Autorisation Istio basée sur l'identité du ServiceAccount.
- Accès HTTPS via Traefik.

### 11.2 Vérifier les politiques Istio

```powershell
kubectl get peerauthentication,authorizationpolicy -n default
```

### 11.3 Vérifier le chiffrement mTLS

Après un appel gRPC autorisé :

```powershell
kubectl exec deployment/sentiment-service -c istio-proxy -- pilot-agent request GET stats/prometheus | Select-String 'connection_security_policy="mutual_tls"' | Select-String 'source_workload="review-service"'
```

La présence de `connection_security_policy="mutual_tls"` dans les métriques du service destinataire confirme l'utilisation du chiffrement mTLS pour les communications observées.

### 11.4 Tester le blocage des accès non autorisés

Créer le pod temporaire de test :

```powershell
kubectl apply -f tests/istio-auth-test.yaml
kubectl wait --for=condition=Ready pod/reviewai-auth-test --timeout=180s
```

Tenter une communication gRPC depuis ce pod :

```powershell
kubectl exec reviewai-auth-test -c test-client -- python -c "import grpc, sentiment_pb2, sentiment_pb2_grpc; channel = grpc.insecure_channel('sentiment-service:50051'); stub = sentiment_pb2_grpc.SentimentServiceStub(channel); print(stub.AnalyzeSentiment(sentiment_pb2.SentimentRequest(text='Excellent produit'), timeout=10))"
```

Résultat attendu :

```text
StatusCode.PERMISSION_DENIED
RBAC: access denied
```

Supprimer le pod temporaire :

```powershell
kubectl delete pod reviewai-auth-test
```

Ce test démontre qu'une identité non autorisée ne peut pas accéder au Sentiment Service.

## 12. Persistance des données

PostgreSQL et Redis utilisent des PersistentVolumeClaims Kubernetes.

Cette configuration permet de conserver les données enregistrées sur les volumes malgré la recréation des pods.

La persistance PostgreSQL et la restauration des notifications Redis ont été vérifiées lors du développement du projet.

Redis utilise une persistance par instantanés RDB. Les écritures les plus récentes peuvent donc être perdues lors d'un arrêt brutal avant leur sauvegarde.

## 13. Limites et perspectives

Plusieurs améliorations peuvent être envisagées :

- Améliorer la classification des avis neutres.
- Comparer différents modèles de Machine Learning.
- Étendre le chiffrement mTLS aux autres composants.
- Renforcer l'isolation réseau avec un CNI compatible NetworkPolicy.
- Utiliser un certificat reconnu pour un déploiement public.
- Renforcer l'authentification et la durabilité de Redis.
- Ajouter Prometheus et Grafana pour la supervision.
- Mettre en place une pipeline CI/CD.
- Déployer l'application sur une infrastructure cloud.

L'application est actuellement déployée et testée sur un cluster local. Le chiffrement HTTPS s'arrête à Traefik et le mTLS est limité aux deux microservices intégrés au Service Mesh.

Le test de NetworkPolicy réalisé sur l'environnement Docker Desktop n'a pas démontré son application effective. ReviewAI ne constitue donc pas une infrastructure de production entièrement sécurisée.

## 14. Conclusion

ReviewAI combine le Machine Learning et les technologies de programmation distribuée afin de proposer une solution intelligente d'analyse des avis clients.

Le projet met en pratique les concepts de microservices, de communication REST et gRPC, d'architecture événementielle, de conteneurisation, d'orchestration Kubernetes, de persistance des données et de sécurisation des communications.

## 15. Références techniques

- Dataset : https://huggingface.co/datasets/SetFit/amazon_reviews_multi_fr
- Documentation Kubernetes : https://kubernetes.io/docs/
- Documentation Docker : https://docs.docker.com/
- Documentation Istio : https://istio.io/latest/docs/
- Documentation Traefik : https://doc.traefik.io/traefik/
- Documentation Redis : https://redis.io/docs/
- Documentation Scikit-learn : https://scikit-learn.org/stable/
- Documentation FastAPI : https://fastapi.tiangolo.com/
- Documentation gRPC : https://grpc.io/docs/

---

Projet réalisé dans le cadre du Master MLSD – Programmation distribuée – Année universitaire 2026-2027.

## Accès à la démonstration en ligne

Application : https://curled-yonder-robotics.ngrok-free.dev

ReviewAI est accessible à distance grâce à un tunnel HTTPS Ngrok.

L'accès est protégé par une authentification :
- Identifiant : prof
- Mot de passe : prof:0a3986249b894fbeaf5abaa29d3b506f

L'application est déployée sur un cluster Kubernetes local.
Son accès à distance nécessite que Docker Desktop, Traefik
et le tunnel Ngrok restent actifs.


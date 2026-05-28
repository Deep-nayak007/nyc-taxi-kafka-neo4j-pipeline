# Project 2: NYC Taxi Pipeline (MacBook M4 / Apple Silicon Guide)

**Goal:** 100/100 Score on CSE 511 Project 2.
**System:** MacBook Pro M4 (ARM64).

---

## 🛑 Phase 1: One-Time Setup (Prerequisites)
*Run these only once if you haven't installed them yet.*

```bash
# 1. Install Tools
brew install minikube helm kubectl librdkafka

# 2. Install Python Dependencies
pip3 install confluent-kafka pyarrow pandas neo4j


🚀 Phase 2: Start Up (After Restarting Laptop)
Do this every time you restart your computer or want a fresh start.


# 1. Start Docker Desktop App manually on your Mac first!

# 2. Reset and Start Minikube (Ensures clean state)
minikube delete
minikube start --driver=docker --memory=6144 --cpus=4



📂 Phase 3: Create Configuration Files
Copy and paste these blocks into your terminal to generate the correct files with M4 fixes.


1. zookeeper-setup.yaml

cat <<EOF > zookeeper-setup.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: zookeeper-deployment
  labels:
    app: zookeeper
spec:
  replicas: 1
  selector:
    matchLabels:
      app: zookeeper
  template:
    metadata:
      labels:
        app: zookeeper
    spec:
      containers:
        - name: zookeeper
          image: confluentinc/cp-zookeeper:7.3.3
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 2181
          env:
            - name: ZOOKEEPER_CLIENT_PORT
              value: "2181"
            - name: ZOOKEEPER_TICK_TIME
              value: "2000"
            - name: ZOOKEEPER_SYNC_LIMIT
              value: "2"
          resources:
            limits:
              memory: "1000Mi"
              cpu: "1000m"
---
apiVersion: v1
kind: Service
metadata:
  name: zookeeper-service
spec:
  selector:
    app: zookeeper
  ports:
    - name: client
      protocol: TCP
      port: 2181
      targetPort: 2181
EOF




2. kafka-setup.yaml


cat <<EOF > kafka-setup.yaml
apiVersion: v1
kind: Service
metadata:
  name: kafka-service
spec:
  selector:
    app: kafka
  ports:
  - name: external
    protocol: TCP
    port: 9092
    targetPort: 9092
  - name: internal
    protocol: TCP
    port: 29092
    targetPort: 29092
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: kafka-deployment
  labels:
    app: kafka
spec:
  replicas: 1
  selector:
    matchLabels:
      app: kafka
  template:
    metadata:
      labels:
        app: kafka
    spec:
      containers:
        - name: kafka
          image: confluentinc/cp-kafka:7.3.3
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 9092
            - containerPort: 29092
          env:
            - name: KAFKA_BROKER_ID
              value: "1"
            - name: KAFKA_ZOOKEEPER_CONNECT
              value: "zookeeper-service:2181"
            - name: KAFKA_LISTENER_SECURITY_PROTOCOL_MAP
              value: "PLAINTEXT:PLAINTEXT,PLAINTEXT_INTERNAL:PLAINTEXT"
            - name: KAFKA_ADVERTISED_LISTENERS
              value: "PLAINTEXT://localhost:9092,PLAINTEXT_INTERNAL://kafka-service:29092"
            - name: KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR
              value: "1"
            - name: KAFKA_AUTO_CREATE_TOPICS_ENABLE
              value: "true"
          resources:
            limits:
              memory: "1000Mi"
              cpu: "1000m"
EOF



3. neo4j-values.yaml (M4 Storage Fix)



cat <<EOF > neo4j-values.yaml
neo4j:
  name: my-neo4j
  password: "processingpipeline"
  acceptLicenseAgreement: "yes"
  edition: "community"

volumes:
  data:
    mode: volume
    volume:
      emptyDir: {}

services:
  neo4j:
    enabled: false

startupProbe:
  failureThreshold: 100
  periodSeconds: 10

env:
  NEO4J_PLUGINS: '["graph-data-science"]'
EOF



4. neo4j-service.yaml


cat <<EOF > neo4j-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: neo4j-service
spec:
  selector:
    app.kubernetes.io/instance: my-neo4j-release
  type: ClusterIP
  ports:
  - protocol: TCP
    name: neo4j-http
    port: 7474
    targetPort: 7474
  - protocol: TCP
    name: neo4j-bolt
    port: 7687
    targetPort: 7687
EOF



5. kafka-neo4j-connector.yaml (M4 Permission Fix)


cat <<EOF > kafka-neo4j-connector.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: kafka-neo4j-connector
  labels:
    app: kafka-neo4j-connector
spec:
  replicas: 1
  selector:
    matchLabels:
      app: kafka-neo4j-connector
  template:
    metadata:
      labels:
        app: kafka-neo4j-connector
    spec:
      containers:
        - name: kafka-neo4j-connector
          image: change1472/cse511-kafka-neo4j-connector:arm64
          imagePullPolicy: IfNotPresent
          command: ["/bin/sh", "init.sh"]
          env:
            - name: KAFKA_SERVER
              value: "kafka-service:29092"
            - name: NEO4J_URI
              value: "bolt://neo4j-service:7687"
            - name: NEO4J_USER
              value: "neo4j"
            - name: NEO4J_PASSWORD
              value: "processingpipeline"
            - name: KAFKA_TOPIC
              value: "nyc_taxicab_data"
EOF



6. quick_data.py (Ensures data is present)



cat <<EOF > quick_data.py
from confluent_kafka import Producer
import json
import time

conf = {'bootstrap.servers': 'localhost:9092'}
producer = Producer(conf)
topic = "nyc_taxicab_data"

print("Sending 20 test records to Kafka...")
for i in range(20):
    data = {
        "trip_distance": 1.5,
        "PULocationID": 100 + i,
        "DOLocationID": 200 + i,
        "fare_amount": 15.0
    }
    producer.produce(topic, value=json.dumps(data).encode('utf-8'))

producer.flush()
print("Done! Data sent.")
EOF



🛠 Phase 4: Deployment
Run these commands in your project folder.



# 1. Deploy Infrastructure
kubectl apply -f zookeeper-setup.yaml
kubectl apply -f kafka-setup.yaml

# 2. Deploy Neo4j
helm repo add neo4j [https://helm.neo4j.com/neo4j](https://helm.neo4j.com/neo4j)
helm install my-neo4j-release neo4j/neo4j -f neo4j-values.yaml
kubectl apply -f neo4j-service.yaml

# 3. Deploy Connector
kubectl apply -f kafka-neo4j-connector.yaml



⚡ Phase 5: Run the Project (3 Terminals)
Terminal 1:


kubectl port-forward svc/kafka-service 9092:9092kubectl port-forward svc/kafka-service 9092:9092


Terminal 2:

kubectl port-forward svc/neo4j-service 7474:7474 7687:7687


Terminal 3 (Main):

# 1. Send data
python3 quick_data.py

# 2. Run the test (You must have the official tester.py file)
python3 tester.py



🔧 Troubleshooting
If tester.py fails with "Connector Pod: 0/13": You probably have a duplicate or crashed pod. Run this clean-up:

Bash

kubectl delete deployment kafka-neo4j-connector
kubectl delete pods -l app=kafka-neo4j-connector --force --grace-period=0
sleep 5
kubectl apply -f kafka-neo4j-connector.yaml
If Neo4j is stuck in "Pending": You likely didn't use the mode: volume fix in neo4j-values.yaml. Delete Neo4j and re-install with the correct file.

Bash

helm uninstall my-neo4j-release
helm install my-neo4j-release neo4j/neo4j -f neo4j-values.yaml
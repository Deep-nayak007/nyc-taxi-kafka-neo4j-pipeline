from confluent_kafka import Producer
import json
import time

# Kafka Configuration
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
print("Done! Data sent successfully.")

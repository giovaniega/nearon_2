from paho.mqtt.client import Client as MQTTClient
import random, logging, json, time
from datetime import datetime

broker = 'mqtt.synapsis.id'
port = 32100
topic = "node/ckiztt8wda/data"
username = 'ckiztt8wda'
password = 'Ut8HElda3a'

logging.basicConfig(filename='paho_mqtt_log.log', level=logging.INFO)
mqtt_humid = str(random.randint(0, 100))
mqtt_temperature = str(random.randint(0, 50))
timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

message_data = {
    "node_id": "ckiztt8wda",
    "timestamp": timestamp,
    "data": {
        "scc1PvVoltage": mqtt_humid,
        "scc1PvCurrent": mqtt_temperature
    }
}


def on_connect_callback(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to MQTT Broker!")
        logging.info("Connected to MQTT Broker!")
    else:
        print("Failed to connect, return code %d\n", rc)
        logging.info("Failed to connect, return code")

def connect_mqtt():
    client = MQTTClient()
    client.username_pw_set(username, password)
    client.on_connect = on_connect_callback
    client.connect(broker, port)
    return client

def publish(client):
    time.sleep(1)
    data = json.dumps(message_data)
    result = client.publish(topic, data)
    status = result.rc
    if status == 0:
        print(f"Send `{data}` to topic `{topic}`")
        logging.info(f"Send `{data}` to topic `{topic}`")
    else:
        print(f"Failed to send message to topic {topic}")
        logging.info(f"Failed to send message to topic {topic}")

def run():
    client = connect_mqtt()
    client.loop_start()
    publish(client)
    client.loop_stop()
run()
# if __name__ == '__main__':
#     run()

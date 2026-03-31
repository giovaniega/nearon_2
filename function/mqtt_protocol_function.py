import sys
import time


sys.path.append('/home/connex/library')
from SynapsisLibrary import Mqtt
sys.path.append('/home/connex/project/function')
from serverFunction import serverFunction


class MqttProtocolFunction():
    def runPublish(server_config, parameter_topic, data_pack, global_variable, flag=None):
        server_topic = serverFunction.getServerDataByServerAndParameter(
            server_config['server'], parameter_topic
            )

        global_variable["mqttConnection"] = Mqtt.checkConnection()

        if global_variable["mqttClient"] == None:
            connection_data = Mqtt.connect(server_config["domainAddress"], 
                                            server_config["port"], server_config["username"], 
                                            server_config["password"], alive=5, timeout=10, 
                                            action=global_variable["serviceName"], 
                                            logger=global_variable["logger_mqtt"]) 

            global_variable["mqttConnection"] = connection_data["state"]
            global_variable["mqttClient"] = connection_data["client"]

        if global_variable["mqttConnection"] == True and global_variable["mqttClient"] is not None:
            if server_topic["state"] == True:
                publish_data = Mqtt.publishMessage(global_variable["mqttClient"], 
                                                    server_topic["data"], 
                                                    data_pack, qos=2)

                time1 = time.time()
                client_id = global_variable["mqttClient"]._client_id.decode()
                receive_state = None

                while time.time() - time1 < 10:
                    feedback = Mqtt.feedbackPublish()
                    for item in feedback.get(client_id, []):
                        if item.get("mid") == publish_data["publishId"]:
                            if item.get("result") == True:
                                publish_data["publishCode"] = 0
                                Mqtt.deletePublish(client_id, feedback[client_id].index(item))
                                receive_state = True
                                break
                    if receive_state == True: 
                        break

                if receive_state == None:
                    publish_data["publishCode"] = -2
                    
                if publish_data["publishCode"] == 0:
                    state_mqtt, log_mqtt, state_code = "Success", "", publish_data["publishCode"] 
                else:
                    if publish_data["publishId"] == -1 and publish_data["publishCode"] == -1:
                        log_mqtt = f"Publish Error (Publish Message Error {publish_data['errorMessage']})"
                    else:
                        log_mqtt = f"Publish Failed (Publish Message Code {publish_data['publishCode']})"
                    state_mqtt, state_code =  "Failed",  publish_data["publishCode"]

            else:
                state_mqtt, log_mqtt, state_code = "Failed", "Topic N/A", -4

        else:
            state_mqtt = "Failed"
            if global_variable["mqttClient"] != None:
                log_mqtt = (
                    f"Connection Failed (Connection Code -3) "
                    f"with Message Error Connection {global_variable['mqttConnection']}"
                )
                state_code = -3
            else:
                log_mqtt = "Connection Not Initiate"
                state_code = -5

        if flag == True:
            print(f"Server : {server_config['domainAddress']}")
            print(f"Topic : {server_topic['data']}")
        result_publish = {"state": state_mqtt, "log": log_mqtt, "state_code": state_code}         
        return result_publish  

    
    def runSubscription(action, server_config, parameter_topic, global_variable):
        server_topic = serverFunction.getServerDataByServerAndParameter(
            server_config['server'], parameter_topic
            )
        if global_variable['mqttConnection'] == False or global_variable['mqttConnection'] == None:
            init_connection = 1
            connection_data = Mqtt.connect(server_config['domainAddress'], 
                                            server_config['port'], server_config['username'], 
                                            server_config['password'], alive=5, timeout=10)

            global_variable['mqttConnection'] = connection_data['state']
            global_variable['mqttClient'] = connection_data['client']

        if global_variable['mqttConnection'] == True and global_variable['mqttClient'] is not None:
            if server_topic['state'] == True:
                if action == "Subscribe":
                    mqtt_data = Mqtt.subscribeMessage(
                        global_variable['mqttClient'], server_topic['data'], qos=2
                        )
                else:
                    mqtt_data = Mqtt.unsubscribeMessage(
                        global_variable['mqttClient'], server_topic['data']
                        )
                if mqtt_data['mqttCode'] == 0:
                    state_mqtt, log_mqtt, state_code = 'Success', '', mqtt_data['mqttCode'] 
                else:
                    if mqtt_data['mqttId'] == -1 and mqtt_data['mqttCode'] == -1:
                        log_mqtt = f"Subscribe Error (Subscribe Message Error {mqtt_data['errorMessage']})"
                    else:
                        log_mqtt = f"Subscribe Failed (Subscribe Message Code {mqtt_data['mqttCode']})"
                    state_mqtt, state_code =  "Failed",  mqtt_data['mqttCode'] 
            else:
                state_mqtt, log_mqtt, state_code = 'Failed', 'Topic N/A', -1 
        else:
            state_mqtt = 'Failed'
            if init_connection == 1:
                log_mqtt = (
                f"Connection Failed (Connection Code {connection_data['code']})" 
                f"with Message Error {connection_data['error']}"
                )    
                state_code = connection_data['code']
            else:
                log_mqtt = f"Connection Failed (Subscribe Message Code {mqtt_data['mqttCode']})"
                state_code = mqtt_data['mqttCode']
        result_subscribe = {"state": state_mqtt, "log": log_mqtt, "state_code": state_code}         
        print(f"result_subscribe: {result_subscribe}")
        return result_subscribe

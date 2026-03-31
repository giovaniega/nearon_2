import json
import sys

sys.path.append('/home/connex/library')
from SynapsisLibrary import sql


def openDB():
    with open('/home/connex/project/database/dbNearonProject.json', 'r') as f:
        db = json.load(f)
        host = db['host']
        database = db['database']
        username = db['username']
        password = db['password']
    f.close()
    return host, database, username, password

host, database, username, password = openDB()

class ActuatorSensorLinkDB():
    def select():
        connection = sql.connect(host, database, username, password)
        query = """SELECT actuatorSensorLinkDB.*, 
                    actuatorListDB.name as actuator_name,
                    sensorListDB.name as sensor_name,
                    sensorListDB.value as sensor_value
                        FROM actuatorSensorLinkDB 
                        JOIN actuatorListDB ON 
                        actuatorSensorLinkDB.actuator_list_id=actuatorListDB.id
                        JOIN sensorListDB ON
                        actuatorSensorLinkDB.sensor_list_id=sensorListDB.id """
        fetchall = sql.selectNoInput(connection, query)
        return fetchall

    def selectByActuatorId(id):
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM actuatorSensorLinkDB where actuator_list_id = %s"
        value = (id,)
        fetchall = sql.selectWithInput(connection, query, value)
        return fetchall


    def selectByIdFull(id):
        connection = sql.connect(host, database, username, password)
        query = """SELECT actuatorSensorLinkDB.*, 
                    actuatorListDB.name as actuator_name,
                    actuatorListDB.last_action_value as actuator_last_action_value,
                    actuatorListDB.type_actuator as actuator_type,
                    sensorListDB.name as sensor_name,
                    sensorListDB.value as sensor_value
                        FROM actuatorSensorLinkDB 
                        JOIN actuatorListDB ON 
                        actuatorSensorLinkDB.actuator_list_id=actuatorListDB.id
                        JOIN sensorListDB ON
                        actuatorSensorLinkDB.sensor_list_id=sensorListDB.id 
                    WHERE actuatorSensorLinkDB.actuator_list_id = %s"""
        value = (id,)
        fetchall = sql.selectWithInput(connection, query, value)
        return fetchall
    

    def selectByActuatorListFull(id):
        connection = sql.connect(host, database, username, password)
        query = """SELECT actuatorSensorLinkDB.*, 
                    actuatorListDB.name as actuator_name,
                    sensorListDB.name as sensor_name,
                    sensorListDB.value as sensor_value
                        FROM actuatorSensorLinkDB 
                        JOIN actuatorListDB ON 
                        actuatorSensorLinkDB.actuator_list_id=actuatorListDB.id
                        JOIN sensorListDB ON
                        actuatorSensorLinkDB.sensor_list_id=sensorListDB.id 
                    WHERE actuatorSensorLinkDB.actuator_list_id = %s"""
        value = (id,)
        fetchall = sql.selectWithInput(connection, query, value)
        return fetchall
    
    def selectById(id):
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM actuatorSensorLinkDB where id = %s"
        value = (id,)
        fetchall = sql.selectWithInput(connection, query, value)
        return fetchall


    def insert(id, actuator_list_id, sensor_list_id, operator, target_sensor_value,
               target_actuator_value):
        connection = sql.connect(host, database, username, password)
        query = """INSERT actuatorSensorLinkDB (id, actuator_list_id, 
                    sensor_list_id, operator, target_sensor_value,
                    target_actuator_value) VALUES (%s, %s, %s, %s, %s, %s)"""
        value = (id, actuator_list_id, sensor_list_id, operator, target_sensor_value,
                 target_actuator_value)
        action = sql.execute(connection, query, value)
        return action

    def updateBulkById(id, actuator_list_id, sensor_list_id, operator, target_sensor_value,
                       target_actuator_value):
        connection = sql.connect(host, database, username, password)
        query = """UPDATE actuatorSensorLinkDB set actuator_list_id=%s, sensor_list_id=%s, 
                    operator=%s, target_sensor_value=%s, target_actuator_value=%s
                    WHERE id=%s"""
        value = (actuator_list_id, sensor_list_id, operator, target_sensor_value, 
                 target_actuator_value, id)
        action = sql.execute(connection, query, value)
        return action


    def updateStateById(id, state):
        connection = sql.connect(host, database, username, password)
        query = """UPDATE actuatorSensorLinkDB set state=%s
                    WHERE id=%s"""
        value = (state, id)
        action = sql.execute(connection, query, value)
        return action


    def deleteById(id):
        connection = sql.connect(host, database, username, password)
        query = "DELETE FROM actuatorSensorLinkDB WHERE id=%s"
        value = (id,)
        action = sql.execute(connection, query, value)
        return action

    def deleteByActId(id):
        connection = sql.connect(host, database, username, password)
        query = "DELETE FROM actuatorSensorLinkDB WHERE actuator_list_id=%s"
        value = (id,)
        action = sql.execute(connection, query, value)
        return action
    

if __name__ == "__main__":
    actuator_sensor_link = ActuatorSensorLinkDB.selectByIdFull("PAL-7FSFW")
    print(actuator_sensor_link)

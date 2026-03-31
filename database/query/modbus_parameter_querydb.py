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

class ModbusParameterDB():
    def select():
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM modbusParameterDB ORDER BY created_at ASC"
        fetchall = sql.selectNoInput(connection, query)
        return fetchall


    def selectById(id):
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM modbusParameterDB WHERE id=%s"
        value = (id,)
        action = sql.selectWithInput(connection, query, value)
        return action


    def selectByName(name): 
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM modbusParameterDB WHERE name=%s"
        value = (name,)
        action = sql.selectWithInput(connection, query, value)
        return action
    

    def selectByAddressAndFunctionCode(address, function_code): 
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM modbusParameterDB WHERE address=%s AND function_code=%s"
        value = (address, function_code)
        action = sql.selectWithInput(connection, query, value)
        return action


    def selectByCustomId(custom_id): 
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM modbusParameterDB WHERE custom_id=%s"
        value = (custom_id,)
        action = sql.selectWithInput(connection, query, value)
        return action


    def insert(parameter_id, modbus_device_id, name, custom_id, function_code, address_type, address_mode, address, length, datatype, divider, type_sensor,
               type_control, unit, monitoring, log, state):
        connection = sql.connect(host, database, username, password)
        query = """INSERT INTO modbusParameterDB 
                   (id, modbus_device_id, name, custom_id, function_code, address_type, address_mode, address, length, datatype, divider, type,
                   type_control, unit, monitoring, log, state)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        value = (parameter_id, modbus_device_id, name, custom_id, function_code, address_type, address_mode, address, length, datatype, divider, type_sensor,
                 type_control, unit, monitoring, log, state)
        action = sql.execute(connection, query, value)
        return action


    def update(id, name, custom_id, address, length, datatype, divider, type_sensor,
               type_control, unit, monitoring, log, state, updated_at):
        connection = sql.connect(host, database, username, password)
        query = """UPDATE modbusParameterDB 
                   SET name=%s, custom_id=%s, address=%s, length=%s, datatype=%s, divider=%s, type=%s,
                   type_control=%s, unit=%s, monitoring=%s, log=%s, state=%s, updated_at=%s
                   WHERE id=%s"""
        value = (name, custom_id, address, length, datatype, divider, type_sensor,
                 type_control, unit, monitoring, log, state, updated_at, id)
        action = sql.execute(connection, query, value) 
        return action


    def updateById(id, modbus_device_id, name, custom_id, function_code, address_type, address_mode,
                   address, length, datatype, divider, type_sensor, type_control, unit, monitoring, log, state):
        connection = sql.connect(host, database, username, password)
        query = """UPDATE modbusParameterDB 
                   SET modbus_device_id=%s, name=%s, custom_id=%s, function_code=%s, address_type=%s, address_mode=%s,
                   address=%s, length=%s, datatype=%s, divider=%s, type=%s, type_control=%s, unit=%s, 
                   monitoring=%s, log=%s, state=%s, updated_at=NOW()
                   WHERE id=%s"""
        value = (modbus_device_id, name, custom_id, function_code, address_type, address_mode,
                 address, length, datatype, divider, type_sensor, type_control, unit, monitoring, log, state, id)
        action = sql.execute(connection, query, value)
        return action


    def deleteById(id):
        connection = sql.connect(host, database, username, password)
        query = "DELETE FROM modbusParameterDB WHERE id = %s"
        value = (id,)
        action = sql.execute(connection, query, value)
        return action

    
    def selectByDeviceId(device_id):
        # data in db is ['RTUEXT-QY0CH', 'RTUEXT-ZDRQC', 'RTUEXT-I32KU']
        # we need to get the data that contains the device_id
        # we need to get the data that contains the device_id   -> ['RTUEXT-QY0CH', 'RTUEXT-ZDRQC', 'RTUEXT-I32KU']
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM modbusParameterDB WHERE modbus_device_id LIKE %s ORDER BY created_at ASC"
        value = (f"%{device_id}%",)
        action = sql.selectWithInput(connection, query, value)
        return action

    
    def updateDeviceIdById(id, device_id):
        connection = sql.connect(host, database, username, password)
        query = "UPDATE modbusParameterDB SET modbus_device_id = %s WHERE id = %s"
        value = (device_id, id)
        action = sql.execute(connection, query, value)
        return action
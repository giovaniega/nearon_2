import json 
import sys

sys.path.append("/home/connex/project/database")
from query_project_db import (ModbusParameterDB, ModbusDeviceDB, SensorListDB,
                              SensorGroupDB, SensorParameterListDB,
                              ActuatorListDB, ActuatorGroupDB, ActuatorParameterListDB)
sys.path.append("/home/connex/project/function")
from generalFunction import generalFunction
sys.path.append("/home/connex/project/function/sensor")
from oidSensorFunction import OidSensorFunction
from sensorFunction import SensorFunction
from actuatorFunction import ActuatorFunction

class ModbusFunction:
    def checkSensorGroup(modbus_type):
        result = {'state': '0', 'message': ''}
        # check if sensor group already exists
        if modbus_type == "0":
            datas = SensorGroupDB.selectByName("Modbus RTU")
        else:
            datas = SensorGroupDB.selectByName("Modbus TCP")
        
        # sensor group not exists, create new sensor group
        if len(datas) == 0:
            id_sensor_group = generalFunction.GenerateId.generateIdNearon("sensor", "sensor-group")
            name = "Modbus RTU" if modbus_type == "0" else "Modbus TCP"

            # get latest number
            latest_number = SensorGroupDB.selectLatestNumber()
            if latest_number[0]["MAX(number)"] == None:
                latest_number = 1
            else:
                latest_number = int(latest_number[0]["MAX(number)"])+1
            
            # get latest oid
            latest_oid = SensorGroupDB.selectLatestOid()
            if latest_oid[0]["MAX(oid)"] == None:
                latest_oid = 1
            else:
                latest_oid = int(latest_oid[0]["MAX(oid)"])+1

            # insert sensor group
            state = SensorGroupDB.insert(id_sensor_group, latest_number, latest_oid, name, 
                                10, 1, 1, 0, 10, 10, 10)
            if str(state) == "1":
                service_id = SensorFunction.serviceSensor.createSensorFile(latest_number)
                SensorGroupDB.updateService(service_id, id_sensor_group)
                result = {"state": state, "message": "Sensor Group Added successfully!"}
                return result
            else:
                result = {"state": "0", "message": f"Failed to add sensor group {name}. There was an issue - failed add database"}
                return result

        # sensor group exists
        else:
            result = {"state": "1", "message": "Sensor Group Exists"}
            return result

    
    def getSensorGroup(modbus_type):
        if modbus_type == "0":
            datas = SensorGroupDB.selectByName("Modbus RTU")
        else:
            datas = SensorGroupDB.selectByName("Modbus TCP")
        return datas[0]["id"]

    
    def checkActuatorGroup(modbus_type):
        result = {'state': '0', 'message': ''}
        if modbus_type == "0":
            datas = ActuatorGroupDB.selectByName("Modbus RTU")
        else:
            datas = ActuatorGroupDB.selectByName("Modbus TCP")

        # actuator group not exists, create new actuator group
        if len(datas) == 0:
            id_actuator_group = generalFunction.GenerateId.generateIdNearon("actuator", "actuator-group")
            name = "Modbus RTU" if modbus_type == "0" else "Modbus TCP"

            # get latest number
            latest_number = ActuatorGroupDB.selectLatestNumber()
            if latest_number[0]["MAX(number)"] == None:
                latest_number = 1
            else:
                latest_number = int(latest_number[0]["MAX(number)"])+1
            
            state = ActuatorGroupDB.insert(id_actuator_group, latest_number, name, 1, 1, "1")
            if str(state) == "1":
                service_id = ActuatorFunction.ServiceActuator.createActuatorFile(latest_number)
                ActuatorGroupDB.updateService(service_id, id_actuator_group)
                result = {"state": "1", "message": "Actuator Group Added successfully!"}
                return result
            else:
                result = {"state": "0", "message": f"Failed to add actuator group {name}. There was an issue - failed add database"}
                return result
        
        # actuator group exists
        else:
            result = {"state": "1", "message": "Actuator Group Exists"}
            return result
        
    
    def getActuatorGroup(modbus_type):
        if modbus_type == "0":
            datas = ActuatorGroupDB.selectByName("Modbus RTU")
        else:
            datas = ActuatorGroupDB.selectByName("Modbus TCP")
        return datas[0]["id"]
    
    
    def updateSensorListByDevice(device_id, old_device_name, new_device_name, modbus_type):
        update_counter = 0
        if modbus_type == "0":
            group_id = SensorGroupDB.selectByName("Modbus RTU")[0]["id"]
        else:
            group_id = SensorGroupDB.selectByName("Modbus TCP")[0]["id"]

        sensor_list = SensorListDB.selectByGroupFull(group_id)
        parameter_list = ModbusParameterDB.selectByDeviceId(device_id)
        for parameter in parameter_list:
            # find the sensor in the sensor_list
            custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_name=parameter["custom_id"])
            for sensor in sensor_list:
                # find sensor that related by the custom_id
                if custom_id == sensor["sensor_id"]:
                    new_name = ModbusFunction.generateModbusName(new_device_name, parameter["name"])
                    state = "1" if (ModbusDeviceDB.selectById(device_id)[0]["state"] == "1" and parameter["state"] == "1") else "0"

                    # update the sensor name and custom id
                    SensorListDB.updateNameStateById(sensor["id"], new_name, state)
                    ModbusFunction.updateSensorParameterList(parameter["id"])


    def updateActuatorListByDevice(device_id, old_device_name, new_device_name, modbus_type):
        if modbus_type == "0":
            group_id = ActuatorGroupDB.selectByName("Modbus RTU")[0]["id"]
        else:
            group_id = ActuatorGroupDB.selectByName("Modbus TCP")[0]["id"]

        actuator_list = ActuatorListDB.selectByActuatorGroupFull(group_id)
        parameter_list = ModbusParameterDB.selectByDeviceId(device_id)
        for parameter in parameter_list:
            # find the actuator in the actuator_list
            custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_name=parameter["custom_id"])
            for actuator in actuator_list:
                # find actuator that related by the custom_id
                if custom_id == actuator["actuator_custom_id"]:
                    new_name = ModbusFunction.generateModbusName(new_device_name, parameter["name"])
                    # update the actuator name and custom id
                    state = "1" if (ModbusDeviceDB.selectById(device_id)[0]["state"] == "1" and parameter["state"] == "1") else "0"
                    ActuatorListDB.updateNameStateById(actuator["id"], new_name, state)
                    ModbusFunction.updateActuatorParameterList(parameter["id"])


    def deleteSensorListByDevice(device_id, device_name, modbus_type):
        if modbus_type == "0":
            group_id = SensorGroupDB.selectByName("Modbus RTU")[0]["id"]
        else:
            group_id = SensorGroupDB.selectByName("Modbus TCP")[0]["id"]

        sensor_list = SensorListDB.selectByGroupFull(group_id)
        parameter_list = ModbusParameterDB.selectByDeviceId(device_id)
        if len(sensor_list) != 0 or len(parameter_list) != 0:
            for parameter in parameter_list:
                custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_name=parameter["custom_id"])
                for sensor in sensor_list:
                    if custom_id == sensor["sensor_id"]:
                        SensorListDB.deleteOne(sensor["id"])
                        ModbusFunction.deleteSensorParameterList(sensor["id"])
                        break
    

    def deleteActuatorListByDevice(device_id, device_name, modbus_type):
        if modbus_type == "0":
            group_id = ActuatorGroupDB.selectByName("Modbus RTU")[0]["id"]
        else:
            group_id = ActuatorGroupDB.selectByName("Modbus TCP")[0]["id"]

        actuator_list = ActuatorListDB.selectByActuatorGroupFull(group_id)
        parameter_list = ModbusParameterDB.selectByDeviceId(device_id)
        for parameter in parameter_list:
            custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_name=parameter["custom_id"])
            for actuator in actuator_list:
                if custom_id == actuator["actuator_custom_id"]:
                    ActuatorListDB.deleteOne(actuator["id"])
                    ModbusFunction.deleteActuatorParameterList(actuator["id"])
                    break
    

    def deleteParameterListByDevice(device_id):
        parameter_list = ModbusParameterDB.selectByDeviceId(device_id)
        for parameter in parameter_list:
            device_id_list = ModbusFunction.convertModbusDeviceId(parameter["modbus_device_id"])
            if len(device_id_list) == 1:
                if device_id_list[0] == device_id:
                    ModbusParameterDB.deleteById(parameter["id"])
            else:
                updated_device_list = []
                for device_id_item in device_id_list:
                    if device_id_item != device_id:
                        updated_device_list.append(device_id_item)
                if len(updated_device_list) > 0:
                    ModbusParameterDB.updateDeviceIdById(parameter["id"], str(updated_device_list))

    
    def checkSensorListByParameter(parameter_id):
        # get all needed data
        parameter_list = ModbusParameterDB.selectById(parameter_id)
        device_list = ModbusFunction.convertModbusDeviceId(parameter_list[0]["modbus_device_id"])
        modbus_type = ModbusDeviceDB.selectById(device_list[0])[0]["type"]
        if str(modbus_type) == "0":
            group_id = SensorGroupDB.selectByName("Modbus RTU")[0]["id"]
        else:
            group_id = SensorGroupDB.selectByName("Modbus TCP")[0]["id"]

        # get all sensor list
        sensor_list = SensorListDB.selectByGroupFull(group_id)

        # create new sensor list
        sensor_add_list = []

        # if sensor list is empty, create new sensor list
        if len(sensor_list) == 0:
            device_list = ModbusFunction.convertModbusDeviceId(parameter_list[0]["modbus_device_id"])
            for device_id in device_list:
                device_name = ModbusDeviceDB.selectById(device_id)[0]["name"]
                custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_list[0]["custom_id"]) 
                sensor_name = ModbusFunction.generateModbusName(device_name, parameter_list[0]["name"])
                oid_tipe = parameter_list[0]["datatype"]
                monitoring = parameter_list[0]["monitoring"]
                log = parameter_list[0]["log"]
                unit = parameter_list[0]["unit"]
                state_sensor = "1" if (ModbusDeviceDB.selectById(device_id)[0]["state"] == "1" and parameter_list[0]["state"] == "1") else "0"
                sensor_add_list.append({"custom_id": custom_id, "sensor_name": sensor_name,
                                        "group_id": group_id, "oid_tipe": oid_tipe, "monitoring": monitoring, 
                                        "log": log, "state_sensor": state_sensor, "unit": unit})

        else:
            # if sensor list is not empty, check if the sensor is already exists
            for device_id in device_list:
                device_name = ModbusDeviceDB.selectById(device_id)[0]["name"]
                sensor_custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_list[0]["custom_id"])
                
                # Check if sensor already exists
                sensor_exists = False
                for sensor in sensor_list:
                    if sensor_custom_id == sensor["sensor_id"]:
                        sensor_exists = True
                        break
                
                # if the sensor is not exists, create new sensor
                if not sensor_exists:
                    sensor_name = ModbusFunction.generateModbusName(device_name, parameter_list[0]["name"])
                    oid_tipe = parameter_list[0]["datatype"]
                    monitoring = parameter_list[0]["monitoring"]
                    log = parameter_list[0]["log"]
                    state_sensor = "1" if (ModbusDeviceDB.selectById(device_id)[0]["state"] == "1" and parameter_list[0]["state"] == "1") else "0"
                    unit = parameter_list[0]["unit"]
                    sensor_add_list.append({"custom_id": sensor_custom_id, "sensor_name": sensor_name,
                                            "group_id": group_id, "oid_tipe": oid_tipe, "monitoring": monitoring, 
                                            "log": log, "state_sensor": state_sensor, "unit": unit})
        
        # add sensor list to database based on the sensor_add_list
        if len(sensor_add_list) > 0:
            for sensor in sensor_add_list:
                id_sensor = generalFunction.GenerateId.generateIdNearon("sensor", "sensor-list")
                sensor_name = sensor["sensor_name"]
                sensor_custom_id = sensor["custom_id"]
                oid_tipe = sensor["oid_tipe"]
                monitoring = sensor["monitoring"]
                log = sensor["log"]
                state_sensor = sensor["state_sensor"]
                unit = sensor["unit"]
                calibrate = "0"
                formula = "0"
                latest_oid = SensorListDB.selectLatestOidByGroup(group_id)
                if latest_oid[0]["oid"] == None:
                    latest_oid = 1
                else:
                    latest_oid = int(latest_oid[0]["oid"]) + 1
                state = SensorListDB.insert(id_sensor, sensor_custom_id, latest_oid, group_id, sensor_name, 
                                            calibrate, formula, oid_tipe, monitoring , log, state_sensor)
                OidSensorFunction.createSensorOid()
                if str(state) == "1":
                    result = {"state": "1", "message": "Sensor List Added successfully!"}
                else:
                    result = {"state": "0", "message": f"Failed to add sensor {sensor_name}. There was an issue - failed add database"}
                    break   

            ModbusFunction.addSensorParameterList(parameter_id)

        else:
            result = {"state": "1", "message": "Sensor List already exists"}
        return result


    def checkActuatorListByParameter(parameter_id):
        # get all needed data
        parameter_list = ModbusParameterDB.selectById(parameter_id)
        device_list = ModbusFunction.convertModbusDeviceId(parameter_list[0]["modbus_device_id"])
        modbus_type = ModbusDeviceDB.selectById(device_list[0])[0]["type"]
        if str(modbus_type) == "0":
            group_id = ActuatorGroupDB.selectByName("Modbus RTU")[0]["id"]
        else:
            group_id = ActuatorGroupDB.selectByName("Modbus TCP")[0]["id"]

        # get all actuator list
        actuator_list = ActuatorListDB.selectByActuatorGroupFull(group_id)

        # create new actuator list
        actuator_add_list = []

        # if actuator list is empty, create new actuator list
        if len(actuator_list) == 0:
            device_list = ModbusFunction.convertModbusDeviceId(parameter_list[0]["modbus_device_id"])
            for device_id in device_list:
                device_name = ModbusDeviceDB.selectById(device_id)[0]["name"]
                custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_list[0]["custom_id"]) 
                actuator_name = ModbusFunction.generateModbusName(device_name, parameter_list[0]["name"])
                type_actuator = int(parameter_list[0]["type_control"]) - 1
                state_actuator = "1" if (ModbusDeviceDB.selectById(device_id)[0]["state"] == "1" and parameter_list[0]["state"] == "1") else "0"
                actuator_add_list.append({"custom_id": custom_id, "actuator_name": actuator_name,
                                        "group_id": group_id, "type_actuator": type_actuator, 
                                        "state_actuator": state_actuator})


        else:
            # if actuator list is not empty, check if the actuator is already exists
            for device_id in device_list:
                device_name = ModbusDeviceDB.selectById(device_id)[0]["name"]
                actuator_custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_list[0]["custom_id"])
                
                # Check if actuator already exists
                actuator_exists = False
                for actuator in actuator_list:
                    if actuator_custom_id == actuator["actuator_custom_id"]:
                        actuator_exists = True
                        break
                
                # if the actuator is not exists, create new actuator
                if not actuator_exists:
                    actuator_name = ModbusFunction.generateModbusName(device_name, parameter_list[0]["name"])
                    type_actuator = int(parameter_list[0]["type_control"]) - 1
                    state_actuator = "1" if (ModbusDeviceDB.selectById(device_id)[0]["state"] == "1" and parameter_list[0]["state"] == "1") else "0"
                    actuator_add_list.append({"custom_id": actuator_custom_id, "actuator_name": actuator_name,
                                            "group_id": group_id, "type_actuator": type_actuator, 
                                            "state_actuator": state_actuator})
        
        # add actuator list to database based on the actuator_add_list
        result = {"state": "1", "message": "Actuator List already exists"}
        if len(actuator_add_list) > 0:
            for actuator in actuator_add_list:
                id_actuator = generalFunction.GenerateId.generateIdNearon("actuator", "actuator-list")
                actuator_name = actuator["actuator_name"]
                actuator_custom_id = actuator["custom_id"]
                type_actuator = actuator["type_actuator"]
                state_actuator = actuator["state_actuator"]
                state = ActuatorListDB.insert(id_actuator, group_id, actuator_name, actuator_custom_id, type_actuator, state_actuator)
                if str(state) == "1":
                    result = {"state": state, "message": "Actuator List Added successfully!"}
                else:
                    result = {"state": "0", "message": f"Failed to add actuator {actuator_name}. There was an issue - failed add database"}
                    break

        if len(actuator_add_list) > 0:
            ModbusFunction.addActuatorParameterList(parameter_id)

        return result


    def updateSensorListByParameter(parameter_id, last_modbus_device_id, last_custom_id, old_parameter_list, by_device=False):
        # get all needed data
        parameter_list = ModbusParameterDB.selectById(parameter_id)
        current_device_list = ModbusFunction.convertModbusDeviceId(parameter_list[0]["modbus_device_id"])
        last_device_list = ModbusFunction.convertModbusDeviceId(last_modbus_device_id)
        
        modbus_type = ModbusDeviceDB.selectById(current_device_list[0])[0]["type"]
        if str(modbus_type) == "0":
            group_id = SensorGroupDB.selectByName("Modbus RTU")[0]["id"]
        else:
            group_id = SensorGroupDB.selectByName("Modbus TCP")[0]["id"]

        # get all sensor list
        sensor_list = SensorListDB.selectByGroupFull(group_id)

        # Find devices to add (in current but not in last)
        devices_to_add = [d for d in current_device_list if d not in last_device_list]
        
        # Find devices to remove (in last but not in current)
        devices_to_remove = [d for d in last_device_list if d not in current_device_list]
        
        # Find devices to update (in both lists)
        devices_to_update = [d for d in current_device_list if d in last_device_list]

        result = {"state": "1", "message": "Sensor List Updated successfully!"}
        if by_device:
            devices_to_remove = []
            devices_to_add = []

        # Remove sensors for removed devices
        for device_id in devices_to_remove:
            device_name = ModbusDeviceDB.selectById(device_id)[0]["name"]
            sensor_custom_id = ModbusFunction.generateModbusCustomId(device_id, last_custom_id, parameter_list=old_parameter_list)
            # Find and delete sensor
            for sensor in sensor_list:
                if sensor_custom_id == sensor["sensor_id"]:
                    SensorListDB.deleteOne(sensor["id"])
                    ModbusFunction.deleteSensorParameterList(sensor["id"])
                    OidSensorFunction.createSensorOid()
                    break

        # Update existing sensors for all current devices
        # This handles cases where parameter name, custom_id, or other fields changed
        for device_id in current_device_list:
            device_name = ModbusDeviceDB.selectById(device_id)[0]["name"]
            last_sensor_custom_id = ModbusFunction.generateModbusCustomId(device_id, last_custom_id, parameter_list=old_parameter_list)
            
            # Find and update sensor with new parameter data
            for sensor in sensor_list:
                if last_sensor_custom_id == sensor["sensor_id"]:
                    sensor_name = ModbusFunction.generateModbusName(device_name, parameter_list[0]["name"])
                    sensor_custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_list[0]["custom_id"])
                    oid_tipe = parameter_list[0]["datatype"]
                    monitoring = parameter_list[0]["monitoring"]
                    log = parameter_list[0]["log"]
                    unit = parameter_list[0]["unit"]
                    state_sensor = "1" if (ModbusDeviceDB.selectById(device_id)[0]["state"] == "1" and parameter_list[0]["state"] == "1") else "0"
                    
                    # Update sensor with latest parameter data
                    SensorListDB.update(sensor_custom_id, sensor["oid"], group_id, sensor_name,
                                       sensor["calibrate"], sensor["formula"], oid_tipe, monitoring, log,
                                       sensor["alarm"], sensor["min"], sensor["max"], sensor["alarm_type"],
                                       state_sensor, sensor["id"])
                    SensorListDB.updateUnitById(sensor["id"], unit)
                    break
        
        if len(devices_to_update) > 0:
            ModbusFunction.updateSensorParameterList(parameter_id)

        # Add new sensors for new devices
        for device_id in devices_to_add:
            device_name = ModbusDeviceDB.selectById(device_id)[0]["name"]
            sensor_custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_list[0]["custom_id"])
            sensor_name = ModbusFunction.generateModbusName(device_name, parameter_list[0]["name"])
            oid_tipe = parameter_list[0]["datatype"]
            monitoring = parameter_list[0]["monitoring"]
            log = parameter_list[0]["log"]
            unit = parameter_list[0]["unit"]
            state_sensor = "1" if (ModbusDeviceDB.selectById(device_id)[0]["state"] == "1" and parameter_list[0]["state"] == "1") else "0"
            
            # Check if sensor already exists (shouldn't, but double check)
            sensor_exists = False
            for sensor in sensor_list:
                if sensor_custom_id == sensor["sensor_id"]:
                    sensor_exists = True
                    break
            
            if not sensor_exists:
                id_sensor = generalFunction.GenerateId.generateIdNearon("sensor", "sensor-list")
                calibrate = "0"
                formula = "0"
                latest_oid = SensorListDB.selectLatestOidByGroup(group_id)
                if latest_oid[0]["oid"] == None:
                    latest_oid = 1
                else:
                    latest_oid = int(latest_oid[0]["oid"]) + 1
                state = SensorListDB.insert(id_sensor, sensor_custom_id, latest_oid, group_id, sensor_name,
                                            calibrate, formula, oid_tipe, monitoring, log, state_sensor)
                if str(state) == "1":
                    SensorListDB.updateUnitById(id_sensor, unit)
                    OidSensorFunction.createSensorOid()
                else:
                    result = {"state": "0", "message": f"Failed to add sensor {sensor_name}. There was an issue - failed add database"}
                    return result

        if len(devices_to_add) > 0:
            ModbusFunction.addSensorParameterList(parameter_id)

        return result


    def updateActuatorListByParameter(parameter_id, last_modbus_device_id, last_custom_id, old_parameter_list, by_device=False):
        # get all needed data
        parameter_list = ModbusParameterDB.selectById(parameter_id)
        # Check if parameter type is for actuator (type 1 or 2)
        if int(parameter_list[0]["type"]) == 0:
            return {"state": "1", "message": "Parameter is Read Only, no actuator needed"}
        
        current_device_list = ModbusFunction.convertModbusDeviceId(parameter_list[0]["modbus_device_id"])
        last_device_list = ModbusFunction.convertModbusDeviceId(last_modbus_device_id)
        
        modbus_type = ModbusDeviceDB.selectById(current_device_list[0])[0]["type"]
        if str(modbus_type) == "0":
            group_id = ActuatorGroupDB.selectByName("Modbus RTU")[0]["id"]
        else:
            group_id = ActuatorGroupDB.selectByName("Modbus TCP")[0]["id"]

        # get all actuator list
        actuator_list = ActuatorListDB.selectByActuatorGroupFull(group_id)

        # Find devices to add (in current but not in last)
        devices_to_add = [d for d in current_device_list if d not in last_device_list]
        
        # Find devices to remove (in last but not in current)
        devices_to_remove = [d for d in last_device_list if d not in current_device_list]
        
        # Find devices to update (in both lists)
        devices_to_update = [d for d in current_device_list if d in last_device_list]

        result = {"state": "1", "message": "Actuator List Updated successfully!"}
        if by_device:
            devices_to_remove = []
            devices_to_add = []

        # Remove actuators for removed devices
        for device_id in devices_to_remove:
            device_name = ModbusDeviceDB.selectById(device_id)[0]["name"]
            actuator_custom_id = ModbusFunction.generateModbusCustomId(device_id, last_custom_id, parameter_list=old_parameter_list)
            
            # Find and delete actuator
            for actuator in actuator_list:
                if actuator_custom_id == actuator["actuator_custom_id"]:
                    ModbusFunction.deleteActuatorParameterList(actuator["id"])
                    ActuatorListDB.deleteOne(actuator["id"])
                    break

        # Update existing actuators for all current devices
        # This handles cases where parameter name, custom_id, or other fields changed
        for device_id in current_device_list:
            device_name = ModbusDeviceDB.selectById(device_id)[0]["name"]
            last_actuator_custom_id = ModbusFunction.generateModbusCustomId(device_id, last_custom_id, parameter_list=old_parameter_list)
            
            # Find and update actuator with new parameter data
            for actuator in actuator_list:
                if last_actuator_custom_id == actuator["actuator_custom_id"]:
                    actuator_name = ModbusFunction.generateModbusName(device_name, parameter_list[0]["name"])
                    actuator_custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_list[0]["custom_id"])
                    type_actuator = int(parameter_list[0]["type_control"]) - 1
                    state_actuator = "1" if (ModbusDeviceDB.selectById(device_id)[0]["state"] == "1" and parameter_list[0]["state"] == "1") else "0"
                    
                    # Update actuator with latest parameter data
                    ActuatorListDB.update(group_id, actuator_name, actuator_custom_id, type_actuator, state_actuator, actuator["id"])
                    break

        if len(devices_to_update) > 0:
            ModbusFunction.updateActuatorParameterList(parameter_id)

        # Add new actuators for new devices
        for device_id in devices_to_add:
            device_name = ModbusDeviceDB.selectById(device_id)[0]["name"]
            actuator_custom_id = ModbusFunction.generateModbusCustomId(device_id, parameter_list[0]["custom_id"])
            actuator_name = ModbusFunction.generateModbusName(device_name, parameter_list[0]["name"])
            type_actuator = int(parameter_list[0]["type_control"]) - 1
            state_actuator = "1" if (ModbusDeviceDB.selectById(device_id)[0]["state"] == "1" and parameter_list[0]["state"] == "1") else "0"
            
            # Check if actuator already exists (shouldn't, but double check)
            actuator_exists = False
            for actuator in actuator_list:
                if actuator_custom_id == actuator["actuator_custom_id"]:
                    actuator_exists = True
                    break
            
            if not actuator_exists:
                id_actuator = generalFunction.GenerateId.generateIdNearon("actuator", "actuator-list")
                state = ActuatorListDB.insert(id_actuator, group_id, actuator_name, actuator_custom_id, type_actuator, state_actuator)
                if str(state) != "1":
                    result = {"state": "0", "message": f"Failed to add actuator {actuator_name}. There was an issue - failed add database"}
                    return result

        if len(devices_to_add) > 0:
            ModbusFunction.addActuatorParameterList(parameter_id)

        return result


    def deleteSensorListByParameter(parameter_id, parameter_list=None, last_custom_id=None, last_modbus_device_id=None):
        # get all needed data
        if parameter_list is None:
            parameter_list = ModbusParameterDB.selectById(parameter_id)    
        if len(parameter_list) == 0:
            return {"state": "0", "message": "Parameter not found"}
        
        device_list = ModbusFunction.convertModbusDeviceId(parameter_list[0]["modbus_device_id"])
        device_list = ModbusFunction.convertModbusDeviceId(last_modbus_device_id) if last_modbus_device_id is not None else device_list
        
        if len(device_list) == 0:
            return {"state": "1", "message": "No devices found for this parameter"}
        
        # Get modbus type from first device
        device_data = ModbusDeviceDB.selectById(device_list[0])
        if len(device_data) == 0:
            return {"state": "0", "message": "Device not found"}
        
        modbus_type = device_data[0]["type"]
        if str(modbus_type) == "0":
            group_id = SensorGroupDB.selectByName("Modbus RTU")[0]["id"]
        else:
            group_id = SensorGroupDB.selectByName("Modbus TCP")[0]["id"]

        # get all sensor list
        sensor_list = SensorListDB.selectByGroupFull(group_id)

        # Delete sensors for all devices in this parameter
        deleted_count = 0
        for device_id in device_list:
            device_data = ModbusDeviceDB.selectById(device_id)
            if len(device_data) == 0:
                continue  # Skip if device not found
            
            device_name = device_data[0]["name"]
            custom_id = last_custom_id if last_custom_id is not None else parameter_list[0]["custom_id"]
            sensor_custom_id = ModbusFunction.generateModbusCustomId(device_id, custom_id, device_list=device_list)
            # Find and delete sensor
            for sensor in sensor_list:
                if sensor_custom_id == sensor["sensor_id"]:
                    SensorListDB.deleteOne(sensor["id"])
                    ModbusFunction.deleteSensorParameterList(sensor["id"])
                    deleted_count += 1
                    break

        # Recreate OID after deletion
        if deleted_count > 0:
            OidSensorFunction.createSensorOid()

        result = {"state": "1", "message": f"Deleted {deleted_count} sensor(s) for parameter"}
        return result
        

    def deleteActuatorListByParameter(parameter_id, parameter_list=None, last_custom_id=None, last_modbus_device_id=None):
        # get all needed data
        if parameter_list is None:
            parameter_list = ModbusParameterDB.selectById(parameter_id)    
        if len(parameter_list) == 0:
            return {"state": "0", "message": "Parameter not found"}

        device_list = ModbusFunction.convertModbusDeviceId(parameter_list[0]["modbus_device_id"])
        device_list = ModbusFunction.convertModbusDeviceId(last_modbus_device_id) if last_modbus_device_id is not None else device_list

        if len(device_list) == 0:
            return {"state": "1", "message": "No devices found for this parameter"}
        
        # Get modbus type from first device
        device_data = ModbusDeviceDB.selectById(device_list[0])
        if len(device_data) == 0:
            return {"state": "0", "message": "Device not found"}
        
        modbus_type = device_data[0]["type"]
        if str(modbus_type) == "0":
            group_id = ActuatorGroupDB.selectByName("Modbus RTU")[0]["id"]
        else:
            group_id = ActuatorGroupDB.selectByName("Modbus TCP")[0]["id"]

        # get all actuator list
        actuator_list = ActuatorListDB.selectByActuatorGroupFull(group_id)

        # Delete actuators for all devices in this parameter
        deleted_count = 0
        for device_id in device_list:
            device_data = ModbusDeviceDB.selectById(device_id)
            if len(device_data) == 0:
                continue  # Skip if device not found
            
            device_name = device_data[0]["name"]
            custom_id = last_custom_id if last_custom_id is not None else parameter_list[0]["custom_id"]
            actuator_custom_id = ModbusFunction.generateModbusCustomId(device_id, custom_id, device_list=device_list)
            
            # Find and delete actuator
            for actuator in actuator_list:
                if actuator_custom_id == actuator["actuator_custom_id"]:
                    ModbusFunction.deleteActuatorParameterList(actuator["id"])
                    ActuatorListDB.deleteOne(actuator["id"])
                    deleted_count += 1
                    break

        result = {"state": "1", "message": f"Deleted {deleted_count} actuator(s) for parameter"}
        return result


    def generateModbusName(device_name, parameter_name):
        return f"{device_name} - {parameter_name}"

    
    def generateModbusCustomId(device_id, parameter_name=None, parameter_list=None, device_list=None):
        # Convert "SHT-20" "Temp" to "sht20Temp"
        # Remove non-alphanumeric characters, convert to camelCase
        
        # get device index
        if parameter_list is None:
            parameter_list = ModbusParameterDB.selectByDeviceId(device_id)
        
        if device_list is None:
            device_list = ModbusFunction.convertModbusDeviceId(parameter_list[0]["modbus_device_id"])
        else:
            device_list = ModbusFunction.convertModbusDeviceId(device_list)
        if len(device_list) == 0:
            return ""

        if device_id not in device_list:
            return ""
            
        if parameter_name is None:
            parameter_name = parameter_list[0]["custom_id"]

        index_device = device_list.index(device_id) + 1
        
        # Process parameter_name: capitalize first letter, lowercase rest
        # if parameter_name:
        #     param_clean = parameter_name.strip()
        #     param_clean = param_clean[0].upper() + param_clean[1:] if len(param_clean) > 0 else ''
        # else:
        #     param_clean = ''
        
        # Combine: device_name (all lowercase) + parameter_name (camelCase)
        result = f"{parameter_name}{index_device}"
        
        return result


    def rearrangeSensorandActuatorList():
        modbus_device_list = ModbusDeviceDB.select()
        group_list = ["Modbus RTU", "Modbus TCP"]
        for group in group_list:
            oid_number = 1
            print(f"OID_NUMBER: {oid_number}")
            sensor_group_id = SensorGroupDB.selectByName(group)[0]["id"]
            actuator_group_id = ActuatorGroupDB.selectByName(group)[0]["id"]
            sensor_list = SensorListDB.selectByGroupFull(sensor_group_id)
            # get list of sensor custom id from sensor list
            sensor_custom_id_list = []
            for sensor in sensor_list:
                sensor_custom_id_list.append(sensor["sensor_id"])
            actuator_list = ActuatorListDB.selectByActuatorGroupFull(actuator_group_id)
            # get list of actuator custom id from actuator list
            actuator_custom_id_list = []
            for actuator in actuator_list:
                actuator_custom_id_list.append(actuator["actuator_custom_id"])
            sensor_custom_id_list_by_group = []
            actuator_custom_id_list_by_group = []
            for modbus_device in modbus_device_list:
                parameter_list = ModbusParameterDB.selectByDeviceId(modbus_device["id"])
                if len(parameter_list) == 0:
                    continue
                sensor_custom_id = []
                actuator_custom_id = []
                for parameter in parameter_list:
                    if parameter["type"] == 0 or parameter["type"] == 2:
                        custom_id = ModbusFunction.generateModbusCustomId(modbus_device["id"], parameter["custom_id"])
                        sensor_custom_id.append(custom_id)
                    if parameter["type"] == 1 or parameter["type"] == 2:
                        custom_id = ModbusFunction.generateModbusCustomId(modbus_device["id"], parameter["custom_id"])
                        actuator_custom_id.append(custom_id)
                sensor_custom_id_list_by_group.append(sensor_custom_id)
                actuator_custom_id_list_by_group.append(actuator_custom_id)

            for sensor_custom_id in sensor_custom_id_list_by_group:
                if len(sensor_custom_id) == 0:
                    continue
                sensor_custom_id = list(set(sensor_custom_id) & set(sensor_custom_id_list))
                for sensor in sensor_custom_id:
                    print(f"SENSOR_CUSTOM_ID: {sensor}")
                    print(f"OID_NUMBER SENSOR: {oid_number}")
                    SensorListDB.updateOidBySensorId(sensor, oid_number)
                    oid_number = oid_number + 1
            for actuator_custom_id in actuator_custom_id_list_by_group:
                if len(actuator_custom_id) == 0:
                    continue
                actuator_custom_id = list(set(actuator_custom_id) & set(actuator_custom_id_list))
                for actuator in actuator_custom_id:
                    ActuatorListDB.updateCreatedAtByActuatorCustomId(actuator)
        OidSensorFunction.createSensorOid()


    def convertModbusDeviceId(modbus_device_id):
        # Convert bytes to string if needed
        if isinstance(modbus_device_id, bytes):
            modbus_device_id = modbus_device_id.decode('utf-8')
        # Convert list to string if needed
        if isinstance(modbus_device_id, list):
            # Clean list items if they contain unwanted characters
            cleaned_list = []
            for item in modbus_device_id:
                if isinstance(item, bytes):
                    item = item.decode('utf-8')
                item = str(item).strip()
                # Remove b" and " from string
                item = item.replace('b"', '').replace('"', '').replace("'", "").strip()
                if item:
                    cleaned_list.append(item)
            return cleaned_list
        
        # Convert string to list
        if isinstance(modbus_device_id, str):
            # Remove brackets and quotes
            modbus_device_id = modbus_device_id.replace("[", "").replace("]", "")
            # Remove b" prefix and quotes
            modbus_device_id = modbus_device_id.replace('b"', '').replace('"', '')
            # Remove single quotes and spaces
            modbus_device_id = modbus_device_id.replace("'", "").replace(" ", "")
            # Split by comma
            device_list = modbus_device_id.split(",")
            # Clean each item
            cleaned_list = []
            for item in device_list:
                item = item.strip()
                if item:
                    cleaned_list.append(item)
            return cleaned_list
        
        return []


    def addSensorParameterList(modbus_parameter_id):
        sensor_custom_id_list = []
        modbus_parameter = ModbusParameterDB.selectById(modbus_parameter_id)
        if len(modbus_parameter) == 0:
            return {"state": "0", "message": "Parameter not found"}
        device_list = ModbusFunction.convertModbusDeviceId(modbus_parameter[0]["modbus_device_id"])
        for device_id in device_list:
            modbus_device = ModbusDeviceDB.selectById(device_id)
            if len(modbus_device) == 0:
                continue

            port = modbus_device[0]["port"]
            ip = modbus_device[0]["ip"]
            if "N/A" not in ip:
                port = f"{ip}:{port}"
            slave_id = modbus_device[0]["slave_id"]
            type = modbus_device[0]["type"]

            sensor_custom_id = ModbusFunction.generateModbusCustomId(device_id, modbus_parameter[0]["custom_id"], device_list=device_list)
            if sensor_custom_id == "":
                continue

            sensor_id = SensorListDB.selectOne(sensor_custom_id)
            if len(sensor_id) == 0:
                continue

            sensor_id = sensor_id[0]["id"]
            is_parameter_exist = SensorParameterListDB.selectBySensorId(sensor_id)
            if len(is_parameter_exist) > 0:
                continue

            function_code = modbus_parameter[0]["function_code"]
            address_type = modbus_parameter[0]["address_type"]
            address_mode = modbus_parameter[0]["address_mode"]
            address = modbus_parameter[0]["address"]
            length = modbus_parameter[0]["length"]
            divider = modbus_parameter[0]["divider"]
            
            data = {
                "custom_id": sensor_custom_id,
                "port": port,
                "baudrate": 9600,
                "slave_id": slave_id,
                "type": type,
                "function_code": function_code,
                "address_type": address_type,
                "address_mode": address_mode,
                "address": address,
                "length": length,
                "divider": divider,
            }
            sensor_custom_id_list.append(data)
        
        for data in sensor_custom_id_list:
            # Get actual sensor_id from sensorListDB using custom_id
            sensor_data = SensorListDB.selectOne(data["custom_id"])
            if len(sensor_data) == 0:
                continue  # Skip if sensor not found
            
            actual_sensor_id = sensor_data[0]["id"]
            
            SensorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("sensor", "parameter-list"), 
                                        actual_sensor_id, "Port", "port", data["port"])
            SensorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("sensor", "parameter-list"), 
                                        actual_sensor_id, "Baudrate", "baudrate", data["baudrate"])
            SensorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("sensor", "parameter-list"), 
                                        actual_sensor_id, "Slave ID", "slave_id", data["slave_id"])
            SensorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("sensor", "parameter-list"), 
                                        actual_sensor_id, "Type", "type", data["type"])
            SensorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("sensor", "parameter-list"), 
                                        actual_sensor_id, "Function Code", "function_code", data["function_code"])
            SensorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("sensor", "parameter-list"), 
                                        actual_sensor_id, "Address Type", "address_type", data["address_type"])
            SensorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("sensor", "parameter-list"), 
                                        actual_sensor_id, "Address Mode", "address_mode", data["address_mode"])
            SensorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("sensor", "parameter-list"), 
                                        actual_sensor_id, "Address", "address", data["address"])
            SensorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("sensor", "parameter-list"), 
                                        actual_sensor_id, "Length", "length", data["length"])
            SensorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("sensor", "parameter-list"), 
                                        actual_sensor_id, "Divider", "divider", data["divider"])


    def updateSensorParameterList(modbus_parameter_id):
        sensor_custom_id_list = []
        modbus_parameter = ModbusParameterDB.selectById(modbus_parameter_id)
        if len(modbus_parameter) == 0:
            return {"state": "0", "message": "Parameter not found"}
        device_list = ModbusFunction.convertModbusDeviceId(modbus_parameter[0]["modbus_device_id"])
        for device_id in device_list:
            modbus_device = ModbusDeviceDB.selectById(device_id)
            if len(modbus_device) == 0:
                continue

            port = modbus_device[0]["port"]
            ip = modbus_device[0]["ip"]
            if "N/A" not in ip:
                port = f"{ip}:{port}"
            slave_id = modbus_device[0]["slave_id"]
            type = modbus_device[0]["type"]

            sensor_custom_id = ModbusFunction.generateModbusCustomId(device_id, modbus_parameter[0]["custom_id"], device_list=device_list)
            if sensor_custom_id == "":
                continue

            function_code = modbus_parameter[0]["function_code"]
            address_type = modbus_parameter[0]["address_type"]
            address_mode = modbus_parameter[0]["address_mode"]
            address = modbus_parameter[0]["address"]
            length = modbus_parameter[0]["length"]
            divider = modbus_parameter[0]["divider"]
            
            data = {
                "custom_id": sensor_custom_id,
                "port": port,
                "baudrate": 9600,
                "slave_id": slave_id,
                "type": type,
                "function_code": function_code,
                "address_type": address_type,
                "address_mode": address_mode,
                "address": address,
                "length": length,
                "divider": divider,
            }
            sensor_custom_id_list.append(data)
        
        for data in sensor_custom_id_list:
            # Get actual sensor_id from sensorListDB using custom_id
            sensor_data = SensorListDB.selectOne(data["custom_id"])
            if len(sensor_data) == 0:
                continue  # Skip if sensor not found
            
            actual_sensor_id = sensor_data[0]["id"]
            
            SensorParameterListDB.updateValueById(actual_sensor_id, "port", data["port"])
            SensorParameterListDB.updateValueById(actual_sensor_id, "baudrate", data["baudrate"])
            SensorParameterListDB.updateValueById(actual_sensor_id, "slave_id", data["slave_id"])
            SensorParameterListDB.updateValueById(actual_sensor_id, "type", data["type"])
            SensorParameterListDB.updateValueById(actual_sensor_id, "function_code", data["function_code"])
            SensorParameterListDB.updateValueById(actual_sensor_id, "address_type", data["address_type"])
            SensorParameterListDB.updateValueById(actual_sensor_id, "address_mode", data["address_mode"])
            SensorParameterListDB.updateValueById(actual_sensor_id, "address", data["address"])
            SensorParameterListDB.updateValueById(actual_sensor_id, "length", data["length"])
            SensorParameterListDB.updateValueById(actual_sensor_id, "divider", data["divider"])


    def deleteSensorParameterList(sensor_id):
        parameter_list = SensorParameterListDB.selectBySensorId(sensor_id)
        for parameter in parameter_list:
            SensorParameterListDB.deleteOne(parameter["id"])
        return {"state": "1", "message": "Sensor parameter list deleted successfully"}


    def addActuatorParameterList(modbus_parameter_id):
        actuator_custom_id_list = []
        modbus_parameter = ModbusParameterDB.selectById(modbus_parameter_id)
        if len(modbus_parameter) == 0:
            return {"state": "0", "message": "Parameter not found"}
        
        # Check if parameter type is for actuator (type 1 or 2)
        if int(modbus_parameter[0]["type"]) == 0:
            return {"state": "1", "message": "Parameter is Read Only, no actuator parameter needed"}
        
        device_list = ModbusFunction.convertModbusDeviceId(modbus_parameter[0]["modbus_device_id"])
        for device_id in device_list:
            modbus_device = ModbusDeviceDB.selectById(device_id)
            if len(modbus_device) == 0:
                continue

            port = modbus_device[0]["port"]
            ip = modbus_device[0]["ip"]
            if "N/A" not in ip:
                port = f"{ip}:{port}"
            slave_id = modbus_device[0]["slave_id"]
            type = modbus_device[0]["type"]

            actuator_custom_id = ModbusFunction.generateModbusCustomId(device_id, modbus_parameter[0]["custom_id"], device_list=device_list)
            if actuator_custom_id == "":
                continue

            actuator_id = ActuatorListDB.selectByActId(actuator_custom_id)
            if len(actuator_id) == 0:
                continue

            actuator_id = actuator_id[0]["id"]
            is_parameter_exist = ActuatorParameterListDB.selectByActuatorListFull(actuator_id)
            if len(is_parameter_exist) > 0:
                continue

            function_code = modbus_parameter[0]["function_code"]
            address_type = modbus_parameter[0]["address_type"]
            address_mode = modbus_parameter[0]["address_mode"]
            address = modbus_parameter[0]["address"]
            length = modbus_parameter[0]["length"]
            divider = modbus_parameter[0]["divider"]
            
            data = {
                "custom_id": actuator_custom_id,
                "port": port,
                "baudrate": 9600,
                "slave_id": slave_id,
                "type": type,
                "function_code": function_code,
                "address_type": address_type,
                "address_mode": address_mode,
                "address": address,
                "length": length,
                "divider": divider,
            }
            actuator_custom_id_list.append(data)
        
        for data in actuator_custom_id_list:
            # Get actual actuator_id from actuatorListDB using custom_id
            actuator_data = ActuatorListDB.selectByActId(data["custom_id"])
            if len(actuator_data) == 0:
                continue  # Skip if actuator not found
            
            actual_actuator_id = actuator_data[0]["id"]
            
            ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                        actual_actuator_id, "Port", "port", data["port"])
            ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                        actual_actuator_id, "Baudrate", "baudrate", data["baudrate"])
            ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                        actual_actuator_id, "Slave ID", "slave_id", data["slave_id"])
            ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                        actual_actuator_id, "Type", "type", data["type"])
            ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                        actual_actuator_id, "Function Code", "function_code", data["function_code"])
            ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                        actual_actuator_id, "Address Type", "address_type", data["address_type"])
            ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                        actual_actuator_id, "Address Mode", "address_mode", data["address_mode"])
            ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                        actual_actuator_id, "Address", "address", data["address"])
            ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                        actual_actuator_id, "Length", "length", data["length"])
            ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                        actual_actuator_id, "Divider", "divider", data["divider"])


    def updateActuatorParameterList(modbus_parameter_id):
        actuator_custom_id_list = []
        modbus_parameter = ModbusParameterDB.selectById(modbus_parameter_id)
        if len(modbus_parameter) == 0:
            return {"state": "0", "message": "Parameter not found"}
        
        # Check if parameter type is for actuator (type 1 or 2)
        if int(modbus_parameter[0]["type"]) == 0:
            return {"state": "1", "message": "Parameter is Read Only, no actuator parameter to update"}
        
        device_list = ModbusFunction.convertModbusDeviceId(modbus_parameter[0]["modbus_device_id"])
        for device_id in device_list:
            modbus_device = ModbusDeviceDB.selectById(device_id)
            if len(modbus_device) == 0:
                continue

            port = modbus_device[0]["port"]
            ip = modbus_device[0]["ip"]
            if "N/A" not in ip:
                port = f"{ip}:{port}"
            slave_id = modbus_device[0]["slave_id"]
            type = modbus_device[0]["type"]

            actuator_custom_id = ModbusFunction.generateModbusCustomId(device_id, modbus_parameter[0]["custom_id"], device_list=device_list)
            if actuator_custom_id == "":
                continue

            function_code = modbus_parameter[0]["function_code"]
            address_type = modbus_parameter[0]["address_type"]
            address_mode = modbus_parameter[0]["address_mode"]
            address = modbus_parameter[0]["address"]
            length = modbus_parameter[0]["length"]
            divider = modbus_parameter[0]["divider"]
            
            data = {
                "custom_id": actuator_custom_id,
                "port": port,
                "baudrate": 9600,
                "slave_id": slave_id,
                "type": type,
                "function_code": function_code,
                "address_type": address_type,
                "address_mode": address_mode,
                "address": address,
                "length": length,
                "divider": divider,
            }
            actuator_custom_id_list.append(data)
        
        for data in actuator_custom_id_list:
            # Get actual actuator_id from actuatorListDB using custom_id
            actuator_data = ActuatorListDB.selectByActId(data["custom_id"])
            if len(actuator_data) == 0:
                continue  # Skip if actuator not found
            
            actual_actuator_id = actuator_data[0]["id"]
            
            # Update or insert parameter list
            # Check if parameter exists, if not insert, if exists update
            for param_name, param_key in [("Port", "port"), ("Baudrate", "baudrate"), ("Slave ID", "slave_id"), 
                                         ("Type", "type"), ("Function Code", "function_code"), 
                                         ("Address Type", "address_type"), ("Address Mode", "address_mode"),
                                         ("Address", "address"), ("Length", "length"), ("Divider", "divider")]:
                existing_param = ActuatorParameterListDB.selectByActuatorParameter(actual_actuator_id, param_key)
                if len(existing_param) > 0:
                    # Update existing parameter
                    ActuatorParameterListDB.update(actual_actuator_id, param_name, param_key, data[param_key], existing_param[0]["id"])
                else:
                    # Insert new parameter
                    ActuatorParameterListDB.insert(generalFunction.GenerateId.generateIdNearon("actuator", "actuator-parameter-list"), 
                                                  actual_actuator_id, param_name, param_key, data[param_key])


    def deleteActuatorParameterList(actuator_id):
        parameter_list = ActuatorParameterListDB.selectByActuatorListFull(actuator_id)
        for parameter in parameter_list:
            ActuatorParameterListDB.deleteOne(parameter["id"])
        return {"state": "1", "message": "Actuator parameter list deleted successfully"}


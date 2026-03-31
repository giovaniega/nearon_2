import json 
import sys

sys.path.append("/home/connex/project/database")
from query_project_db import (ModbusParameterDB, ModbusDeviceDB, SensorListDB, SensorGroupDB, SensorParameterListDB, 
                              ActuatorListDB, ActuatorGroupDB, ActuatorParameterListDB)
sys.path.append("/home/connex/project/function")
from generalFunction import generalFunction
from modbus_function import ModbusFunction


class SettingModbus():
    class Device():
        def insert(number, name, type, ip, port, slave_id, state):
            try:
                status, result = SettingModbus.Device.__checkDuplicate(name, number, slave_id, ip, port)
                if status == "0":
                    return result

                else:
                    if not state: state = "0"
                    
                    device_id = generalFunction.GenerateId.generateIdNearon("modbus", "modbus-device")
                    status = ModbusDeviceDB.insert(device_id, number, name, type, ip, port, slave_id, state)

                    if str(status) == '1':
                        ####################################### Sync Sensor and Actuator #######################################
                        check_sensor_group = ModbusFunction.checkSensorGroup(type)
                        if check_sensor_group["state"] == "0":
                            return check_sensor_group

                        check_actuator_group = ModbusFunction.checkActuatorGroup(type)
                        if check_actuator_group["state"] == "0":
                            return check_actuator_group
                        ####################################### Sync Sensor and Actuator #######################################
                        result = {"state": status, "message": "Modbus Device Added successfully!"}
                        return json.dumps(result)

                    else:
                        result = {"state": status, "message": f"Failed to Add Modbus Device {name}. There was an issue - failed add database"}
                        return json.dumps(result)
                
            except Exception as e:
                result = {'state': '0', 'message': f'Failed to Add Modbus Device {name}. There was an issue - {str(e)}'}
                return json.dumps(result)
                    
                    
        def update(device_id, number, name, type, ip, port, slave_id, state, 
                   last_number, last_name, last_ip, last_port, last_slave_id):
            try:
                dup_name = name if name != last_name else None #skip check if name is the same
                dup_number = number if number != last_number else None #skip check if number is the same
                dup_ip = ip
                dup_port = port
                dup_slave_id = slave_id if slave_id != last_slave_id else None #skip check if slave_id is the same
                # force slave_id to last_slave_id if ip or port is changed
                if ip != last_ip or port != last_port:
                    dup_slave_id = last_slave_id
                
                status, result = SettingModbus.Device.__checkDuplicate(dup_name, dup_number, dup_slave_id, dup_ip, dup_port)
                if status == "0":
                    return result

                else:
                    if not state: state = "0"

                    status = ModbusDeviceDB.update(device_id, number, name, type, ip, port, slave_id, state)

                    if str(status) == '1':
                        ####################################### Sync Sensor and Actuator #######################################
                        check_sensor_group = ModbusFunction.checkSensorGroup(type)
                        if check_sensor_group["state"] == "0":
                            return check_sensor_group

                        check_actuator_group = ModbusFunction.checkActuatorGroup(type)
                        if check_actuator_group["state"] == "0":
                            return check_actuator_group

                        ModbusFunction.updateSensorListByDevice(device_id, last_name, name, type)
                        ModbusFunction.updateActuatorListByDevice(device_id, last_name, name, type)
                        ####################################### Sync Sensor and Actuator #######################################

                        result = {"state": status, "message": "Modbus Device Updated successfully!"}
                        return json.dumps(result)
                    
                    else:
                        result = {"state": status, "message": f"Failed to Update Modbus Device {name}. There was an issue - failed update database"}
                        return json.dumps(result)
                
            except Exception as e:
                result = {'state': '0', 'message': f'Failed to Update Modbus device {name}. There was an issue - {str(e)}'}
                return json.dumps(result)
        

        def delete(id, name):
            try:
                type = ModbusDeviceDB.selectById(id)[0]["type"]
                name = ModbusDeviceDB.selectById(id)[0]["name"]

                result = ModbusFunction.checkSensorGroup(type)
                if result["state"] == "0":
                    return json.dumps(result)

                result = ModbusFunction.checkActuatorGroup(type)
                if result["state"] == "0":
                    return json.dumps(result)

                status = ModbusDeviceDB.deleteById(id)
                if str(status) == '1':
                        ####################################### Sync Sensor and Actuator #######################################
                        old_parameter_list = ModbusParameterDB.selectByDeviceId(id)
                        ModbusFunction.deleteSensorListByDevice(id, name, str(type))
                        ModbusFunction.deleteActuatorListByDevice(id, name, str(type))
                        ModbusFunction.deleteParameterListByDevice(id)

                        if len(old_parameter_list) != 0:
                            for old_parameter in old_parameter_list:
                                parameter_id = old_parameter["id"]
                                parameter_list = ModbusParameterDB.selectById(parameter_id)
                                for parameter in parameter_list:
                                    last_modbus_device_id = id
                                    last_custom_id = parameter["custom_id"]
                                    type = parameter["type"]
                                    if str(type) == "0" or str(type) == "2":
                                        result = ModbusFunction.updateSensorListByParameter(parameter["id"], last_modbus_device_id, last_custom_id, old_parameter_list, True)
                                        if result["state"] == "0":
                                            return json.dumps(result)
                                    if str(type) == "1" or str(type) == "2":
                                        result = ModbusFunction.updateActuatorListByParameter(parameter["id"], last_modbus_device_id, last_custom_id, old_parameter_list, True)
                                        if result["state"] == "0":
                                            return json.dumps(result)
                                    if result["state"] == "0":
                                        return json.dumps(result)
                            # RtuFunction.updateActuatorListByParameter(parameter["id"], last_modbus_device_id, last_custom_id, old_parameter_list)
                        ####################################### Sync Sensor and Actuator #######################################

                        result = {"state": status, "message": f"Modbus Device {name} has been deleted!"}
                        return json.dumps(result)

                else:
                    result = {"state": status, "message": f"Failed to Delete Modbus Device {name}. There was an issue - failed delete database"}
                    return json.dumps(result)
            
            except Exception as e:
                result = {"state": "0", "message": f"Modbus Device {name} failed to delete, there was an issue - {e}"}
                return json.dumps(result)


        def __checkDuplicate(name, number, slave_id, ip, port):
            check_number = ModbusDeviceDB.selectByNumber(number)
            check_slaveid = ModbusDeviceDB.selectBySlaveid(slave_id)
            check_name = ModbusDeviceDB.selectByName(name)
            status = "1"

            # Check is slave_id is same in same port
            type_modbus_rtu = []
            type_modbus_tcp = []
            for item in check_slaveid:
                if item['type'] == 0:
                    type_modbus_rtu.append(item)
                else:
                    type_modbus_tcp.append(item)

            # Check is slave_id in modbus rtu type is same in same port
            if len(type_modbus_rtu) != 0:
                for item in type_modbus_rtu:
                    if item["port"] == port:
                        status = "0"
                        result = {
                            "state": "2", 
                            "message": (f"Modbus RTU Device Slave Id {slave_id} All Ready Exist in same port "
                                        f"-> Port {item['port']}")
                            }
                        return status, json.dumps(result)

            # Check is slave_id in modbus tcp type is same in same port and ip
            if len(type_modbus_tcp) != 0:
                for item in type_modbus_tcp:
                    if item["port"] == port and item["ip"] == ip:
                        status = "0"
                        result = {
                            "state": "2", 
                            "message": (f"Modbus TCP Device Slave Id {slave_id} All Ready Exist in same IP & port "
                                        f"-> {item['ip']}:{item['port']}")}
                        return status, json.dumps(result)

            # Check is number is same
            if len(check_number) != 0:
                status = "0"
                result = {
                    "state": "2", 
                    "message": f"Modbus Device Number {number} All Ready Exist"
                }
                return status, json.dumps(result)

            elif len(check_name) != 0:
                status = "0"
                result = {
                    "state": "2", 
                    "message": f"Modbus Device Name {name} All Ready Exist"
                }
                return status, json.dumps(result)

            result = {"state": status, "message": "Modbus Device Check Duplicate Passed!"}
            return status, json.dumps(result)

    
    class Parameter():
        def insert(name, modbus_device_id, custom_id, function_code, address_type, address_mode, address, length, datatype, divider, type_parameter, type_control, unit, monitoring, log, state):
            try:
                
                status, result = SettingModbus.Parameter.__checkDuplicate("0", name, modbus_device_id, custom_id, address, function_code)
                if status == "0":
                    return result
                
                else:
                    if not state: state = "0"

                    if type_parameter == 0 :
                        type_control = 0
                
                    elif type_parameter == 1:
                        monitoring = 0
                        log = 0
                        unit = '#'
                        datatype = 0
                    
                    modbus_parameter_id = generalFunction.GenerateId.generateIdNearon("modbus", "modbus-parameter")
                    print(f"modbus_parameter_id: {modbus_parameter_id}")
                    status = ModbusParameterDB.insert(modbus_parameter_id, str(modbus_device_id), name, custom_id, function_code, address_type, address_mode, address, length, datatype, divider, 
                                                    type_parameter, type_control, unit, monitoring, log, state)
                    print(f"status: {status}")
                    
                    if str(status) == '1':
                        ####################################### Sync Sensor and Actuator #######################################
                        modbus_device_id_list = SettingModbus.Parameter.__convertModbusDeviceId(modbus_device_id)
                        modbus_type = ModbusDeviceDB.selectById(modbus_device_id_list[0])[0]["type"]
                        result = ModbusFunction.checkSensorGroup(modbus_type)
                        if result["state"] == "0":
                            return json.dumps(result)

                        result = ModbusFunction.checkActuatorGroup(modbus_type)
                        if result["state"] == "0":
                            return json.dumps(result)

                        # 
                        if int(type_parameter) == 0 or int(type_parameter) == 2:
                            result = ModbusFunction.checkSensorListByParameter(modbus_parameter_id)
                            if result["state"] == "0":
                                return json.dumps(result)
                        if int(type_parameter) == 1 or int(type_parameter) == 2:
                            result = ModbusFunction.checkActuatorListByParameter(modbus_parameter_id)
                            if result["state"] == "0":
                                return json.dumps(result)
                        
                        ModbusFunction.rearrangeSensorandActuatorList()
                        ####################################### Sync Sensor and Actuator #######################################
                        result = {"state": status, "message": "Modbus Parameter Added successfully!"}
                        return json.dumps(result)
                    
                    else:
                        result = {"state": status, "message": f"Failed to Add Modbus Parameter {name}. There was an issue - failed add database"}
                        return json.dumps(result)
                
            except Exception as e:
                result = {"state": "0", "message": f"Failed to Add Modbus Parameter {name}. There was an issue - {str(e)}"}
                return json.dumps(result)
    

        def update(id, modbus_device_id, name, custom_id, function_code, address_type, address_mode,
                    address, length, datatype, divider, type_parameter, type_control, unit, monitoring, log, 
                    state, last_name, last_custom_id, last_address, last_modbus_device_id, last_type_parameter):
            try:
                modbus_device_id_dup = []
                for item in modbus_device_id:
                    if item not in last_modbus_device_id:
                        modbus_device_id_dup.append(item)
                modbus_device_id_dup = str(modbus_device_id_dup)

                if len(modbus_device_id_dup) == 0:
                    custom_id_dup = custom_id if custom_id != last_custom_id else None
                    address_dup = address if address != last_address else None
                    function_code_dup = function_code if function_code != last_function_code else None
                else:
                    custom_id_dup = custom_id
                    address_dup = address
                    function_code_dup = function_code

                name_dup = name if name != last_name else None

                status, result = SettingModbus.Parameter.__checkDuplicate(id, name_dup, modbus_device_id_dup, custom_id_dup, address_dup, function_code_dup)

                if status == "0":
                    return result
                
                    
                else:
                    if str(type_parameter) == '0' :
                        type_control = 0
                
                    elif str(type_parameter) == '1':
                        monitoring = 0
                        log = 0
                        unit = '#'
                        datatype = 0
                    old_parameter_list = ModbusParameterDB.selectById(id)
                    status = ModbusParameterDB.updateById(id, str(modbus_device_id), name, custom_id, function_code, address_type, address_mode,
                                                        address, length, datatype, divider, type_parameter, type_control, unit, monitoring, log, state)

                    if str(status) == '1':
                        
                        ####################################### Sync Sensor and Actuator #######################################
                        modbus_device_id_list = SettingModbus.Parameter.__convertModbusDeviceId(modbus_device_id)
                        modbus_type = ModbusDeviceDB.selectById(modbus_device_id_list[0])[0]["type"]

                        result = ModbusFunction.checkSensorGroup(modbus_type)
                        if result["state"] == "0":
                            return json.dumps(result)

                        result = ModbusFunction.checkActuatorGroup(modbus_type)
                        if result["state"] == "0":
                            return json.dumps(result)

                        # update sensor or actuator list
                        if int(type_parameter) == 0 or int(type_parameter) == 2:
                            result = ModbusFunction.updateSensorListByParameter(id, str(last_modbus_device_id), last_custom_id, old_parameter_list)
                            if result["state"] == "0":
                                return json.dumps(result)
                            result = ModbusFunction.checkSensorListByParameter(id)
                            if result["state"] == "0":
                                return json.dumps(result)
                        if int(type_parameter) == 1 or int(type_parameter) == 2:
                            result = ModbusFunction.updateActuatorListByParameter(id, str(last_modbus_device_id), last_custom_id, old_parameter_list)
                            if result["state"] == "0":
                                return json.dumps(result)
                            result = ModbusFunction.checkActuatorListByParameter(id)
                            if result["state"] == "0":
                                return json.dumps(result)

                        # delete sensor or actuator list if type_parameter is changed
                        if int(type_parameter) != int(last_type_parameter):
                            if int(type_parameter) == 1:
                                result = ModbusFunction.deleteSensorListByParameter(id, last_custom_id=last_custom_id, last_modbus_device_id=last_modbus_device_id)
                                if result["state"] == "0":
                                    return json.dumps(result)

                            if int(type_parameter) == 0:
                                result = ModbusFunction.deleteActuatorListByParameter(id, last_custom_id=last_custom_id, last_modbus_device_id=last_modbus_device_id)
                                if result["state"] == "0":
                                    return json.dumps(result)

                        ModbusFunction.rearrangeSensorandActuatorList()
                        result = {"state": status, "message": "Modbus Parameter Updated successfully!"}
                        return json.dumps(result)
                    
                    else:
                        result = {"state": status, "message": f"Failed to Update Modbus Parameter {name}. There was an issue - failed update database"}
                        return json.dumps(result)
                
            except Exception as e:
                result = {"state": "0", "message": f"Failed to Update Modbus Parameter {name}. There was an issue - {str(e)}"}
                return json.dumps(result)


        def delete(id, name):
            try:
                parameter_list = ModbusParameterDB.selectById(id)
                if len(parameter_list) == 0:
                    return {"state": "0", "message": "Parameter not found"}

                status = ModbusParameterDB.deleteById(id)
                
                if str(status) == '1':
                    ####################################### Sync Sensor and Actuator #######################################
                    # modbus_device = ModbusDeviceDB.select()
                    # for item_device in range(len(modbus_device)):
                    #     fullname = f"{name} - {modbus_device[item_device]['name']}"
                    #     SensorListDB.deleteByName(fullname)
                    #     ActuatorListDB.deleteByName(fullname)
                    
                    # ModbusFunction.rearrangeSensorandActuatorList()
                    result = ModbusFunction.deleteSensorListByParameter(id, parameter_list)
                    if result["state"] == "0":
                        return json.dumps(result)

                    result = ModbusFunction.deleteActuatorListByParameter(id, parameter_list)
                    if result["state"] == "0":
                        return json.dumps(result)

                    ModbusFunction.rearrangeSensorandActuatorList()
                    ####################################### Sync Sensor and Actuator #######################################

                    result = {"state": status, "message": f"Modbus Parameter {name} has been deleted!"}
                    return json.dumps(result)

                else:
                    result = {"state": status, "message": f"Failed to Delete Modbus Parameter {name}. There was an issue - failed delete database"}
                    return json.dumps(result)

            except Exception as e:
                result = {"state": "0", "message": f"Modbus Parameter {name} failed to delete, there was an issue - {e}"}
                return json.dumps(result)


        def getModbusDeviceList():
            modbus_device = ModbusDeviceDB.select()
            result = []
            for item in modbus_device:
                result.append({"id": item["id"], "name": item["name"]})
            return result


        def __checkDuplicate(id, name, modbus_device_id, custom_id, address, function_code):
            # convert modbus_device_id to list
            modbus_device_id_list = SettingModbus.Parameter.__convertModbusDeviceId(modbus_device_id)
            new_modbus_device_id_list = ModbusParameterDB.selectById(id)
            device_type_list = []

            if len(new_modbus_device_id_list) != 0:
                new_modbus_device_id_list = new_modbus_device_id_list[0]["modbus_device_id"]
                new_modbus_device_id_list = SettingModbus.Parameter.__convertModbusDeviceId(new_modbus_device_id_list)
                for item in new_modbus_device_id_list:
                    device_type_list.append(ModbusDeviceDB.selectById(item)[0]["type"])
                
            for item in modbus_device_id_list:
                is_name = ModbusParameterDB.selectByName(name)
                is_address = ModbusParameterDB.selectByAddressAndFunctionCode(address, function_code)
                is_custom_id = ModbusParameterDB.selectByCustomId(custom_id)
                device_type_list.append(ModbusDeviceDB.selectById(item)[0]["type"])
                
                if len(is_name) != 0:
                    result = {"state": "2", "message": "Duplicate Modbus Parameter Name Found!"}
                    return "0", json.dumps(result)

                elif len(is_custom_id) != 0:
                    for item_custom_id in is_custom_id:
                        for item_modbus_device_id in SettingModbus.Parameter.__convertModbusDeviceId(item_custom_id["modbus_device_id"]):
                            if item_modbus_device_id == item:
                                result = {"state": "2", "message": "Duplicate Modbus Parameter Custom ID Found!"}
                                return "0", json.dumps(result)
                                
                elif len(is_address) != 0:
                    for item_address in is_address:
                        for item_modbus_device_id in SettingModbus.Parameter.__convertModbusDeviceId(item_address["modbus_device_id"]):
                            if item_modbus_device_id == item:

                                result = {"state": "2", "message": "Duplicate Modbus Parameter Address Found!"}
                                return "0", json.dumps(result)

            if len(device_type_list) != 0:
                # check if all device type are not same
                if len(set(device_type_list)) != 1:
                    result = {"state": "2", "message": "All Modbus Device Type Must Be Different! Either Modbus RTU or Modbus TCP"}
                    return "0", json.dumps(result)


            result = {"state": "0", "message": "Modbus Parameter Check Duplicate Passed!"}
            return "1", json.dumps(result)


        def __convertModbusDeviceId(modbus_device_id):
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
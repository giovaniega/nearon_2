from calendar import c
from collections import defaultdict
import datetime 
import json
import os
import operator
import sys
import shutil

from pprint import pprint

sys.path.append('/home/connex/library')
from SynapsisLibrary import times
sys.path.append('/home/connex/platform/database')
from sql import services
sys.path.append('/home/connex/project/database')
from query_project_db import (ActuatorListDB, ActuatorScheduleDB, LogActuatorDB, SensorListDB, 
                              ActuatorParameterListDB, ActuatorParameterGroupDB, ActuatorSensorLinkDB,
                              DelayTimeSaverDB, StateSaverDB, ActuatorGroupDB, SensorParameterListDB)
sys.path.append('/home/connex/project/function')
from notificationFunction import notificationFunction
from generalFunction import generalFunction


class ActuatorFunction():
    def checkSyncValueFunction(actuator_data, timestamp, actionActuator, global_variable):
        actuator_run = {"value": [], "action": [], "count": 0}
        for x in range(len(actuator_data)):
            actuator_run["value"].append(actuator_data[x]["last_action_value"])
            if actuator_data[x]["last_action_value"] != None: actuator_run["action"].append(True)
            else: actuator_run["action"].append(False)
            actuator_run["count"] += 1

        print(f"actuator_run : {actuator_run}")
        status_actuator = actionActuator(global_variable, actuator_run, actuator_data)
        status_actuator["summary"] = f"{status_actuator['summary']} - Controlled by Boot Sync"
        for x in range(len(actuator_data)):
            global_variable["logger"].debug(f"- Sync {actuator_data[x]['name']} ({actuator_data[x]['actuator_custom_id']})")
            global_variable["logger"].debug(f"  o Action Value : {status_actuator['value'][x]}")
            global_variable["logger"].debug(f"  o Result Action : {status_actuator['state'][x]}")
            global_variable["logger"].debug(f"  o Result Message : {status_actuator['message'][x]}")
            if status_actuator["state"][x] == True:
                control = "1x Action"
                ActuatorListDB.updateAction(actuator_run["value"][x], 0, timestamp, actuator_data[x]["id"])
                LogActuatorDB.insert(actuator_data[x]["id"], actuator_run["value"][x], 0, timestamp)
                notificationFunction.generateNotificationActuator(actuator_data[x]["id"], 0, actuator_run["value"][x], timestamp, control)
        return status_actuator
    
    
    def checkServerValueFunction(actuator_data, timestamp, actionActuator, global_variable):
        actuator_run = {"value": [], "action": [], "count": 0}
        for x in range(len(actuator_data)):
            if str(actuator_data[x]["server_value"]) != str(actuator_data[x]["last_server_value"]):
                actuator_run["value"].append(actuator_data[x]["server_value"])
                actuator_run["action"].append(True)
                actuator_run["count"] += 1
            else:
                actuator_run["value"].append(None)
                actuator_run["action"].append(False)
        if actuator_run["count"] > 0:
            status_actuator = actionActuator(global_variable, actuator_run, actuator_data)
            status_actuator["summary"] = f"{status_actuator['summary']} - Controlled by Server Remote"
            for x in range(len(actuator_data)):
                if actuator_run["action"][x] == True:
                    global_variable["logger"].debug(f"- Actuator {actuator_data[x]['name']} ({actuator_data[x]['actuator_custom_id']})")
                    global_variable["logger"].debug(f"  o Action Value : {status_actuator['value'][x]}")
                    global_variable["logger"].debug(f"  o Result Action : {status_actuator['state'][x]}")
                    global_variable["logger"].debug(f"  o Result Message : {status_actuator['message'][x]}")    
                    if status_actuator["state"][x] == True:
                        control = "1x Action"
                        ActuatorListDB.updateAction(actuator_run["value"][x], 1, timestamp, actuator_data[x]["id"])
                        ActuatorListDB.updateLastServer(actuator_run["value"][x], timestamp, actuator_data[x]["id"])
                        LogActuatorDB.insert(actuator_data[x]["id"], actuator_run["value"][x], 1, timestamp)
                        notificationFunction.generateNotificationActuator(actuator_data[x]["id"], 1, actuator_run["value"][x], timestamp, control)
        else:
            status_actuator = {"state": [], "value": [], "summary": "No Triggered Actuator by Server Remote", "message": [], "": 0}
        return status_actuator 
    
        
    def checkScheduleFunction(actuator_data, timestamp, actionActuator, global_variable):
        nows = times.now()
        now_time = nows.strftime("%H:%M")
        now_day = nows.strftime("%A")
        actuator_run = {"value": [], "action": [], "count": 0, "schedule": [], "id": []}
        for x in range(len(actuator_data)):
            schedule = ActuatorScheduleDB.selectByActuatorId(actuator_data[x]['id'])
            if len(schedule) > 0:
                schedule_trigger = None
                for i in range(len(schedule)):
                    id_sch = schedule[i]['id']
                    day = schedule[i]['day']
                    time = schedule[i]['time']
                    time = datetime.datetime.strptime(str(time), "%H:%M:%S")
                    time = time.strftime("%H:%M")
                    value = schedule[i]['value']
                    state = schedule[i]['state']
                    if now_time == time and now_day == day:
                        if state == 0 or state == None:
                            schedule_trigger = True
                            schedule_data = {"id": id_sch, "day": day, "time": time}
                            actuator_run["value"].append(value)
                            actuator_run["action"].append(True)
                            actuator_run["count"] += 1
                            actuator_run["schedule"].append(schedule_data)
                            actuator_run["id"].append(actuator_data[x]['actuator_custom_id'])
                            break
                        break
                    else:
                        ActuatorScheduleDB.updateState(0, id_sch)
                if schedule_trigger != True:
                    actuator_run["value"].append(None)
                    actuator_run["action"].append(False)  
                    actuator_run["schedule"].append({}) 
                    actuator_run["id"].append(actuator_data[x]['actuator_custom_id'])
            else:
                actuator_run["value"].append(None)
                actuator_run["action"].append(False)  
                actuator_run["schedule"].append({})    
                actuator_run["id"].append(actuator_data[x]['actuator_custom_id'])                    
        if actuator_run["count"] > 0:
            status_actuator = actionActuator(global_variable, actuator_run, actuator_data)
            status_actuator["summary"] = f"{status_actuator['summary']} - Controlled by Schedule"
            for x in range(len(actuator_data)):
                if actuator_run["action"][x] == True:
                    global_variable["logger"].debug(f"- Actuator {actuator_data[x]['name']} ({actuator_data[x]['actuator_custom_id']})")
                    global_variable["logger"].debug(f"  o Schedule Time : {actuator_run['schedule'][x]['day']} - {actuator_run['schedule'][x]['time']}")
                    global_variable["logger"].debug(f"  o Action Value : {status_actuator['value'][x]}")
                    global_variable["logger"].debug(f"  o Result Action : {status_actuator['state'][x]}")
                    global_variable["logger"].debug(f"  o Result Message : {status_actuator['message'][x]}")
                    if status_actuator["state"][x] == True:
                        control = "1x Action"
                        ActuatorScheduleDB.updateState(1, actuator_run["schedule"][x]["id"])
                        ActuatorListDB.updateAction(actuator_run["value"][x], 2, timestamp, actuator_data[x]["id"])
                        LogActuatorDB.insert(actuator_data[x]["id"], actuator_run["value"][x], 2, timestamp)
                        notificationFunction.generateNotificationActuator(actuator_data[x]["id"], 2, actuator_run["value"][x], timestamp, control)
        else:
            status_actuator = {"state": [], "value": [], "summary": "No Triggered Actuator by Schedule", "message": [], "": 0}
        return status_actuator         
    
    
    def checkSensorValueFunction(actuator_data, timestamp, actionActuator, global_variable):
        nows = times.now()
        now_time = nows.strftime("%H:%M")
        now_day = nows.strftime("%A")
        actuator_run = {"value": [], "action": [], "count": 0, "schedule": [], "id": []}
        message = []
        error_message = []
        # operator mapping
        ops = {
            "==": operator.eq,
            "!=": operator.ne,
            ">": operator.gt,
            "<": operator.lt,
            ">=": operator.ge,
            "<=": operator.le,
        }
        for x in range(len(actuator_data)):
            datas = ActuatorSensorLinkDB.selectByIdFull(actuator_data[x]['id'])
            if len(datas) > 0:
                for i in range(len(datas)):
                    id_trigger = datas[i]["id"]
                    operator_value = datas[i]["operator"]
                    target_sensor_value = datas[i]["target_sensor_value"]
                    target_actuator_value = datas[i]["target_actuator_value"]
                    actuator_name = datas[i]["actuator_name"]
                    last_action_actuator_value = datas[i]["actuator_last_action_value"]
                    sensor_name = datas[i]["sensor_name"]
                    sensor_value = datas[i]["sensor_value"]
                    actuator_custom_id = actuator_data[x]['actuator_custom_id']
                    actuator_type = datas[i]["actuator_type"]
                    trigger_state = datas[i]["state"]

                    # check if opeartor value is not error
                    if operator_value not in ops:
                        error_message.append(f"- Actuator {actuator_data[x]['name']}"
                                                          f" ({actuator_data[x]['actuator_custom_id']}) Operator" 
                                                          f"({operator_value}) is not Recognize")
                        break

                    # process the trigger
                    else:
                        
                        if ops[operator_value](float(sensor_value), float(target_sensor_value)):
                            if trigger_state == 0:
                                actuator_run["value"].append(target_actuator_value)
                                actuator_run["action"].append(True)
                                actuator_run["count"] += 1
                                actuator_run["id"].append(actuator_custom_id)
                                ActuatorSensorLinkDB.updateStateById(id_trigger, 1)

                                message.append(f"Active By Sensor {sensor_name} Value: {sensor_value} " 
                                            f"{operator_value} Target Sensor Value: {target_sensor_value}")
                        
                        else:
                            ActuatorSensorLinkDB.updateStateById(id_trigger, 0)

                    if actuator_run["count"] > 0:
                        if float(actuator_type) == 0:
                            actuator_run_value = float(actuator_run["value"][-1])
                            if actuator_run_value > 1 or actuator_run_value < 0:
                                actuator_run["value"].pop()
                                actuator_run["action"].pop()
                                actuator_run["count"] -= 1
                                actuator_run["id"].pop()
                                error_message.append(f"- Actuator {actuator_data[x]['name']}"
                                                            f" ({actuator_data[x]['actuator_custom_id']}) Value" 
                                                            f" Must be 1 or 0")
        
        if actuator_run["count"] > 0:
            status_actuator = actionActuator(global_variable, actuator_run, actuator_data)
            status_actuator["summary"] = f"{status_actuator['summary']} - Controlled by Sensor"
            for x in range(len(actuator_data)):
                if actuator_run["action"][x] == True:
                    global_variable["logger"].debug(f"- Actuator {actuator_data[x]['name']} "
                                                    f"({actuator_data[x]['actuator_custom_id']})")
                global_variable["logger"].debug(f"  o Action Value : {status_actuator['value'][x]}")
                global_variable["logger"].debug(f"  o Result Action : {status_actuator['state'][x]}")
                global_variable["logger"].debug(f"  o Result Message : {status_actuator['message'][x]}") 
                global_variable["logger"].debug(f"  o Trigger Message : {message[x]}")   
                if status_actuator["state"][x] == True:
                    control = "1x Action"
                    ActuatorListDB.updateAction(actuator_run["value"][x], 4, timestamp, actuator_data[x]["id"])
                    LogActuatorDB.insert(actuator_data[x]["id"], actuator_run["value"][x], 4, timestamp)
                    notificationFunction.generateNotificationActuator(actuator_data[x]["id"], 4, 
                                                                      actuator_run["value"][x], timestamp, control)
        else:
            status_actuator = {
                "state": [], 
                "value": [], 
                "summary": "No Triggered Actuator by Sensor", 
                "message": [], "": 0}
        
        error_message = ", ".join(error_message) if error_message else ""
        return status_actuator, error_message    
  
   
    def getParameterListActuator(number):
        parameterData = ActuatorParameterListDB.selectByActuatorGroupNumberFull(number)
        if len(parameterData) > 0:
            result = {}
            for item in parameterData:
                actuator_custom_id = item['actuator_custom_id']
                parameter = item['parameter']
                value = item['value']
                if actuator_custom_id not in result:
                    result[actuator_custom_id] = {}
                result[actuator_custom_id][parameter] = value
        else :
            result = {}
        return result
    
    
    def getParameterGroupActuator(number):
        parameterData = ActuatorParameterGroupDB.selectByActuatorGroupNumberFull(number)
        if len(parameterData) > 0:
            result = {}
            for item in parameterData:
                result[item['parameter']] = item['value']
        else :
            result = {}
        return result


    class ServiceActuator():
        def createActuatorFile(number):
            def file_read(source):
                file = open(source, 'r')
                data = file.readlines()
                file.close()
                return data
            def file_write(source, data):
                file = open(source, 'w')
                file.writelines(data)
                file.close()
            base_path = '/home/connex'
            
            ##### Create Service #####
            filename_actuator = f'actuator{number}'
            data = file_read(base_path + '/platform/storage/service.master')
            command = "/usr/bin/python3 " + filename_actuator + ".py"
            path = base_path + "/project/actuator"
            data[5] = "ExecStart={}\n".format(command)
            data[6] = "WorkingDirectory={}\n".format(path)
            file_write('/lib/systemd/system/' + filename_actuator + '.service', data)
            services.insert(filename_actuator, path, command)
            check = services.selectByName(filename_actuator)
            service_id = 0
            if len(check) == 1: service_id = check[0]['id']
            
            ##### Create File #####   
            file_actuator_path = base_path + '/project/actuator/actuator' + str(number) + '.py'
            file_check_actuator_path = base_path + '/project/actuator/check_actuator' + str(number) + '.py'
            shutil.copy(base_path + "/platform/storage/actuator/actuator.py", file_actuator_path)
            shutil.copy(base_path + "/platform/storage/actuator/check_actuator.py", file_check_actuator_path)
            file_actuator_data = file_read(file_actuator_path)
            file_actuator_data[0] = 'number = ' + str(number) + '\n'
            file_write(file_actuator_path, file_actuator_data)
            file_check_actuator_data = file_read(file_check_actuator_path)
            file_check_actuator_data[0] = 'number = ' + str(number) + '\n'
            file_write(file_check_actuator_path, file_check_actuator_data)
            os.system(f"sudo chown connex:connex {base_path}/project/actuator/*")
            os.system("sudo systemctl daemon-reload")
            return service_id


        def deleteActuatorFile(number, service_id):
            base_path = '/home/connex'
            filename_actuator = f'actuator{number}'
            service_file_path = f'/lib/systemd/system/{filename_actuator}.service'
            actuator_file_path = base_path + f'/project/actuator/actuator{number}.py'
            check_actuator_file_path = base_path + f'/project/actuator/check_actuator{number}.py'
            
            services.delete(service_id)
            os.system(f"sudo systemctl stop {filename_actuator}")
            os.system(f"sudo systemctl disable {filename_actuator}")
            if os.path.exists(service_file_path): os.remove(service_file_path)
            if os.path.exists(actuator_file_path): os.remove(actuator_file_path)
            if os.path.exists(check_actuator_file_path): os.remove(check_actuator_file_path)
            os.system("sudo systemctl daemon-reload")
            
            
        def renameActuatorFile(last_number, number, service_id):
            def file_read(source):
                file = open(source, 'r')
                data = file.readlines()
                file.close()
                return data
            
            def file_write(source, data):
                file = open(source, 'w')
                file.writelines(data)
                file.close()

            base_path = '/home/connex'
            last_filename = f'actuator{last_number}'
            filename = f'actuator{number}'

            last_service_file_path = f'/lib/systemd/system/{last_filename}.service'
            filename_service_file_path = f'/lib/systemd/system/{filename}.service'
            last_actuator_file_path = base_path + f'/project/actuator/actuator{last_number}.py'
            filename_actuator_file_path = base_path + f'/project/actuator/actuator{number}.py'
            last_check_actuator_file_path = base_path + f'/project/actuator/check_actuator{last_number}.py'
            filename_check_actuator_file_path = base_path + f'/project/actuator/check_actuator{number}.py'
            command = f"/usr/bin/python3 {filename}.py"
            
            services.updateService(filename, f"{base_path}/project/actuator/", command, service_id)

            if os.path.exists(last_service_file_path): os.rename(last_service_file_path, filename_service_file_path)
            if os.path.exists(last_actuator_file_path): os.rename(last_actuator_file_path, filename_actuator_file_path)
            if os.path.exists(last_check_actuator_file_path): os.rename(last_check_actuator_file_path, filename_check_actuator_file_path)

            service_data = file_read(filename_service_file_path)
            service_data[5] = f"ExecStart={command}\n"
            service_data[6] = f"WorkingDirectory={base_path}/project/actuator\n"
            file_write(filename_service_file_path, service_data)

            def update_file_with_number(file_path, number):
                data = file_read(file_path)
                data[0] = f'number = {number}\n'
                file_write(file_path, data)

            update_file_with_number(filename_actuator_file_path, number)
            update_file_with_number(filename_check_actuator_file_path, number)

            os.system(f"sudo chown connex:connex {base_path}/project/actuator/*")
            os.system("sudo systemctl daemon-reload")


class SinarmasActuatorFunction():
    def buttonActuatorFunction(self, actuator_data, timestamp, actionActuator, global_variable, number):
        logger = global_variable.get("logger")
        
        # 1. Ambil ID Actuator yang bertipe "button"
        output_type_list = ActuatorParameterListDB.selectByParameter("output_type")
        button_custom_ids = [item["value"] for item in output_type_list if "button" in item["value"]]

        # 2. Pastikan Actuator terdaftar di Database (Auto-provisional)
        for custom_id in button_custom_ids:
            if not ActuatorListDB.selectByActId(custom_id):
                group = ActuatorGroupDB.selectByNumber(number)
                if not group:
                    self.insertActuatorGroup(number, "Panel", 1, 1, '1')
                    group = ActuatorGroupDB.selectByNumber(number)
                
                if group:
                    group_id = group[0]["id"]
                    self.insertActuatorList(group_id, custom_id, custom_id, 0, 1, 0)

        # 3. Mapping Link Actuator Data ke Dictionary untuk akses cepat O(1)
        link_actuator_map = {}
        for custom_id in button_custom_ids:
            data = ActuatorListDB.selectByActId(custom_id)
            if data:
                link_actuator_map[custom_id] = {
                    "id": data[0]["actuator_custom_id"],
                    "last_value": int(float(data[0]["last_action_value"]))
                }

        # 4. Persiapan State Running
        # TODO : get all modbus rtu last action value so the others register not affected
        
        actuator_run = {"value": [0] * len(actuator_data), "action": [False] * len(actuator_data), "count": 0}
        for idx, actuator in enumerate(actuator_data):
            actuator_run["value"][idx] = actuator_data[idx]["last_action_value"]
        actuator_run["connection"] = True
        # 5. Iterasi Utama Logic Actuator
        for idx, actuator in enumerate(actuator_data):
            # Pengayaan data parameter
            params = ActuatorParameterListDB.selectByActuatorListId(actuator["id"])
            if not params:
                continue
                
            param_dict = {item['parameter']: item['value'] for item in params}
            output_type = param_dict.get("output_type")
            
            if not output_type or "button" not in output_type:
                continue

            # Cek Sensor State
            sensor_data = SensorListDB.selectBySensorId(actuator["actuator_custom_id"])
            if not sensor_data or sensor_data[0]["value"] is None:
                continue


            sensor_val = int(float(sensor_data[0]["value"]))

            link_data = link_actuator_map.get(output_type)
            link_data_last_state = self.getStateSaverDataByCustomId(f"link_{link_data['id']}")
            link_data_last_state_value = str(link_data_last_state["state"]).lower()
            if link_data_last_state_value == "0":
                self.updateStateSaverDataByCustomId(f"link_{link_data['id']}", "ready")
                link_data_last_state_value = "ready"

            if  link_data_last_state_value == "standby" and link_data["last_value"] == 0:
                self.updateStateSaverDataByCustomId(f"link_{link_data['id']}", "ready")

            link_data_last_state_value = None
            if link_data_last_state:
                link_data_last_state_value = str(link_data_last_state["state"]).lower()
                if link_data_last_state_value == "ready" and link_data["last_value"] == 1:
                    self.updateStateSaverDataByCustomId(f"link_{link_data['id']}", "execute")

            # Cek apakah link actuator aktif (Nilai 1)
            if not link_data_last_state_value or link_data_last_state_value != "execute":
                self.updateStateSaverDataByCustomId(actuator["actuator_custom_id"], 0)
                continue

            # Logika Trigger Button (Durasi & State)
            state_info = self.getStateSaverDataByCustomId(actuator["actuator_custom_id"])
            if not state_info:
                continue

            current_state = int(float(state_info["state"]))
            delay_data = self.getDelayTimeSaverDataByCustomId(actuator["actuator_custom_id"])

            

            
            # LOGIC: Trigger OFF
            actuator_last_action_value = actuator["last_action_value"]
            if actuator_last_action_value is None:
                self.updateActuatorLastActionValue(actuator["id"], 0)
                actuator_last_action_value = 0
            actuator_last_action_value = int(float(actuator_last_action_value))
            if actuator_last_action_value == 0 and current_state == 2:
                self.updateStateSaverDataByCustomId(f"link_{link_data['id']}", "standby")

            if actuator_last_action_value == 1:
                duration_limit = float(param_dict.get("button_press_duration", 0))
                time_diff = (times.now() - delay_data["time"]).total_seconds() * 1000

                if time_diff > duration_limit:
                    self._trigger_action(actuator, idx, actuator_run, 0, 2)

                    if sensor_val == 1:
                        self._trigger_action(actuator, idx, actuator_run, 0, 2)
                

            # LOGIC: Trigger ON
            elif sensor_val == 0 and current_state == 0:
                self._trigger_action(actuator, idx, actuator_run, 1, 1)

            # LOGIC: Trigger ON (jika actuator error write)
            elif actuator_last_action_value == 0 and current_state == 1:
                self._trigger_action(actuator, idx, actuator_run, 1, 1)


            

        # 6. Eksekusi Action jika ada perubahan
        if actuator_run["count"] > 0:
            status = actionActuator(global_variable, actuator_run, actuator_data)
            status["summary"] += " - Controlled by Button"
            for i in range(len(actuator_data)):
                if actuator_run["action"][i] and status["state"][i]:
                    # Log dan Update DB
                    act_id = actuator_data[i]["id"]
                    val = actuator_run["value"][i]
                    
                    if logger:
                        logger.debug(f"Actuator {actuator_data[i]['name']} Action: {val} Success")
                    
                    ActuatorListDB.updateAction(val, 1, timestamp, act_id)
                    LogActuatorDB.insert(act_id, val, 1, timestamp)
            return status

        return {"state": [], "value": [], "summary": "No Triggered Actuator", "message": []}

    def _trigger_action(self, actuator, index, run_dict, value, next_state, connection = True):
        if value == None or next_state == None:
            return
        """Helper internal untuk memproses trigger"""
        self.updateDelayTimeSaverDataByCustomId(actuator["actuator_custom_id"], times.getDatetime())
        self.updateStateSaverDataByCustomId(actuator["actuator_custom_id"], next_state)
        run_dict["value"][index] = value
        run_dict["action"][index] = True
        run_dict["count"] += 1
        run_dict["connection"] = connection


    def selectorActuatorFunction(self, actuator_data, timestamp, actionActuator, global_variable, number):
        logger = global_variable.get("logger")
        error = []
        # 1. Ambil ID Actuator yang bertipe "button"
        output_type_list = ActuatorParameterListDB.selectByParameter("output_type")
        button_custom_ids = [item["value"] for item in output_type_list if "selector" in item["value"]]

        # 2. Pastikan Actuator terdaftar di Database (Auto-provisional)
        for custom_id in button_custom_ids:
            if not ActuatorListDB.selectByActId(custom_id):
                group = ActuatorGroupDB.selectByNumber(number)
                if not group:
                    self.insertActuatorGroup(number, "Panel", 1, 1, '1')
                    group = ActuatorGroupDB.selectByNumber(number)
                
                if group:
                    group_id = group[0]["id"]
                    self.insertActuatorList(group_id, custom_id, custom_id, 1, 1, "OFF")

        # 3. Mapping Link Actuator Data ke Dictionary untuk akses cepat O(1)
        link_actuator_map = {}
        for custom_id in button_custom_ids:
            data = ActuatorListDB.selectByActId(custom_id)
            if data:
                link_actuator_map[custom_id] = {
                    "id": data[0]["actuator_custom_id"],
                    "last_value": data[0]["last_action_value"]
                }


        input_map = {}
        input_list = SensorParameterListDB.selectByParameter("input_type")
        for item in input_list:
            if "selector" in item["value"]:
                if input_map.get(item["value"]) is None:
                    input_map[item["value"]] = []
                input_map[item["value"]].append(item["sensor_id"])
                
                    # input_map[sensor_param_dict.get("input_type")] = item["sensor_id"]

        actuator_run = {"value": [0] * len(actuator_data), "action": [False] * len(actuator_data), "count": 0}
        actuator_run["connection"] = True
        
        selector_group = defaultdict(list)
        for idx, actuator in enumerate(actuator_data):
            # Pengayaan data parameter
            params = ActuatorParameterListDB.selectByActuatorListId(actuator["id"])
            if not params:
                continue
                
            param_dict = {item['parameter']: item['value'] for item in params}
            output_type = param_dict.get("output_type")
            
            if not output_type or "selector" not in output_type:
                continue
            
            selector_type = param_dict.get("selector_type")
            relay_position = param_dict.get("relay_position")
            actuator["selector_type"] = selector_type
            actuator["relay_position"] = relay_position
            actuator["index"] = idx
            selector_group[output_type].append(actuator)
            
        for key, value in selector_group.items():
            auto_series = None
            auto_pararel = None
            manual_series = None
            manual_pararel = None
            for actuator in value:
                # Cek Sensor State
                
                sensor_data = SensorListDB.selectBySensorId(actuator["actuator_custom_id"])
                if not sensor_data or sensor_data[0]["value"] is None:
                    continue
                sensor_val = int(float(sensor_data[0]["value"]))
                actuator["sensor_value"] = sensor_val

                if actuator.get("selector_type") == "auto" and actuator.get("relay_position") == "series":
                    auto_series = actuator
                elif actuator.get("selector_type") == "auto" and actuator.get("relay_position") == "pararel":
                    auto_pararel = actuator
                elif actuator.get("selector_type") == "manual" and actuator.get("relay_position") == "series":
                    manual_series = actuator
                elif actuator.get("selector_type") == "manual" and actuator.get("relay_position") == "pararel":
                    manual_pararel = actuator
            
            auto_input = None
            manual_input = None
            for input_type, sensor_ids in input_map.items():
                for sensor_id in sensor_ids:
                    sensor_data = SensorListDB.selectById(sensor_id)
                    if len(sensor_data) == 0:
                        continue
                    sensor_param = SensorParameterListDB.selectByParameterAndSensorId("selector_type", sensor_id)
                    if len(sensor_param) == 0:
                        continue
                    sensor_param_dict = {item['parameter']: item['value'] for item in sensor_param}
                    if sensor_param_dict.get("selector_type") == "auto":
                        sensor_data[0]["selector_type"] = "auto"
                        auto_input = sensor_data[0]
                    elif sensor_param_dict.get("selector_type") == "manual":
                        sensor_data[0]["selector_type"] = "manual"
                        manual_input = sensor_data[0]

            if not auto_series or not auto_pararel or not manual_series or not manual_pararel or not auto_input or not manual_input:
                error.append(f"Actuator {key} is not configured correctly, Auto Series: {auto_series}, Auto Pararel: {auto_pararel}, Manual Series: {manual_series}, Manual Pararel: {manual_pararel}, Auto Input: {auto_input}, Manual Input: {manual_input}")
                continue
            
            link_actuator = link_actuator_map.get(key)
            if link_actuator is None:
                error.append(f"Actuator {key} is not configured correctly, Link Actuator: {link_actuator_map.get(key)}")
                continue

            # link_actuator is the actuator on panel group, based on key
            # key = selector1, selector2, etc
            link_actuator_now_state = ActuatorListDB.selectByActId(link_actuator["id"])[0]["last_action_value"]
            link_actuator_last_state = str(self.getStateSaverDataByCustomId(link_actuator["id"])["state"]).lower()
            current_state = self.getStateSaverDataByCustomId(f"current_state_{key}")["state"].lower()
            change_by_value = self.getStateSaverDataByCustomId(f"change_by_{key}")["state"].lower()

            # check is change_by_value is dashboard
            if link_actuator_now_state != link_actuator_last_state:
                self.updateStateSaverDataByCustomId(f"change_by_{key}", "dashboard")
                self.updateStateSaverDataByCustomId(key, link_actuator_now_state)
                change_by_value = "dashboard"

            if change_by_value == "dashboard":
                current_state = link_actuator_now_state

            print(f"current_state : {current_state} | change_by_value : {change_by_value}")
            if current_state == "off" and change_by_value == "dashboard":
                print(f"Change to OFF by Dashboard!!!")
                state_mapping = [
                    {
                        "actuator" : auto_series,
                        "state" : 1,
                        "sensor_state" : SensorListDB.selectBySensorId(auto_series["actuator_custom_id"])[0]["value"]
                    },
                    {
                        "actuator" : auto_pararel,
                        "state" : 0,
                        "sensor_state" : SensorListDB.selectBySensorId(auto_pararel["actuator_custom_id"])[0]["value"]
                    },
                    {
                        "actuator" : manual_series,
                        "state" : 1,
                        "sensor_state" : SensorListDB.selectBySensorId(manual_series["actuator_custom_id"])[0]["value"]
                    },
                    {
                        "actuator" : manual_pararel,
                        "state" : 0,
                        "sensor_state" : SensorListDB.selectBySensorId(manual_pararel["actuator_custom_id"])[0]["value"]
                    }
                ]
                for item in state_mapping:
                    if int(float(item["sensor_state"])) != int(item["state"]):
                        self._trigger_action(item["actuator"], item["actuator"]["index"], actuator_run, item["state"], item["state"])
                self.updateStateSaverDataByCustomId(f"change_by_{key}", "none")

            if current_state == "auto" and change_by_value == "dashboard":
                print(f"Change to AUTO by Dashboard!!!")
                state_mapping = [
                    {
                        "actuator" : manual_series,
                        "state" : 1,
                        "sensor_state" : SensorListDB.selectBySensorId(manual_series["actuator_custom_id"])[0]["value"]
                    },
                    {
                        "actuator" : manual_pararel,
                        "state" : 0,
                        "sensor_state" : SensorListDB.selectBySensorId(manual_pararel["actuator_custom_id"])[0]["value"]
                    },
                    {
                        "actuator" : "delay",
                        "state" : 0,
                        "sensor_state" : 0
                    },
                    {
                        "actuator" : auto_series,
                        "state" : 0,
                        "sensor_state" : SensorListDB.selectBySensorId(auto_series["actuator_custom_id"])[0]["value"]
                    },
                    {
                        "actuator" : auto_pararel,
                        "state" : 1,
                        "sensor_state" : SensorListDB.selectBySensorId(auto_pararel["actuator_custom_id"])[0]["value"]
                    }
                ]
                counter = 0
                for item in state_mapping:
                    print(f"item['sensor_state'] : {item['sensor_state']} | item['state'] : {item['state']}")
                    if int(float(item["sensor_state"])) != int(item["state"]):
                        self._trigger_action(item["actuator"], item["actuator"]["index"], actuator_run, item["state"], item["state"])
                        counter += 1
                    if item["actuator"] == "delay" and counter > 0:
                        counter = - 1
                        break
                if counter == 0:
                    self.updateStateSaverDataByCustomId(f"change_by_{key}", "none")

            if current_state == "manual" and change_by_value == "dashboard":
                print(f"Change to MANUAL by Dashboard!!!")
                state_mapping = [
                    {
                        "actuator" : auto_series,
                        "state" : 1,
                        "sensor_state" : SensorListDB.selectBySensorId(auto_series["actuator_custom_id"])[0]["value"]
                    },
                    {
                        "actuator" : auto_pararel,
                        "state" : 0,
                        "sensor_state" : SensorListDB.selectBySensorId(auto_pararel["actuator_custom_id"])[0]["value"]
                    },
                    {
                        "actuator" : "delay",
                        "state" : 0,
                        "sensor_state" : 0
                    },
                    {
                        "actuator" : manual_series,
                        "state" : 0,
                        "sensor_state" : SensorListDB.selectBySensorId(manual_series["actuator_custom_id"])[0]["value"]
                    },
                    {
                        "actuator" : manual_pararel,
                        "state" : 1,
                        "sensor_state" : SensorListDB.selectBySensorId(manual_pararel["actuator_custom_id"])[0]["value"]
                    }
                ]
                counter = 0
                for item in state_mapping:
                    print(f"item['sensor_state'] : {item['sensor_state']} | item['state'] : {item['state']}")
                    if int(float(item["sensor_state"])) != int(item["state"]):
                        self._trigger_action(item["actuator"], item["actuator"]["index"], actuator_run, item["state"], item["state"])
                        counter += 1
                    if item["actuator"] == "delay" and counter > 0:
                        counter = - 1
                        break
                if counter == 0:
                    self.updateStateSaverDataByCustomId(f"change_by_{key}", "none")

        print(f"actuator_run : {actuator_run}")
        if actuator_run["count"] > 0:
            status = actionActuator(global_variable, actuator_run, actuator_data)
            status["summary"] += " - Controlled by Button"
            print(f"status : {status}")
            if status["connection"] == False:
                self.updateStateSaverDataByCustomId("nowWorking", "off")

            for i in range(len(actuator_data)):
                if actuator_run["action"][i] and status["state"][i]:
                    # Log dan Update DB
                    act_id = actuator_data[i]["id"]
                    val = actuator_run["value"][i]
                    
                    if logger:
                        logger.debug(f"Actuator {actuator_data[i]['name']} Action: {val} Success")
                    
                    ActuatorListDB.updateAction(val, 1, timestamp, act_id)
                    LogActuatorDB.insert(act_id, val, 1, timestamp)
            return status



    def getDelayTimeSaverDataByCustomId(self, custom_id):
        delay_time_saver_data = DelayTimeSaverDB.selectByCustomId(custom_id)
        if len(delay_time_saver_data) > 0:
            return delay_time_saver_data[0]
        else:
            id = generalFunction.GenerateId.generateIdNearon("other", "delay-time-saver")
            DelayTimeSaverDB.insert(id, custom_id, times.getDatetime())
            delay_time_saver_data = DelayTimeSaverDB.selectByCustomId(custom_id)
            return delay_time_saver_data[0]
    
    def updateDelayTimeSaverDataByCustomId(self, custom_id, timestamp):
        delay_time_saver_data = self.getDelayTimeSaverDataByCustomId(custom_id)
        if delay_time_saver_data is None:
            return
        DelayTimeSaverDB.updateByCustomId(custom_id, timestamp)

    
    def getStateSaverDataByCustomId(self,custom_id):
        state_saver_data = StateSaverDB.selectByCustomId(custom_id)
        if len(state_saver_data) > 0:
            return state_saver_data[0]

        else:
            id = generalFunction.GenerateId.generateIdNearon("other", "state-saver")
            StateSaverDB.insert(id, custom_id, 0)
            state_saver_data = StateSaverDB.selectByCustomId(custom_id)
            return state_saver_data[0]
    
    def updateStateSaverDataByCustomId(self, custom_id, state):
        state_saver_data = self.getStateSaverDataByCustomId(custom_id)
        if state_saver_data is None:
            return
        StateSaverDB.updateByCustomId(custom_id, state)

    def insertActuatorGroup(self, number, name, interval, unit, group_state = None):
            if group_state is None:
                group_state = '0'
            try:
                is_number_exist = ActuatorGroupDB.selectByNumber(number)
                if is_number_exist:
                    result = {"state": "2", "message": f"Actuator Group with number {number} is already exist!"}
                    return json.dumps(result)
                id = generalFunction.GenerateId.generateIdNearon("actuator", "actuator-group")
                state = ActuatorGroupDB.insert(id, number, name, interval, unit, group_state)

                if str(state) == '1':
                    service_id = ActuatorFunction.ServiceActuator.createActuatorFile(number)
                    ActuatorGroupDB.updateService(service_id, id)
                    result = {"state": state, "message": f"Success Add Actuator Group {name}"}
                else:
                    result = {"state": state, "message": f"Failed Add Actuator Group {name}. There was an issue - failed add database"}
            except Exception as e:
                result = {"state": "0", "message": f"Failed Add Actuator Group {name}. There was an issue - {e}"}
            return json.dumps(result)

    
    def insertActuatorList(self, actuator_group_id, name, actuator_custom_id, type_actuator, list_state = None, last_action_value = None):
            try:
                is_actuator_id_exist = ActuatorListDB.selectByActId(actuator_custom_id)
                if is_actuator_id_exist:
                    result = {"state": "2", "message": f"Actuator List with Custom ID {actuator_custom_id} is already exist!"}
                    return json.dumps(result)
                if list_state is None:
                    list_state = '0'
                id = generalFunction.GenerateId.generateIdNearon("actuator", "actuator-list")
                state = ActuatorListDB.insert(id, actuator_group_id, name, actuator_custom_id, type_actuator, list_state)
                if last_action_value is not None:
                    ActuatorListDB.updateAction(last_action_value, 0, times.getDatetime(), id)
                if str(state) == '1':
                    result = {"state": state, "message": f"Success Add Actuator List {name}"}
                else:
                    result = {"state": state, "message": f"Failed Add Actuator List {name}. There was an issue - failed add database"}
            except Exception as e:
                result = {"state": "0", "message": f"Failed Add Actuator List {name}. There was an issue - {e}"}
            return json.dumps(result)

    def updateActuatorLastActionValue(self, actuator_id, last_action_value):
        ActuatorListDB.updateAction(last_action_value, 0, times.getDatetime(), actuator_id)


path = "/home/connex"

import datetime 
import json
import sys

sys.path.append(f"{path}/library")
from SynapsisLibrary import packData, times
sys.path.append(f"{path}/project/database")
from query_project_db import SensorListDB, LogSensorDB, LogMonitoringDB, LogAlarmDB, LogToleranceAlarmDB, SystemServiceDB
sys.path.append(f"{path}/project/function")
from generalFunction import generalFunction
from httpProtocolFunction import httpProtocolFunction
from mqtt_protocol_function import MqttProtocolFunction
from serverFunction import serverFunction
from dbFunction import dbFunction
from sensorFunction import SensorFunction


class MonitoringFunction():
    def runMonitoring(num, intervalId, intervalData, globalVariable):
        # Get all settings
        project_data = generalFunction.getProjectSetting()
        sensor_data = SensorFunction.CollectDataSensorFunction.byRoutineMonitorInterval(intervalId[num])
        device_setting = dbFunction.getDeviceSetting()
        timestamp = times.getDatetime()
        
        # Prepare the data that needed
        num_sensor = sensor_data["numSensor"]
        node_id = device_setting["uid"]
        monitoring_protocol = project_data["protocol"]
        interval_data = intervalData[num]
        color_log_stacked = ""
        log_service_stacked = ""

        # map the condition, just add if need more condition
        condition_map = {
            "Alarm Min": 2,
            "Alarm Max": 3,
            "Alarm Error": 4,
            "Normal": 1,
            "Alarm Inactive": 9
        }

        if num_sensor > 0 :
            listed_data = MonitoringFunction.convertColumnToRows(sensor_data)
            grouped_data = MonitoringFunction.groupByCondition(listed_data)
            for condition, sensors in grouped_data.items():
                if condition in condition_map:
                    sensors_id = []
                    sensors_value = []
                    condition_id = condition_map.get(condition, -1) 
                    for sensor in sensors:
                        sensors_id.append(sensor["sensorId"])
                        sensors_value.append(sensor["sensorValue"])
                    
                    total_sensors = len(sensors)
                    log_service, color_log = MonitoringFunction.sendAndPostprocess(monitoring_protocol, globalVariable, node_id,
                                                                      sensors_id, sensors_value, total_sensors,
                                                                      condition_id, condition, interval_data)
                    # stack the log so it will be one in a cycle
                    color_log_stacked += f"{color_log}\n"
                    log_service_stacked += f"{log_service} | "
            
            # output the log to logger and dashboard
            SystemServiceDB.updateStatusByName(log_service_stacked, timestamp, globalVariable['serviceName'])  
            globalVariable["logger"].debug(f"{color_log_stacked}")

    
    def sendAndPostprocess(protocol_monitoring, global_variable, node_id, 
                           sensor_id, sensor_value, num_sensor, 
                           sensor_status_id, sensor_status_str, interval_data):
        timestamp = times.getDatetime()
        timestamp_utc = times.convertToUTC(timestamp) 
        server_config = serverFunction.getServerConfig()
        data_pack = packData.dataPack(node_id, sensor_id, sensor_value, num_sensor, 
                                      timestamp_utc, sensor_status_id) 
        
        
        status_buffer, type_monitor, attempt = -1, -1, -1
        result_status = "none"
        error_log = ""
        log_status = None
        state_code = -1
    
        if str(protocol_monitoring) == "1":
            result_monitoring = httpProtocolFunction.runPostMethod(server_config['http'], 
                                                                   "receiver", data_pack)
            result_status = result_monitoring["state"]
            error_log = result_monitoring["log"]
            state_code = result_monitoring["state_code"]
            if result_status == "Success":               
                status_buffer, type_monitor, attempt = 1, sensor_status_id, 1
                log_status = "success"
            else:
                status_buffer, type_monitor, attempt = 0, sensor_status_id, 1
                log_status = "failed"
    
        elif str(protocol_monitoring) == "2":
            result_monitoring = MqttProtocolFunction.runPublish(server_config['mqtt'], 
                                                                "data", data_pack, global_variable)
            result_status = result_monitoring["state"]
            error_log = result_monitoring["log"]
            state_code = result_monitoring["state_code"]
            if result_status == "Success":               
                status_buffer, type_monitor, attempt = 1, sensor_status_id, 1
                log_status = "success"
            else:
                status_buffer, type_monitor, attempt = 0, sensor_status_id, 1
                log_status = "failed"

        # Postprocessing if either http or mqtt choosen
        if result_status != "none":
            sensor_data = json.dumps(data_pack["data"])
            LogMonitoringDB.insert(sensor_data, state_code, status_buffer, timestamp, 
                                   type_monitor, attempt)

        if result_status == "none":
            log_status = "na"

        log_service, color_log = MonitoringFunction.processLog(log_status, result_status, interval_data, 
                                                               num_sensor, sensor_status_str, error_log, timestamp)
            
        return log_service, color_log
    

    def processLog(log_status, result_status, interval_data, 
                   num_sensor, sensor_status, eror_log, timestamp):
        log_service = ""
        color_log_service = ""
        sensor_status = "Routine" if sensor_status == "Alarm Inactive" else sensor_status
        
        if log_status == "success":
            log_service = (
                f"{num_sensor} Sensors {result_status} {sensor_status} "
                f" Monitoring with Interval {interval_data} Seconds"
                )
            color_log_service = f"\033[92m{log_service} at {timestamp}\033[00m"
        elif log_status == "failed":
            log_service = (
                f"{num_sensor} Sensors {result_status} {sensor_status}"
                f" Monitoring with Interval {interval_data} Seconds - {eror_log}"
                )
            color_log_service = f"\033[31m{log_service} at {timestamp}\033[00m"
        elif log_status == "na":
            log_service = (
                f"{num_sensor} Sensor Failed {sensor_status} Monitoring with Interval {interval_data} Seconds"
                f"Protocol N/A"
                )

        return log_service, color_log_service
        

    def convertColumnToRows(data):
        """
        Convert column-based sensor data into a list of row-based dictionaries.

        The input dictionary contains keys mapped to lists, for example:
            {
                "sensorId": [1, 2, 3],
                "sensorValue": [10, 20, 30],
                "sensorCondition": ["OK", "Warning", "OK"],
                "numSensor": 3
            }

        This function transforms it into a row-oriented structure:
            [
                {"sensorId": 1, "sensorValue": 10, "sensorCondition": "OK"},
                {"sensorId": 2, "sensorValue": 20, "sensorCondition": "Warning"},
                {"sensorId": 3, "sensorValue": 30, "sensorCondition": "OK"}
            ]

        Args:
            data (dict): A dictionary where most keys map to lists of equal length,
                        and "numSensor" specifies the expected number of rows.

        Returns:
            list[dict]: A list of dictionaries where each dictionary represents one sensor record.
        """

        num = data["numSensor"]
        result = []
        for i in range(num):
            # Build a single row: extract the i-th item of every list in the dictionary
            row = {
                key: value[i]
                for key, value in data.items()
                if isinstance(value, list)  # Only convert keys that contain list-type column data
            }
            result.append(row)
        return result


    def groupByCondition(sensor_list):
        """
        Group a list of sensor dictionaries by their sensor condition.

        Input example:
            [
                {"sensorId": 1, "sensorCondition": "OK"},
                {"sensorId": 2, "sensorCondition": "Warning"},
                {"sensorId": 3, "sensorCondition": "OK"}
            ]

        Output:
            {
                "OK": [
                    {"sensorId": 1, "sensorCondition": "OK"},
                    {"sensorId": 3, "sensorCondition": "OK"}
                ],
                "Warning": [
                    {"sensorId": 2, "sensorCondition": "Warning"}
                ]
            }

        Args:
            sensor_list (list[dict]): List of sensor records.

        Returns:
            dict[str, list]: Dictionary grouping sensors by the value of "sensorCondition".
        """
        grouped = {}
        for sensor in sensor_list:
            # Default condition is "Unknown" if missing
            condition = sensor.get("sensorCondition", "Unknown")

            # Initialize the list if this condition is encountered for the first time
            if condition not in grouped:
                grouped[condition] = []

            # Add the sensor to the corresponding condition group
            grouped[condition].append(sensor)

        return grouped


    def runAlarm(num, alarmData, globalVariable):
        projectData = generalFunction.getProjectSetting()
        protocolMonitoring = projectData['protocol'] # 1: HTTP, 2: MQTT, 3: SNMP
        timestamp = times.getDatetime()
        deviceSetting = dbFunction.getDeviceSetting()
        serverConfig = serverFunction.getServerConfig()    
        tolerancePack = []
        idAlarmMonitorLog = alarmData[num]['id']
        sensorAlarmPack = json.loads(alarmData[num]['data'])
        sensorAlarmList = list(sensorAlarmPack.keys())
        timestampAlarm = alarmData[num]['timestamp'] 
        timestampAlarmUTC = times.convertToUTC(timestampAlarm)
        typeAlarm = alarmData[num]['tipe'] 
        
        ### CHECK TOLERANCE DATA ###
        tolerancePack = MonitoringFunction.alarmMonitoringProcess.checkToleranceAlarmData(sensorAlarmList, timestampAlarm, tolerancePack)
        ### CHECK ROUTINE MONITOR & LOG DATA ###
        timestampAlarm = MonitoringFunction.alarmMonitoringProcess.checkLogSensorRoutine(idAlarmMonitorLog, sensorAlarmList, typeAlarm, timestampAlarm) 
        
        ### SEND ALARM MONITORING DATA ###
        if str(protocolMonitoring) == "1":
            dataPackAlarm = {"node_id": deviceSetting['uid'], "data": sensorAlarmPack, "timestamp": str(timestampAlarmUTC), "status": str(typeAlarm)}
            attemptMonitoring = 1
            resultMonitoring = httpProtocolFunction.runPostMethod(serverConfig['http'], "receiver", dataPackAlarm)
        
            if resultMonitoring['state'] == "Success": 
                globalVariable["countAlarm"] += 1
                statusBuffer = 1
                LogMonitoringDB.updateAlarm(resultMonitoring['state_code'], statusBuffer, attemptMonitoring, idAlarmMonitorLog)
        
            else:
                statusBuffer = 0
                LogMonitoringDB.updateAlarm(resultMonitoring['state_code'], statusBuffer, attemptMonitoring, idAlarmMonitorLog)
        
        elif str(protocolMonitoring) == "2":
            dataPackAlarm = {"node_id": deviceSetting['uid'], "data": sensorAlarmPack, "timestamp": str(timestampAlarmUTC), "status": str(typeAlarm)}
            attemptMonitoring = 1
            resultMonitoring = MqttProtocolFunction.runPublish(serverConfig['mqtt'], "data", dataPackAlarm, globalVariable)
        
            if resultMonitoring['state'] == "Success": 
                globalVariable["countAlarm"] += 1
                statusBuffer = 1
                LogMonitoringDB.updateAlarm(str(resultMonitoring['state_code']), statusBuffer, attemptMonitoring, idAlarmMonitorLog)
        
            else:
                statusBuffer = 0
                LogMonitoringDB.updateAlarm(str(resultMonitoring['state_code']), statusBuffer, attemptMonitoring, idAlarmMonitorLog)
        
        else:
            resultMonitoring = {"state": "Failed", "log": "Protocol N/A", "state_code": "444", "payload": {}} 
            statusBuffer = 0
            
        ### SEND ALARM TOLERANCE MONITORING DATA ###
        if len(tolerancePack) > 0:
            threadTolerance = generalFunction.ThreadWithReturnValues(target=LogMonitoringDBonitoringFunction.runAlarmTolerance, args=(deviceSetting, protocolMonitoring, serverConfig, 
                                                                                                                        tolerancePack, globalVariable))
            threadTolerance.start()
        ############################################
        
        if statusBuffer == 0:
            log = f"Status Code {resultMonitoring['state_code']}"       
            logService = f"Running {globalVariable['countAlarm']} of {len(alarmData)} Alarm Data | {log}"
        
        else:
            logService = f"Running {globalVariable['countAlarm']} of {len(alarmData)} Alarm Data"
        
        SystemServiceDB.updateStatusByName(logService, timestamp, globalVariable['serviceName'])
        resultAlarm = {"state": statusBuffer, "message": resultMonitoring}
        return resultAlarm


    def runAlarmTolerance(deviceSetting, protocolMonitoring, serverConfig, tolerancePack, globalVariable):
        for y in range(len(tolerancePack)):
            typeMonitoring, attemptMonitoring = 11, 1
            sensorTolerancePack = tolerancePack[y]['data']
            timestampTolerance = str(tolerancePack[y]['timestamp'])
            timestampToleranceUtc = times.convertToUTC(timestampTolerance)
        
            if str(protocolMonitoring) == "1":
                dataPackAlarmTolerance = {"node_id": deviceSetting['uid'], "data": sensorTolerancePack, "timestamp": str(timestampToleranceUtc), "status": str(typeMonitoring)}
                resultMonitoring = httpProtocolFunction.runPutMethod(serverConfig['http'], 'update', dataPackAlarmTolerance)

                if resultMonitoring['state'] == "Success":  
                    statusBuffer = 1
                    LogMonitoringDB.insert(json.dumps(sensorTolerancePack), resultMonitoring['state_code'], statusBuffer, timestampTolerance, typeMonitoring, attemptMonitoring) 

                else:
                    statusBuffer = 0 
                    LogMonitoringDB.insert(json.dumps(sensorTolerancePack), resultMonitoring['state_code'], statusBuffer, timestampTolerance, typeMonitoring, attemptMonitoring) 
                
            elif str(protocolMonitoring) == "2":
                dataPackAlarmTolerance = {"node_id": deviceSetting['uid'], "data": sensorTolerancePack, "timestamp": timestampToleranceUtc, "status": str(typeMonitoring)}
                resultMonitoring = MqttProtocolFunction.runPublish(serverConfig['mqtt'], "data", dataPackAlarmTolerance, globalVariable)
            
                if resultMonitoring['state'] == "Success": 
                    statusBuffer = 1
                    LogMonitoringDB.insert(json.dumps(sensorTolerancePack), resultMonitoring['state_code'], statusBuffer, timestampTolerance, typeMonitoring, attemptMonitoring)
            
                else:
                    statusBuffer = 0
                    LogMonitoringDB.insert(json.dumps(sensorTolerancePack), resultMonitoring['state_code'], statusBuffer, timestampTolerance, typeMonitoring, attemptMonitoring)
            
            else:
                pass       


    def runBuffer(num, bufferData, serverConfig, globalVariable):
        timestamp = times.getDatetime()
        deviceSetting = dbFunction.getDeviceSetting()
        typeData = bufferData[num]['tipe']
        
        if int(typeData) == 9 or int(typeData) == 10: state = '0'
        elif int(typeData) == 1: state = '5'
        elif int(typeData) == 2: state = '6'
        elif int(typeData) == 3: state = '7'
        elif int(typeData) == 4: state = '8'
        elif int(typeData) == 11: state = '11'
        else: state = '99'
            
        bufferTimestamp = bufferData[num]['timestamp']
        bufferTimestampUTC = times.convertToUTC(bufferTimestamp)
        dataPack = json.loads(bufferData[num]['data'])
        sensorIdList = list(dataPack.keys())
        sensorValueList = list(dataPack.values())
        numSensor = len(sensorIdList) 
        packedData = packData.dataPack(node_id=deviceSetting['uid'], id=sensorIdList, value=sensorValueList, size=numSensor, timestamp=bufferTimestampUTC, state=state)
        
        projectData = generalFunction.getProjectSetting()
        protocolMonitoring = projectData['protocol'] # 1: HTTP, 2: MQTT, 3: SNMP
        if str(protocolMonitoring) == "1":
        
            if state == '11':
                resultMonitoring = httpProtocolFunction.runPutMethod(serverConfig['http'], "update", packedData)
        
            else:
                resultMonitoring = httpProtocolFunction.runPostMethod(serverConfig['http'], "receiver", packedData)
        
            if resultMonitoring["state"] == "Success":
                globalVariable["countBuffer"] += 1
                LogMonitoringDB.updateBuffer(int(bufferData[num]['attempt']) + 1, bufferData[num]['id'])
                resultBuffer = 1
        
            else:
                LogMonitoringDB.updateAttempt(int(bufferData[num]['attempt']) + 1, bufferData[num]['id'])
                resultBuffer = 0
        
        elif str(protocolMonitoring) == "2":
            resultMonitoring = MqttProtocolFunction.runPublish(serverConfig['mqtt'], "data", packedData, globalVariable)
        
            if resultMonitoring["state"] == "Success":
                globalVariable["countBuffer"] += 1
                LogMonitoringDB.updateBuffer(int(bufferData[num]['attempt']) + 1, bufferData[num]['id'])
                resultBuffer = 1
        
            else:
                LogMonitoringDB.updateAttempt(int(bufferData[num]['attempt']) + 1, bufferData[num]['id'])
                resultBuffer = 0
        
        else:
            resultMonitoring = {"state": "Failed", "log": "Protocol N/A", "state_code": "444", "payload": {}} 
            resultBuffer = 0
        
        if resultBuffer == 0:
            log = f"Status Code {resultMonitoring['state_code']}"       
            logService = f"Running {globalVariable['countBuffer']} of {len(bufferData)} Buffer Data | {log}"
        
        else:
            logService = f"Running {globalVariable['countBuffer']} of {len(bufferData)} Buffer Data"
        
        SystemServiceDB.updateStatusByName(logService, timestamp, globalVariable['serviceName'])
        resultBuffer = {"state": resultBuffer, "message": resultMonitoring}
        return resultBuffer


    class alarmMonitoringProcess():
        def checkToleranceAlarmData(sensorAlarmList, timestampAlarm, tolerancePack):
            for x in range(len(sensorAlarmList)):
                checkAlarm = LogAlarmDB.selectBySensorFirstAlarmTime(sensorAlarmList[x], timestampAlarm)

                if len(checkAlarm) == 1:
                    alarmId = checkAlarm[0]["id"]
                    toleranceData = LogToleranceAlarmDB.selectByAlarm(alarmId)

                    if len(toleranceData) > 0:
                        for y in range(len(toleranceData)):
                            valueTolerance = toleranceData[y]["value"]
                            timestampTolerance = toleranceData[y]["timestamp"]
                            checkRoutine = LogMonitoringDB.selectRoutineByTimeOnly(timestampTolerance)

                            if len(checkRoutine) == 1:
                                sensorPackRoutine = json.loads(checkRoutine[0]["data"])
                                sensorListRoutine = list(sensorPackRoutine.keys())

                                for z in range(len(sensorListRoutine)):
                                    if sensorListRoutine[z] == sensorAlarmList[x]:
                                        sensorTolerancePack = packData.sensorPack([sensorAlarmList[x]], [valueTolerance], 1)

                                        tolerancePack.append({"data": sensorTolerancePack, "timestamp": timestampTolerance})
                            checkLog = LogSensorDB.selectRoutineBySensorTime(sensorAlarmList[x], timestampTolerance)
                            if len(checkLog) == 1:
                                idLog = checkLog[0]["id"]
                                LogSensorDB.updateValue(valueTolerance, idLog)    

                    LogAlarmDB.updateFlag(2, alarmId)       
            return tolerancePack       


        def checkLogSensorRoutine(idAlarmMonitorLog, sensorList, typeAlarm, timestampAlarm):
            check = 0
            timestampNew = timestampAlarm + datetime.timedelta(seconds=1)
            checkRoutine = LogMonitoringDB.selectRoutineByTimeOnly(timestampAlarm)
            if len(checkRoutine) == 1:
                check += 1
                sensorListRoutine = json.loads(checkRoutine[0]["data"])
                sensorListRoutine = list(sensorListRoutine.keys())
                
                for y in range(len(sensorList)):
                    for z in range(len(sensorListRoutine)):
                        if sensorList[y] == sensorListRoutine[z]:
                            LogMonitoringDB.updateTimestamp(timestampNew, idAlarmMonitorLog)
                            checkSensor = LogSensorDB.selectByAlarmSensorTime(sensorList[y], typeAlarm, timestampAlarm)
                            
                            if len(checkSensor) == 1:
                                LogSensorDB.updateTimestamp(timestampNew, checkSensor[0]["id"])    
                timestampAlarm = timestampAlarm + datetime.timedelta(seconds=1)
            
            if check == 0:
                check2 = 0
                
                for y in range(len(sensorList)):
                    checkSensor = LogSensorDB.selectRoutineBySensorTime(sensorList[y], timestampAlarm)
                    
                    if len(checkSensor) == 1:
                        checkAlarm = LogSensorDB.selectByAlarmSensorTime(sensorList[y], typeAlarm, timestampAlarm)
                        
                        if len(checkAlarm) == 1:
                            LogSensorDB.updateTimestamp(timestampNew, checkAlarm[0]["id"])
                            check2 += 1
                
                if check2 > 0:
                    LogMonitoringDB.updateTimestamp(timestampNew, idAlarmMonitorLog)
                    timestampAlarm = timestampAlarm + datetime.timedelta(seconds=1)


        def clearAlarmData():
            alarmData = LogAlarmDB.selectByFlag(2)
            for x in range(len(alarmData)):
                alarmId = alarmData[x]["id"]
                checkAlarm = SensorListDB.selectByAlarmId(alarmId)
                
                if len(checkAlarm) == 0:
                    LogAlarmDB.deleteById(alarmId)
                    LogToleranceAlarmDB.deleteByAlarmId(alarmId)


        def updateAlarmFlag():
            alarmData = LogAlarmDB.selectByFlag(1)
            for x in range(len(alarmData)):
                alarmId = alarmData[x]["id"]
                checkAlarm = SensorListDB.selectByAlarmId(alarmId)
                
                if len(checkAlarm) == 0: 
                    LogAlarmDB.updateFlag(2, alarmId)

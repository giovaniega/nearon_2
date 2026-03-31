from collections import defaultdict
import json
import re
import sys
import time

from pymodbus.client.sync import ModbusSerialClient as ModbusClient
from pymodbus.client.sync import ModbusTcpClient
import requests
import RPi.GPIO as GPIO

sys.path.append('/home/connex/library')
from SynapsisLibrary import times
sys.path.append('/home/connex/project/database')
from query_project_db import SensorListDB, RtuDeviceDB
sys.path.append("/home/connex/project/function")
from actuatorFunction import ActuatorFunction
from generalFunction import generalFunction
from semaphore_module import SemaphoreModule

class ActuatorRTU():
    def run(global_variable, actuator_run, actuator_data):
        parameter_group = ActuatorFunction.getParameterGroupActuator(global_variable["number"])
        parameter_list = ActuatorFunction.getParameterListActuator(global_variable["number"])
        result_action = {"state": [], "value": [], "summary": "", "message": []}
        if len(actuator_data) > 0:
            port = generalFunction.checkUSBDevice(parameter_group["port"])
            port = port[1]
            if port != "N/A": 
                port = f"/dev/{port}"
                try:
                    rtu_object = ModbusClient(method="rtu", port=port, baudrate=int(parameter_group["baudrate"]), parity='N', stopbits=1, bytesize=8)
                except Exception as e:
                    rtu_object = None
                if rtu_object != None:
                    success_run = 0
                    for x in range(len(actuator_data)):
                        try:
                            if actuator_run["action"][x] == True:
                                actuator_custom_id = actuator_data[x]["actuator_custom_id"]
                                rtu_number = actuator_custom_id[actuator_custom_id.lower().find("rtu") + 3:]
                                slave_id = int(RtuDeviceDB.selectByNumber(rtu_number)[0]["slave_id"])
                                address = int(parameter_list[actuator_data[x]["actuator_custom_id"]]["address"])
                                divider = float(parameter_list[actuator_data[x]["actuator_custom_id"]]["divider"])
                                if address > 40000:
                                    result = rtu_object.write_register(address=address-40001, value=int(int(actuator_run["value"][x]) * divider), unit=slave_id)
                                else:
                                    result = rtu_object.write_coil(address=address-1, value=int(int(actuator_run["value"][x]) * divider), unit=slave_id)
                                if result.isError() == False:
                                    result_state, result_value = True, result.value
                                    result_action["message"].append("Success")
                                    success_run += 1
                                else:
                                    result_state, result_value = False, None
                                    result_action["message"].append(result.message)
                            else:
                                result_state, result_value= False, None
                                result_action["message"].append("Skip Run")
                        except Exception as e:
                            result_state, result_value = False, None
                            result_action["message"].append(str(e))
                        result_action["state"].append(result_state)
                        result_action["value"].append(result_value)
                    result_action["summary"] = f"Success Run {success_run} of {actuator_run['count']} Actuator from {len(actuator_data)} Actuator"
                else:
                    result_action["state"].append(False)
                    result_action["value"].append(None)
                    result_action["message"].append("RTU Device Not Found")
                    result_action["summary"] = "RTU Device Not Found"    
            else:
                result_action["state"].append(False)
                result_action["value"].append(None)
                result_action["message"].append("Port N/A")
                result_action["summary"] = "Port N/A"
        else:
            result_action["summary"] = "No Actuator Data"
        # print(result_action)
        return result_action


class DigitalOutput:
    # def initializeRelay(self):
    #     if not self.initialize:
    #         self.actuatorAction(self.pin, "0")
    #         ActuatorDB.updateValueInitialize(self.value, self.time, self.id)
    #         print("Relay turned off during initialization.")
    #         self.initialize = True


    def actuatorAction(pin, value, global_variable):
        status_action = ""
        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(pin, GPIO.OUT)
        
        if str(value) == "1":
            GPIO.output(pin, GPIO.HIGH)
            global_variable["logger"].debug(f"Status Digital Output {pin} : {value} (ON)")
            status_action = "on"
        
        elif str(value) == "0":
            GPIO.output(pin, GPIO.LOW)
            global_variable["logger"].debug(f"Status Digital Output {pin} : {value} (OFF)")
            status_action = "off"
        
        else:
            GPIO.output(pin, GPIO.LOW)
            global_variable["logger"].debug(f"Status Digital Output {pin} : {value} (Unknown)")
            status_action = "unknown"
        
        return status_action


    def run(global_variable, actuator_run, actuator_data):
        parameter_list = ActuatorFunction.getParameterListActuator(global_variable["number"])
        result_action = {"state": [], "value": [], "summary": "", "message": []}
        if len(actuator_data) > 0:
            success_run = 0
            for x in range(len(actuator_data)):
                try:
                    pin = int(parameter_list[actuator_data[x]["actuator_custom_id"]]["pin"])
                    value = actuator_run["value"][x]
                    result = DigitalOutput.actuatorAction(pin, value, global_variable)
                    if result != "unknown":
                        result_state, result_value = True, value
                        result_action["message"].append("Success")
                        success_run += 1
                        
                    else:
                        result_state, result_value = False, None
                        result_action["message"].append("Unknown Action")
                        
                except Exception as e:
                    result_state, result_value = False, None
                    result_action["message"].append(str(e))
                
                result_action["state"].append(result_state)
                result_action["value"].append(result_value)
            
            result_action["summary"] = f"Success Run {success_run} of {actuator_run['count']} Actuator from {len(actuator_data)} Actuator"  
                
        else:
            result_action["summary"] = "No Actuator Data"
        
        return result_action
    

class ActuatorModbusRTU:
    def run(global_variable, actuator_run, actuator_data):
        # 1. Inisialisasi Data Dasar
        parameter_list = ActuatorFunction.getParameterListActuator(global_variable["number"])
        result_action = {"state": [], "value": [], "summary": "", "message": [], "connection": True}
        grouped = defaultdict(list)
        success_run = 0
        
        if not actuator_data:
            result_action["summary"] = "No Actuator Data"
            return result_action

        # 2. Grouping Actuators berdasarkan Koneksi (Port, Baudrate, Slave ID, Function Code)
        for i, data in enumerate(actuator_data):
            custom_id = data["actuator_custom_id"]
            param = parameter_list.get(custom_id)
            
            if not param:
                continue

            # Update data actuator dengan parameter dan nilai run
            data.update({
                "param": param,
                "run_action": actuator_run["action"][i],
                "run_value": actuator_run["value"][i]
            })
            
            key = (param["port"], param["baudrate"], param["slave_id"], param["function_code"])
            grouped[key].append(data)

        # 3. Helper function untuk mencatat hasil ke result_action
        def record_result(state, value, message, count=1, connection=True):
            for _ in range(count):
                result_action["state"].append(state)
                result_action["value"].append(value)
                result_action["message"].append(message)
            result_action["connection"] = connection

        # 4. Eksekusi Modbus per Group
        for key, actuators in grouped.items():
            port_raw, baudrate, slave_id, function_code = key
            
            # Sort berdasarkan alamat untuk efisiensi mapping
            actuators.sort(key=lambda x: x["param"]["address"])
            address_list, value_list = [], []
            write_metadata = [] # (address, length, divider)
            
            for act in actuators:
                p = act["param"]
                # Konversi Alamat (Hex atau Dec)
                base_addr = int(p["address"], 16) if p["address_type"] != '0' else int(p["address"])
                final_addr = base_addr - 1 if p["address_mode"] == '1' else base_addr
                
                address_list.append(final_addr)
                
                # Tentukan nilai yang akan dikirim
                if act["run_action"]:
                    val = int(act["run_value"])
                    write_metadata.append((final_addr, int(p["length"]), p["divider"]))
                else:
                    val = int(act["last_action_value"]) if act["last_action_value"] is not None else 0
                
                value_list.append(val)

            # Cek ketersediaan Port
            _, usb_port = generalFunction.checkUSBDevice(port_raw)
            if usb_port == "N/A":
                record_result(False, None, "Port N/A", len(actuators), False)
                continue

            # Menyiapkan payload data (Mapping ke full range address)
            min_addr, max_addr = min(address_list), max(address_list)
            max_len = max(int(a["param"]["length"]) for a in actuators)
            full_payload = [0] * (max_addr - min_addr + max_len)

            for i, addr in enumerate(address_list):
                full_payload[addr - min_addr] = value_list[i]

            # check apakah modbus sedang digunakan
            semaphore = SemaphoreModule(f"modbus_{usb_port}", 1, 10, 0.1)
            with semaphore:
            # 5. Komunikasi ke Hardware
                try:
                    client = ModbusClient(method="rtu", port=f"/dev/{usb_port}", 
                                        baudrate=int(baudrate), parity='N', stopbits=1, bytesize=8)
                    
                    if not client.connect():
                        record_result(False, None, "RTU Device Connection Failed", len(actuators), False)
                        continue

                    # Pilih function code
                    if str(function_code) == "0":
                        res = client.write_coils(min_addr, full_payload, unit=int(slave_id))
                    elif str(function_code) == "2":
                        res = client.write_registers(min_addr, full_payload, unit=int(slave_id))
                    else:
                        record_result(False, None, "Function Code Not Supported", len(actuators))
                        continue

                    # 6. Evaluasi Hasil
                    if res and not res.isError():
                        record_result(True, True, "Success", len(actuators))
                        success_run += len(write_metadata)
                    else:
                        msg = res.message if res else "Unknown Error"
                        record_result(False, None, msg, len(actuators))
                    
                    client.close()

                except Exception as e:
                    record_result(False, None, f"Exception: {str(e)}", len(actuators), False)

        # 7. Final Summary
        result_action["summary"] = (f"Success Run {success_run} of {actuator_run['count']} "
                                   f"Actuators from {len(actuator_data)} Total")
        # print(f"result_action : {result_action}")
        return result_action


class ActuatorModbusTCP:
    def run(global_variable, actuator_run, actuator_data):
        # 1. Inisialisasi Data Dasar
        parameter_list = ActuatorFunction.getParameterListActuator(global_variable["number"])
        result_action = {"state": [], "value": [], "summary": "", "message": [], "connection": True}
        grouped = defaultdict(list)
        success_run = 0
        
        if not actuator_data:
            result_action["summary"] = "No Actuator Data"
            return result_action

        # 2. Grouping Actuators berdasarkan Koneksi (IP:Port, Slave ID, Function Code)
        for i, data in enumerate(actuator_data):
            custom_id = data["actuator_custom_id"]
            param = parameter_list.get(custom_id)
            
            if not param:
                continue

            # Update data actuator dengan parameter dan nilai run
            data.update({
                "param": param,
                "run_action": actuator_run["action"][i],
                "run_value": actuator_run["value"][i]
            })
            
            key = (param["port"], param["slave_id"], param["function_code"])
            grouped[key].append(data)

        # 3. Helper function untuk mencatat hasil ke result_action
        def record_result(state, value, message, count=1, connection=True):
            for _ in range(count):
                result_action["state"].append(state)
                result_action["value"].append(value)
                result_action["message"].append(message)
            result_action["connection"] = connection

        # 4. Eksekusi Modbus per Group
        for key, actuators in grouped.items():
            port_raw, slave_id, function_code = key
            
            # Parse IP dan Port dari format "ip:port"
            try:
                if ":" in port_raw:
                    ip, port = port_raw.split(":")
                    port = int(port)
                else:
                    record_result(False, None, "Invalid Port Format (expected ip:port)", len(actuators), False)
                    continue
            except Exception as e:
                record_result(False, None, f"Port Parse Error: {str(e)}", len(actuators), False)
                continue
            
            # Sort berdasarkan alamat untuk efisiensi mapping
            actuators.sort(key=lambda x: x["param"]["address"])
            address_list, value_list = [], []
            write_metadata = [] # (address, length, divider)
            
            for act in actuators:
                p = act["param"]
                # Konversi Alamat (Hex atau Dec)
                base_addr = int(p["address"], 16) if p["address_type"] != '0' else int(p["address"])
                final_addr = base_addr - 1 if p["address_mode"] == '1' else base_addr
                
                address_list.append(final_addr)
                
                # Tentukan nilai yang akan dikirim
                if act["run_action"]:
                    val = int(act["run_value"])
                    write_metadata.append((final_addr, int(p["length"]), p["divider"]))
                else:
                    val = int(act["last_action_value"]) if act["last_action_value"] is not None else 0
                
                value_list.append(val)

            # Menyiapkan payload data (Mapping ke full range address)
            min_addr, max_addr = min(address_list), max(address_list)
            max_len = max(int(a["param"]["length"]) for a in actuators)
            full_payload = [0] * (max_addr - min_addr + max_len)

            for i, addr in enumerate(address_list):
                full_payload[addr - min_addr] = value_list[i]

            # 5. Komunikasi ke Hardware
            try:
                client = ModbusTcpClient(host=ip, port=port)
                
                if not client.connect():
                    record_result(False, None, "TCP Device Connection Failed", len(actuators), False)
                    continue
                
                if not client.is_socket_open():
                    record_result(False, None, "TCP Socket Not Open", len(actuators), False)
                    client.close()
                    continue

                # Pilih function code
                if str(function_code) == "0":
                    res = client.write_coils(min_addr, full_payload, unit=int(slave_id))
                elif str(function_code) == "2":
                    res = client.write_registers(min_addr, full_payload, unit=int(slave_id))
                else:
                    record_result(False, None, "Function Code Not Supported", len(actuators))
                    client.close()
                    continue

                # 6. Evaluasi Hasil
                if res and not res.isError():
                    record_result(True, True, "Success", len(actuators))
                    success_run += len(write_metadata)
                else:
                    msg = res.message if res else "Unknown Error"
                    record_result(False, None, msg, len(actuators))
                
                client.close()

            except Exception as e:
                record_result(False, None, f"Exception: {str(e)}", len(actuators), False)

        # 7. Final Summary
        result_action["summary"] = (f"Success Run {success_run} of {actuator_run['count']} "
                                   f"Actuators from {len(actuator_data)} Total")
        # print(f"result_action : {result_action}")
        return result_action


        # if len(actuator_data) > 0:
        #     port = generalFunction.checkUSBDevice(parameter_group["port"])
        #     port = port[1]
        #     if port != "N/A": 
        #         port = f"/dev/{port}"
        #         try:
        #             rtu_object = ModbusClient(method="rtu", port=port, baudrate=int(parameter_group["baudrate"]), parity='N', stopbits=1, bytesize=8)
        #         except Exception as e:
        #             rtu_object = None
        #         if rtu_object != None:
        #             success_run = 0
        #             for x in range(len(actuator_data)):
        #                 try:
        #                     if actuator_run["action"][x] == True:
        #                         actuator_custom_id = actuator_data[x]["actuator_custom_id"]
        #                         rtu_number = actuator_custom_id[actuator_custom_id.lower().find("rtu") + 3:]
        #                         slave_id = int(RtuDeviceDB.selectByNumber(rtu_number)[0]["slave_id"])
        #                         address = int(parameter_list[actuator_data[x]["actuator_custom_id"]]["address"])
        #                         divider = float(parameter_list[actuator_data[x]["actuator_custom_id"]]["divider"])
        #                         if address > 40000:
        #                             result = rtu_object.write_register(address=address-40001, value=int(int(actuator_run["value"][x]) * divider), unit=slave_id)
        #                         else:
        #                             result = rtu_object.write_coil(address=address-1, value=int(int(actuator_run["value"][x]) * divider), unit=slave_id)
        #                         if result.isError() == False:
        #                             result_state, result_value = True, result.value
        #                             result_action["message"].append("Success")
        #                             success_run += 1
        #                         else:
        #                             result_state, result_value = False, None
        #                             result_action["message"].append(result.message)
        #                     else:
        #                         result_state, result_value= False, None
        #                         result_action["message"].append("Skip Run")
        #                 except Exception as e:
        #                     result_state, result_value = False, None
        #                     result_action["message"].append(str(e))
        #                 result_action["state"].append(result_state)
        #                 result_action["value"].append(result_value)
        #             result_action["summary"] = f"Success Run {success_run} of {actuator_run['count']} Actuator from {len(actuator_data)} Actuator"
        #         else:
        #             result_action["state"].append(False)
        #             result_action["value"].append(None)
        #             result_action["message"].append("RTU Device Not Found")
        #             result_action["summary"] = "RTU Device Not Found"    
        #     else:
        #         result_action["state"].append(False)
        #         result_action["value"].append(None)
        #         result_action["message"].append("Port N/A")
        #         result_action["summary"] = "Port N/A"
        # else:
        #     result_action["summary"] = "No Actuator Data"
        # # print(result_action)
        # return result_action
  

class DummyActuator:
    def run(global_variable, actuator_run, actuator_data):
        result_action = {"state": [], "value": [], "summary": "", "message": []}
        if len(actuator_data) > 0:
            success_run = 0
            for x in range(len(actuator_data)):
                result_action["state"].append(True)
                result_action["value"].append(actuator_run["value"][x])
                result_action["message"].append("Success")
                success_run += 1
            result_action["summary"] = f"Success Run {success_run} of {actuator_run['count']} Actuator from {len(actuator_data)} Actuator"
        else:
            result_action["summary"] = "No Actuator Data"
        return result_action


def actuatorAC(actuator_custom_id, value):
   def sendCommand(actuator_custom_id, value, swing, temp, url_ac):
      headers = {"content-type": "application/json"} 
      data_json = json.dumps({'ac':str(actuator_custom_id), 'state':str(value), 'swing':swing, 'temp':str(temp)})
      send = requests.post(url=url_ac, data=data_json, headers=headers, timeout=10)
      state = send.status_code
      return send.json(), state  
      
   status, num = None, 0 
   actuator_custom_id = actuator_custom_id.replace("remote","")
   parameterActuator = ActuatorFunction.getParameterListActuator(actuator_custom_id)  
   try:   
      url_ac = f"http://{parameterActuator['ip']}{parameterActuator['endpoint']}"
      response_state = None
      while num < 1:
         num += 1
         timestamp = times.getDatetime()
         send, state = sendCommand(actuator_custom_id, value, parameterActuator['swing'], parameterActuator['temperature'], url_ac)
         if state == 200:
            response_state = send['data']['state']  # Mengakses state dari respons JSON
            SensorListDB.updateValue(response_state, timestamp, "stateAc" + str(actuator_custom_id))
            status = "Action Success"
         else:
            status = "Action Error"
         time.sleep(1) 
         
   except Exception as e:
      num = 1          
      state = 404
      status = f"Action Failed - {str(e)}"

   status = str(status) + " | " + str(num) + "x Action"   
   return status
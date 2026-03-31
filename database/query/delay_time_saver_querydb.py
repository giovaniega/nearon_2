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

class DelayTimeSaverDB():
    def select():
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM delayTimeSaverDB"
        fetchall = sql.selectNoInput(connection, query)
        return fetchall
    

    def insert(id, custom_id, time):
        connection = sql.connect(host, database, username, password)
        query = "INSERT INTO delayTimeSaverDB (id, custom_id, time) VALUES (%s, %s, %s)"
        value = (id, custom_id, time)
        action = sql.execute(connection, query, value)
        return action
    

    def delete(id):
        connection = sql.connect(host, database, username, password)
        query = "DELETE FROM delayTimeSaverDB WHERE id = %s"
        value = (id,)
        action = sql.execute(connection, query, value)
        return action


    def selectByCustomId(custom_id):
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM delayTimeSaverDB WHERE custom_id = %s"
        value = (custom_id,)
        fetchall = sql.selectWithInput(connection, query, value)
        return fetchall


    def updateByCustomId(custom_id, time):
        connection = sql.connect(host, database, username, password)
        query = "UPDATE delayTimeSaverDB SET time = %s WHERE custom_id = %s"
        value = (time, custom_id)
        action = sql.execute(connection, query, value)
        return action
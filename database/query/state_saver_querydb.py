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

class StateSaverDB():
    def select():
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM stateSaverDB"
        fetchall = sql.selectNoInput(connection, query)
        return fetchall
    

    def insert(id, custom_id, state):
        connection = sql.connect(host, database, username, password)
        query = "INSERT INTO stateSaverDB (id, custom_id, state) VALUES (%s, %s, %s)"
        value = (id, custom_id, state)
        action = sql.execute(connection, query, value)
        return action
    

    def delete(id):
        connection = sql.connect(host, database, username, password)
        query = "DELETE FROM stateSaverDB WHERE id = %s"
        value = (id,)
        action = sql.execute(connection, query, value)
        return action


    def selectByCustomId(custom_id):
        connection = sql.connect(host, database, username, password)
        query = "SELECT * FROM stateSaverDB WHERE custom_id = %s"
        value = (custom_id,)
        fetchall = sql.selectWithInput(connection, query, value)
        return fetchall


    def updateByCustomId(custom_id, state):
        connection = sql.connect(host, database, username, password)
        query = "UPDATE stateSaverDB SET state = %s WHERE custom_id = %s"
        value = (state, custom_id)
        action = sql.execute(connection, query, value)
        return action
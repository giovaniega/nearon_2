import json
import sys
import time

# Load your specific library
sys.path.append('/home/connex/library')
from SynapsisLibrary import sql

def openDB():
    with open('/home/connex/project/database/dbNearonProject.json', 'r') as f:
        db = json.load(f)
        host = db['host']
        database = db['database']
        username = db['username']
        password = db['password']
    return host, database, username, password

# Global DB Credentials
HOST, DATABASE, USERNAME, PASSWORD = openDB()

HOST, DATABASE, USERNAME, PASSWORD = openDB()

class SemaphoreQueryDB:
    @staticmethod
    def cleanup_stale(name, ttl):
        connection = sql.connect(HOST, DATABASE, USERNAME, PASSWORD)
        expiry_limit = time.time() - ttl
        query = "DELETE FROM semaphoreDB WHERE semaphore_name = %s AND last_seen < %s"
        sql.execute(connection, query, (name, expiry_limit))

    @staticmethod
    def try_claim_slot(name, slot, holder_id):
        """Atomic attempt to take a slot."""
        connection = sql.connect(HOST, DATABASE, USERNAME, PASSWORD)
        query = """
            INSERT INTO semaphoreDB (semaphore_name, slot_id, holder_id, last_seen)
            VALUES (%s, %s, %s, %s)
        """
        try:
            sql.execute(connection, query, (name, slot, holder_id, time.time()))
            return True
        except:
            return False

    @staticmethod
    def verify_ownership(name, slot, holder_id):
        """The 'Double Check': Ensures WE are actually the ones in the slot."""
        connection = sql.connect(HOST, DATABASE, USERNAME, PASSWORD)
        query = "SELECT holder_id FROM semaphoreDB WHERE semaphore_name = %s AND slot_id = %s"
        result = sql.selectWithInput(connection, query, (name, slot))
        if result and len(result) > 0:
            # Check if the ID in the DB matches this program's ID
            return result[0]['holder_id'] == holder_id
        return False

    @staticmethod
    def update_heartbeat(name, slot, holder_id):
        connection = sql.connect(HOST, DATABASE, USERNAME, PASSWORD)
        query = """
            UPDATE semaphoreDB SET last_seen = %s 
            WHERE semaphore_name = %s AND slot_id = %s AND holder_id = %s
        """
        sql.execute(connection, query, (time.time(), name, slot, holder_id))

    @staticmethod
    def release_slot(name, slot, holder_id):
        connection = sql.connect(HOST, DATABASE, USERNAME, PASSWORD)
        query = "DELETE FROM semaphoreDB WHERE semaphore_name = %s AND slot_id = %s AND holder_id = %s"
        sql.execute(connection, query, (name, slot, holder_id))
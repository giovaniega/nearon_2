import uuid
import time
import sys

sys.path.append('/home/connex/project/database')
from query_project_db import SemaphoreQueryDB


class SemaphoreModule:
    def __init__(self, name, value=1, ttl=30, poll_interval=0.5):
        self.db = SemaphoreQueryDB()
        self.name = name
        self.max_permits = value
        self.ttl = ttl
        self.poll_interval = poll_interval
        self.id = str(uuid.uuid4())
        self.assigned_slot = None

    def acquire(self):
        """Blocks until ownership is strictly verified."""
        while True:
            # 1. Clean up stale/crashed entries
            self.db.cleanup_stale(self.name, self.ttl)
            
            # 2. Try slots 1 through X
            for slot in range(1, self.max_permits + 1):
                # Try to claim the slot
                if self.db.try_claim_slot(self.name, slot, self.id):
                    # 3. VERIFY: Did we actually win the slot?
                    # This stops the race condition if two 'INSERTs' somehow bypassed the check
                    if self.db.verify_ownership(self.name, slot, self.id):
                        self.assigned_slot = slot
                        # print(f"[{self.id[:8]}] Permit acquired.")
                        # print(f"Time: {time.time()}")
                        return True
                    else:
                        # We thought we got it, but we didn't. Continue to next slot.
                        pass
            print(f"No slots were successfully claimed and verified, waiting for {self.poll_interval} seconds.")
            # 4. If no slots were successfully claimed and verified, wait.
            time.sleep(self.poll_interval)

    def heartbeat(self):
        if self.assigned_slot:
            self.db.update_heartbeat(self.name, self.assigned_slot, self.id)

    def release(self):
        if self.assigned_slot:
            self.db.release_slot(self.name, self.assigned_slot, self.id)
            # print(f"[{self.id[:8]}] Permit released.")
            self.assigned_slot = None

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()
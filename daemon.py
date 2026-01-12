# orbit/daemon.py
import signal
import sys
import logging
from datetime import timedelta
from src.messages.query import QueryMessage
from src.orchestrator import OrchestratorAgent
from thespian.actors import ActorSystem, Actor, WakeupMessage

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('orbit.daemon')

class SystemGuardian(Actor):
    """Top-level actor that monitors system health."""
    
    def receiveMessage(self, msg, sender):
        if msg == 'init':
            self.wakeupAfter(timedelta(seconds=30))
            logger.info("SystemGuardian initialized")
        elif isinstance(msg, WakeupMessage):
            logger.debug("System heartbeat")
            self.wakeupAfter(timedelta(seconds=30))

class Daemon:
    def __init__(self):
        self.asys = None
    def ask_orchestrator(self, query: str, timeout: float = 500000.0) -> str:
        if not self.asys:
            raise RuntimeError("ActorSystem not initialized")
        orchestrator_agent_address = self.asys.createActor(OrchestratorAgent,globalName='orchestrator_agent')
        response = self.asys.ask(orchestrator_agent_address, query, timeout=timeout)
        return response
    
    def run_daemon(self,is_leader=True, leader_address=None, admin_port=1900):
        capabilities = {'Admin Port': admin_port}
        
        if not is_leader and leader_address:
            host, port = leader_address.split(':')
            capabilities['Convention Address.IPv4'] = (host, int(port))
        
        self.asys = ActorSystem('multiprocTCPBase', capabilities)
        
        # Create system guardian
        guardian = self.asys.createActor(SystemGuardian, globalName='system_guardian')
        self.asys.tell(guardian, 'init')
        self.orchestrator_agent_address = self.asys.createActor(OrchestratorAgent,globalName='orchestrator_agent')
        logger.info(f"ORBIT ActorSystem started (leader={is_leader}, port={admin_port})")
        
        def shutdown(signum, frame):
            logger.info("Received shutdown signal")
            self.asys.shutdown()
            sys.exit(0)
        
        signal.signal(signal.SIGTERM, shutdown)
        signal.signal(signal.SIGINT, shutdown)
        
        # Block forever
        while True:
            user_query = input("Enter your query: ")
            wrapped_query = QueryMessage(user_query)
            response = daemon.ask_orchestrator(wrapped_query)
            print(f"Response: {response}")

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--leader', action='store_true', default=True)
    parser.add_argument('--leader-address', type=str, default=None)
    parser.add_argument('--port', type=int, default=1900)
    args = parser.parse_args()
    
    daemon = Daemon()
    daemon.run_daemon(
        is_leader=args.leader_address is None,
        leader_address=args.leader_address,
        admin_port=args.port
    )
    

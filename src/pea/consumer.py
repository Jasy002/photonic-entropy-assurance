"""Mock downstream consumer. Not a quantum processor."""
class MockQuantumWorkflowConsumer:
    def submit(self, payload: bytes, job_id: str):
        return {
            "consumer": "MOCK_QUANTUM_WORKFLOW",
            "job_id": job_id,
            "received_bytes": len(payload),
            "status": "SUBMITTED",
        }

from qiskit_ibm_runtime import QiskitRuntimeService

service = QiskitRuntimeService()

backends = service.backends()

print("Real quantum computers:")
for backend in backends:
    status = backend.status()
    print(f"{backend.name} has {status.pending_jobs} queues with {backend.num_qubits} qubits")

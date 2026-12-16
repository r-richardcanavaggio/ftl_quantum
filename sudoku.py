from argparse import ArgumentParser

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.primitives import SamplerV2
from qiskit_ibm_runtime import QiskitRuntimeService, Sampler

def parse_args():
    parser = ArgumentParser()
    parser.add_argument("-q", "--qpu", action="store_true", help="Run on an IBM Quantum QPU instead of a local simulator.")
    return parser.parse_args()

def build_circuit() -> QuantumCircuit:
    oracle = QuantumCircuit(3, name="Z_f")
    
    oracle.h(2)
    oracle.ccx(0, 1, 2)
    oracle.h(2)
    oracleGate = oracle.to_gate(label="Z_f")
    
    diffuser = QuantumCircuit(3, name="Z_or")
    diffuser.h(range(3))
    diffuser.x(range(3))
    diffuser.ccz(0, 1, 2)
    diffuser.x(range(3))
    diffuser.h(range(3))
    diffuserGate = diffuser.to_gate(label="Diffuser")
    
    grover = QuantumCircuit(3, name="grover")
    grover.h(range(3))
    
    for i in range(1):
        grover.compose(oracleGate, qubits=range(3), inplace=True)
        grover.compose(diffuserGate, qubits=range(3), inplace=True)
    
    grover.measure_all()
    return grover

def get_backend(use_qpu: bool):
    if use_qpu:
        service = QiskitRuntimeService()
        backend = service.least_busy()
        print(f"Using QPU backend: {backend.name}")
        return backend
    else:
        print(f"Using local AerSimulator")
        return AerSimulator()

def run_experiment(qc: QuantumCircuit, backend, shots: int) -> dict[str, int]:
    transpiled = transpile(qc, backend)

    job = sampler.run([transpiled], shots=1000)
    result = job.result()
    counts = result[0].data['meas'].get_counts()

plot_distribution(counts)
plt.savefig("ex06/result_real.png")


def main():
    

if __name__ == "__main__":
    main()
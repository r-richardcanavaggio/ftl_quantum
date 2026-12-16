import argparse

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import QuantumRegister, AncillaRegister
from qiskit.visualization.counts_visualization import plot_distribution
from qiskit_aer import AerSimulator
from qiskit_aer.primitives import SamplerV2
from qiskit_ibm_runtime import QiskitRuntimeService, Sampler
from qiskit.quantum_info import DensityMatrix
from qiskit.visualization import plot_bloch_multivector

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("-q", "--qpu", action="store_true", help="Run on an IBM Quantum QPU instead of a local simulator.")
    parser.add_argument("-N", "--no_launch", action="store_true", help="Doesn't run the script in either simulator or QPU")
    return parser.parse_args()

def build_oracle():
    n_qubits = 10
    control = QuantumRegister(n_qubits - 1, "control")
    work = AncillaRegister(n_qubits - 2, "work")
    target = QuantumRegister(1, "target")

    oracle = QuantumCircuit(control, work, target, name="Z_f")

    oracle.h(9)

    oracle.ccx(control[0], control[1], work[0])
    for i in range(2, n_qubits - 1):
        oracle.ccx(control[i], work[i - 2], work[i - 1])
    oracle.cx(work[n_qubits - 3], target[0])

    for i in reversed(range(2, n_qubits - 1)):
        oracle.ccx(control[i], work[i - 2], work[i - 1])
    oracle.ccx(control[0], control[1], work[0])

    oracle.h(9)

    # oracleGate = oracle.to_gate(label="Z_f")

    return oracle

def build_diffuser(size):
    diffuser = QuantumCircuit(size, name="Z_or")
    diffuser.h(range(size))
    diffuser.x(range(size))
    diffuser.cz(0, 1)
    diffuser.x(range(size))
    diffuser.h(range(size))

    diffuserGate = diffuser.to_gate(label="Diffuser")
    return diffuserGate

def build_grover_circuit() -> QuantumCircuit:
    oracle = build_oracle()
    size = oracle.num_qubits - oracle.num_ancillas
    diffuser = build_diffuser(size)
    grover = QuantumCircuit(size, size, name="grover")
    grover.h(range(size))

    for i in range(1):
        grover.compose(oracle, qubits=range(size), inplace=True)
        grover.compose(diffuser, qubits=range(size), inplace=True)

    grover.measure(range(10), range(10))
    return grover

def get_backend(use_qpu: bool):
    if (use_qpu):
        service = QiskitRuntimeService()
        backend = service.least_busy()
        print(f"Using QPU Backend: {backend.name}")
        return backend, Sampler(mode=backend)
    else:
        print(f"Using local AerSimulator")
        return AerSimulator(), SamplerV2()

def run_experiment(qc: QuantumCircuit, backend, num_shots: int) -> dict[str, int]:
    transpiled = transpile(qc, backend[0])

    sampler = backend[1]
    job = sampler.run([transpiled], shots=num_shots)
    result = job.result()
    return result[0].data['meas'].get_counts()

def save_figs(qc, results):
    plot_distribution(results)
    plt.savefig("grover_results.png")
    plt.close()

def main():
    parser = parse_args()
    qc = build_grover_circuit()
    qc.draw("mpl")
    plt.savefig("grover.png")
    plt.close()
    if not parser.no_launch:
        backend = get_backend(parser.qpu)
        result = run_experiment(qc, backend, 1000)
        save_figs(qc, result)

if __name__ == "__main__":
    main()

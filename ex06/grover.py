from argparse import ArgumentParser, Namespace
import logging
import math

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile, QuantumRegister
from qiskit.circuit import AncillaRegister, ClassicalRegister, QuantumRegister, Gate
from qiskit.circuit.library import CCZGate, CZGate, ZGate
from qiskit.circuit.exceptions import CircuitError
from qiskit.exceptions import QiskitError
from qiskit.visualization.counts_visualization import plot_distribution
from qiskit_aer import AerSimulator
from qiskit_aer.primitives import SamplerV2
from qiskit_ibm_runtime import QiskitRuntimeService, Sampler
from qiskit.providers import BackendV2
import numpy as np
from typing import Any

logger = logging.getLogger(__name__)

def parse_args() -> Namespace:
    parser: ArgumentParser = ArgumentParser()
    parser.add_argument(
        "-q",
        "--qpu",
        action="store_true",
        help="Run on an IBM Quantum QPU instead of a local simulator.",
    )
    parser.add_argument(
        "-N",
        "--no_launch",
        action="store_true",
        help="Doesn't run the script in either simulator or QPU",
    )
    parser.add_argument(
        "-p",
        "--print",
        action="store_true",
        help="Print Quantum Circuits images"
    )
    return parser.parse_args()


def build_generalized_toffoli(search_qb: int) -> Gate:
    if search_qb < 4:
        raise CircuitError("Generalized Toffoli Gate creation requires at least 4 qubits")

    control: QuantumRegister = QuantumRegister(search_qb - 1, "control")
    target: QuantumRegister = QuantumRegister(1, "target")
    work: AncillaRegister = AncillaRegister(search_qb - 2, "work")
    g_toffoli = QuantumCircuit(control, target, work, name="Toffoli Gate")

    g_toffoli.ccx(control[0], control[1], work[0])
    for i in range(2, search_qb - 1):
        g_toffoli.ccx(control[i], work[i - 2], work[i - 1])

    g_toffoli.cz(work[search_qb - 3], target[0])

    for i in reversed(range(2, search_qb - 1)):
        g_toffoli.ccx(control[i], work[i - 2], work[i - 1])
    g_toffoli.ccx(control[0], control[1], work[0])

    g_toffoli.draw("mpl")
    plt.savefig("generalized_toffoli.png")
    plt.close()
    return g_toffoli.to_gate(label="Toffoli")


def build_oracle() -> QuantumCircuit:
    search: QuantumRegister = QuantumRegister(1, name="search")
    oracle: QuantumCircuit = QuantumCircuit(search, name="Oracle")

    oracle.h(0)
    # oracle.ccx(0, 1, 2)
    # oracle.cx(0, 1)
    oracle.x(0)
    oracle.h(0)

    return oracle


def build_diffuser(search_qb: int) -> Gate:
    total_qb: int = search_qb

    match search_qb:
        case 1:
            toffoli: Gate = ZGate()
        case 2:
            toffoli: Gate = CZGate()
        case 3:
            toffoli: Gate = CCZGate()
        case _:
            toffoli = build_generalized_toffoli(search_qb)
            total_qb = 2  * search_qb - 2

    diffuser = QuantumCircuit(total_qb, name="Z_or")
    diffuser.h(range(search_qb))
    diffuser.x(range(search_qb))
    diffuser.compose(toffoli, qubits=range(total_qb), inplace=True)
    diffuser.x(range(search_qb))
    diffuser.h(range(search_qb))

    diffuserGate = diffuser.to_gate(label="Diffuser")
    return diffuserGate


def build_grover_circuit() -> QuantumCircuit:
    try:
        oracle = build_oracle()

        search_qb = oracle.num_qubits - oracle.num_ancillas
        diffuser = build_diffuser(search_qb)

        total_qb = max(oracle.num_qubits, diffuser.num_qubits)

        grover = QuantumCircuit(
            QuantumRegister(total_qb, name="q"), 
            ClassicalRegister(search_qb, name="result"),
            name="grover"
        )

        grover.h(range(search_qb))

        k = int(np.pi / 4 * math.sqrt(pow(2, search_qb)))
        for _ in range(k):
            grover.compose(oracle, qubits=range(oracle.num_qubits), inplace=True)
            grover.compose(diffuser, qubits=range(diffuser.num_qubits), inplace=True)

        grover.measure(range(search_qb), range(search_qb))
        return grover
    except CircuitError as exc:
        logger.error("Invalid circuit construction: %s", exc)


def get_backend(use_qpu: bool) -> tuple[BackendV2, SamplerV2]:
    if use_qpu:
        service = QiskitRuntimeService()
        backend = service.backend("ibm_kingston")
        print(f"Using QPU Backend: {backend.name}")
        return backend, Sampler(mode=backend)
    else:
        print("Using local AerSimulator")
        return AerSimulator(), SamplerV2()


def run_experiment(qc: QuantumCircuit, run_obj: tuple[BackendV2, SamplerV2], num_shots: int) -> Any:
    transpiled = transpile(qc, run_obj[0])

    print(transpiled.depth(lambda instr: len(instr.qubits) > 1))
    sampler = run_obj[1]
    job = sampler.run([transpiled], shots=num_shots)
    result = job.result()
    name = [r.name for r in qc.cregs]
    return result[0].data[name[0]].get_counts()


def save_figs(results: Any) -> None:
    plot_distribution(results, number_to_keep=5)
    plt.savefig("grover_results.png")
    plt.close()


def main() -> None:
    parser = parse_args()
    qc = build_grover_circuit()
    qc.draw("mpl")
    plt.savefig("grover.png")
    plt.close()
    if not parser.no_launch:
        backend = get_backend(parser.qpu)
        result = run_experiment(qc, backend, 1000)
        save_figs(result)


if __name__ == "__main__":
    main()

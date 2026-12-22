import logging
import math
import sys
from argparse import ArgumentParser, Namespace
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import AncillaRegister, ClassicalRegister, Gate, QuantumRegister
from qiskit.circuit.exceptions import CircuitError
from qiskit.circuit.library import CCZGate, CZGate, ZGate
from qiskit.exceptions import QiskitError
from qiskit.providers import BackendV2
from qiskit.visualization.counts_visualization import plot_distribution
from qiskit_aer import AerSimulator
from qiskit_aer.primitives import SamplerV2
from qiskit_ibm_runtime import QiskitRuntimeService, Sampler

logger = logging.getLogger(__name__)
OUT_DIR = Path(__file__).parent / "output"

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


def save_circuit(qc: QuantumCircuit, filename: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    qc.draw("mpl")
    plt.savefig(OUT_DIR / filename)
    plt.close()


def save_figs(results: Any, filename: str = "grover_results.png") -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    plot_distribution(results, number_to_keep=5)
    plt.savefig(OUT_DIR / filename)
    plt.close()


def build_generalized_toffoli(search_qb: int, save_schema: bool = False) -> QuantumCircuit:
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

    if save_schema:
        save_circuit(g_toffoli, "generalized_toffoli.png")
    return g_toffoli


def build_oracle() -> tuple[QuantumCircuit, int]:
    search: QuantumRegister = QuantumRegister(3, name="search")
    oracle: QuantumCircuit = QuantumCircuit(search, name="Oracle")

    oracle.h(2)
    oracle.ccx(0, 1, 2)
    oracle.h(2)
    
    num_solutions = 1
    return oracle, num_solutions


def build_diffuser(search_qb: int, save_schema: bool = False) -> Gate:
    total_qb: int = search_qb
    toffoli: Gate | QuantumCircuit

    match search_qb:
        case 1:
            toffoli = ZGate()
        case 2:
            toffoli = CZGate()
        case 3:
            toffoli = CCZGate()
        case _:
            toffoli = build_generalized_toffoli(search_qb, save_schema=save_schema)
            total_qb = 2 * search_qb - 2

    diffuser = QuantumCircuit(total_qb, name="Z_or")
    diffuser.h(range(search_qb))
    diffuser.x(range(search_qb))
    diffuser.compose(toffoli, qubits=range(total_qb), inplace=True)
    diffuser.x(range(search_qb))
    diffuser.h(range(search_qb))

    diffuserGate = diffuser.to_gate(label="Diffuser")
    return diffuserGate


def build_grover_circuit(save_schema: bool = False) -> QuantumCircuit:
    oracle, num_solutions = build_oracle()

    search_qb = oracle.num_qubits - oracle.num_ancillas
    num_states = 2 ** search_qb

    diffuser = build_diffuser(search_qb, save_schema=save_schema)

    total_qb = max(oracle.num_qubits, diffuser.num_qubits)

    grover = QuantumCircuit(
        QuantumRegister(total_qb, name="q"), 
        ClassicalRegister(search_qb, name="result"),
        name="grover"
    )

    grover.h(range(search_qb))

    if num_solutions <= 0 or num_solutions >= num_states:
        k = 0
    else:
        k = int(np.pi / 4 * math.sqrt(num_states / num_solutions))

    for _ in range(k):
        grover.compose(oracle, qubits=range(oracle.num_qubits), inplace=True)
        grover.compose(diffuser, qubits=range(diffuser.num_qubits), inplace=True)

    grover.measure(range(search_qb), range(search_qb))
    return grover


def get_backend(use_qpu: bool) -> tuple[BackendV2, Sampler | SamplerV2]:
    if use_qpu:
        service = QiskitRuntimeService()
        backend = service.backend("ibm_kingston")
        print(f"Using QPU Backend: {backend.name}")
        return backend, Sampler(mode=backend)
    else:
        print("Using local AerSimulator")
        return AerSimulator(), SamplerV2()


def run_experiment(qc: QuantumCircuit, run_obj: tuple[BackendV2, Sampler | SamplerV2], num_shots: int) -> Any:
    transpiled = transpile(qc, run_obj[0], optimization_level=3)

    two_qubit_depth = transpiled.depth(lambda instr: len(instr.qubits) > 1)
    print(f"Transpiled 2-qubit gate depth: {two_qubit_depth}")
    sampler = run_obj[1]
    job = sampler.run([transpiled], shots=num_shots)
    result = job.result()
    name = [r.name for r in qc.cregs]
    return result[0].data[name[0]].get_counts()


def main() -> None:
    parser = parse_args()
    try:
        qc = build_grover_circuit(save_schema=parser.print)
        if parser.print:
            save_circuit(qc, "grover.png")
        if not parser.no_launch:
            backend = get_backend(parser.qpu)
            result = run_experiment(qc, backend, 1000)
            filename = "grover_results_qpu.png" if parser.qpu else "grover_results.png"
            save_figs(result, filename)
    except QiskitError as exc:
        logger.error("Qiskit error: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()

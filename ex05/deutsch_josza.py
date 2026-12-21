import logging
import sys
from argparse import ArgumentParser, Namespace
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.circuit import Gate
from qiskit.exceptions import QiskitError
from qiskit.providers import BackendV2
from qiskit.visualization import plot_distribution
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
    parser.add_argument(
        "-o",
        "--oracle",
        type=str,
        default="balanced",
        help="Runs the Deutsch-Josza algorithm with the given oracle."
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


def build_balanced_oracle(save_schema: bool) -> Gate:
    oracle = QuantumCircuit(4)
    oracle.x(range(3))
    oracle.cx(range(3), 3)
    oracle.x(range(3))

    if save_schema:
        save_circuit(oracle, "QC_oracle_balanced.png")
    return oracle.to_gate(label="Balanced")


def build_constant_oracle(save_schema: bool) -> Gate:
    oracle = QuantumCircuit(4)
    oracle.x(3)

    if save_schema:
        save_circuit(oracle, "QC_oracle_constant.png")
    return oracle.to_gate(label="Constant")


def build_deutsch_josza_circuit(oracle_name: str, save_schema: bool = False) -> QuantumCircuit:
    if oracle_name == "constant":
        oracle = build_constant_oracle(save_schema)
    elif oracle_name == "balanced":
        oracle = build_balanced_oracle(save_schema)
    else:
        raise ValueError("Unkown Oracle function name.")

    circ = QuantumCircuit(4, 3)
    circ.h(range(3))
    circ.x(3)
    circ.h(3)

    circ.compose(oracle, qubits=range(4), inplace=True)

    circ.h(range(3))

    circ.measure(range(3), range(3))
    return circ


def get_backend(use_qpu: bool) -> tuple[BackendV2, Sampler | SamplerV2]:
    if use_qpu:
        service = QiskitRuntimeService()
        backend = service.backend("ibm_kingston")
        print(f"Using QPU Backend: {backend.name}")
        return backend, Sampler(mode=backend)
    else:
        print("Using local AerSimulator")
        return AerSimulator(), SamplerV2()


def run_experiment(qc: QuantumCircuit, run_obj: tuple[BackendV2, SamplerV2], num_shots: int) -> Any:
    transpiled = transpile(qc, run_obj[0], optimization_level=3)

    sampler = run_obj[1]
    job = sampler.run([transpiled], shots=num_shots)
    result = job.result()
    name = [r.name for r in qc.cregs]
    return result[0].data[name[0]].get_counts()


def main() -> None:
    parser = parse_args()
    try:
        qc = build_deutsch_josza_circuit(parser.oracle, save_schema=parser.print)
        if parser.print:
            save_circuit(qc, "QC_deutsch_josza.png")
        if not parser.no_launch:
            backend = get_backend(parser.qpu)
            result = run_experiment(qc, backend, 1000)
            filename = "deutsch_josza_results_qpu.png" if parser.qpu else "deutsch_josza_results.png"
            save_figs(result, filename)
    except QiskitError as exc:
        logger.error("Qiskit error: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
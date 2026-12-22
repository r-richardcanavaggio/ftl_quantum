from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.visualization import plot_distribution, plot_histogram
from qiskit_aer import AerSimulator
from qiskit_aer.primitives import SamplerV2

OUT_DIR = Path(__file__).parent / "output"

def save_circuit(qc: QuantumCircuit, filename: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    qc.draw("mpl")
    plt.savefig(OUT_DIR / filename, format='svg', dpi=1200)
    plt.close()


def save_figs(results: Any, filename: str = "results.svg") -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    plot_histogram(results, number_to_keep=5)
    plt.savefig(OUT_DIR / filename, format='svg', dpi=1200)
    plt.close()
    plot_distribution(results, number_to_keep=5)
    plt.savefig(OUT_DIR / "results_distrib.svg", format='svg', dpi=1200)
    plt.close()


def build_circuit() -> QuantumCircuit:
    qc = QuantumCircuit(1)

    qc.h(0)
    qc.measure_all()

    save_circuit(qc, "superposition.svg")
    return qc


def main():
    qc = build_circuit()
    transpiled = transpile(qc, AerSimulator())
    job = SamplerV2().run([transpiled], shots=500)
    result = job.result()
    counts = result[0].data['meas'].get_counts()
    save_figs(counts)

if __name__ == "__main__":
    main()
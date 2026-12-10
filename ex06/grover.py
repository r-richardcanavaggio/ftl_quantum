import argparse

import matplotlib.pyplot as plt
import qiskit_aer as aer
from qiskit import QuantumCircuit

parser = argparse.ArgumentParser()
parser.add_argument("-n", "number")
args = parser.parse_args()
n_qubits = args.number

oracle: QuantumCircuit = QuantumCircuit(3, name="oracle")
oracle.h(2)
oracle.ccx(0, 1, 2)
oracle.h(2)

Zor: QuantumCircuit = QuantumCircuit(3, name="Zor")


qc: QuantumCircuit = QuantumCircuit(n_qubits, 1)
qc.h(range(n_qubits))

oracle.draw("mpl")
plt.show()
plt.close()
import argparse

import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.visualization.counts_visualization import plot_distribution
from qiskit_aer import AerSimulator
from qiskit_aer.primitives import SamplerV2

parser = argparse.ArgumentParser()
parser.add_argument("-n", "--number", type=int, default=3)
args = parser.parse_args()
n_qubits = args.number

oracle: QuantumCircuit = QuantumCircuit(3, name="Z_f")

oracle.h(2)
oracle.ccx(0, 1, 2)
oracle.h(2)
oracleGate = oracle.to_gate(label="Z_f")

diffuser: QuantumCircuit = QuantumCircuit(3, name="Z_or")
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

grover.draw("mpl")
plt.savefig("ex06/grover_circuit.png")
plt.close()

sim = AerSimulator()
transpiled = transpile(grover, sim)

sampler = SamplerV2()
job = sampler.run([transpiled], shots=1000)
result = job.result()
counts = result[0].data['meas'].get_counts()

plot_distribution(counts)
plt.savefig("ex06/result.png")
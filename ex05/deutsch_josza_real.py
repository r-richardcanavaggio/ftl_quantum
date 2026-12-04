from qiskit_ibm_runtime import QiskitRuntimeService, Sampler
from qiskit import QuantumCircuit, transpile
from qiskit.visualization import plot_distribution
import matplotlib.pyplot as plt


oracleBalanced = QuantumCircuit(4)
oracleBalanced.x(range(3))
oracleBalanced.cx(range(3), 3)
oracleBalanced.x(range(3))

balancedGate = oracleBalanced.to_gate(label="Balanced")

oracleConstant = QuantumCircuit(4)
oracleConstant.x(3)

constantGate = oracleConstant.to_gate(label="Constant")

circ = QuantumCircuit(4, 3)
circ.h(range(3))
circ.x(3)
circ.h(3)

circ.compose(constantGate, qubits=range(4), inplace=True)

circ.h(range(3))

circ.measure(range(3), range(3))

circ.draw("mpl")
plt.savefig("deutsch_josza_real.png")
plt.close()

service = QiskitRuntimeService()
backend = service.least_busy()

transpiled = transpile(circ, backend)

sampler = SamplerV2(mode=backend)
job = sampler.run([transpiled], shots=500)
result = job.result()
counts = result[0].data['c'].get_counts()

plot_distribution(counts)
plt.show()
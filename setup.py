import os

from dotenv import load_dotenv
from qiskit_ibm_runtime import QiskitRuntimeService

load_dotenv()
api_key = os.getenv("IBM_API_KEY")

QiskitRuntimeService.save_account(
    channel="ibm_quantum_platform",
    token=api_key,
    instance="crn:v1:bluemix:public:quantum-computing:us-east:a/1545592ca2aa46ed9f798c8a077d7162:f34d448c-4c10-4354-a3e6-792524400557::",
    overwrite=True,
)
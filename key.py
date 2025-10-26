import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import Aer  # <-- CORRECTED IMPORT
from typing import List, Tuple

# --- Configuration ---
KEY_LENGTH = 100  # Number of qubits Alice sends (The longer, the clearer the statistics)
SHOTS = 1         # Use 1 shot per qubit for a bit-by-bit measurement result
QBER_THRESHOLD = 0.11 # Standard secure threshold for BB84 (11% max tolerated error)

# --- QKD Core Functions ---

def generate_random_strings(length: int) -> Tuple[np.ndarray, np.ndarray]:
    """Generates a random key (0/1) and a random basis (0/1)."""
    key = np.random.randint(2, size=length)     # 0 or 1 for the bit value
    bases = np.random.randint(2, size=length)   # 0 (Z/Rectilinear) or 1 (X/Diagonal)
    return key, bases

def create_alice_circuits(key: np.ndarray, bases: np.ndarray) -> List[QuantumCircuit]:
    """Alice encodes her key using her random bases (H gate for X-basis)."""
    circuits = []
    for bit, basis in zip(key, bases):
        qc = QuantumCircuit(1, 1) 
        
        # 1. Encode the bit value: X gate for |1>
        if bit == 1:
            qc.x(0)
            
        # 2. Encode the basis: H gate for X-basis
        if basis == 1:
            qc.h(0)
            
        circuits.append(qc)
    return circuits

def simulate_eve_attack(circuits: List[QuantumCircuit], eve_active: bool) -> List[QuantumCircuit]:
    """Eve intercepts, measures in a random basis, and re-sends a new qubit."""
    if not eve_active:
        return circuits
    
    # Eve is active: she adds her random measurement logic to the circuits
    eve_bases = np.random.randint(2, size=KEY_LENGTH) 
    
    for i, qc in enumerate(circuits):
        # 1. Eve randomly chooses a measurement basis (H for X-basis)
        if eve_bases[i] == 1:
            qc.h(0)
        
        # 2. Eve measures (The act of measurement collapses the state).
        qc.measure(0, 0)
        
        # Note: In the simulation, Bob's measurement function will now read the result 
        # of Eve's collapsed state, effectively completing the intercept-resend attack.
        
    return circuits

def get_bob_results(circuits: List[QuantumCircuit], bob_bases: np.ndarray) -> np.ndarray:
    """Bob measures the received qubits using his random bases."""
    
    bob_results = []
    simulator = Aer.get_backend('qasm_simulator')
    
    for i, qc in enumerate(circuits):
        
        # Bob applies his measurement basis operation
        if bob_bases[i] == 1:
            qc.h(0)
        
        # Bob measures. (If Eve was active, her measure is already in the circuit)
        # If Eve was INACTIVE, we need to add Bob's measurement now.
        if not 'measure' in [op[0].name for op in qc.data]:
             qc.measure(0, 0)
        
        # Run on the simulator
        transpiled_qc = transpile(qc, simulator, optimization_level=0) # Use optimization_level=0 for clear simulation
        job = simulator.run(transpiled_qc, shots=SHOTS)
        counts = job.result().get_counts(qc)
        
        # Get the measured bit (the outcome after collapse)
        # The key is the first (and only) bitstring in the counts dictionary
        measured_bit = int(list(counts.keys())[0])
        bob_results.append(measured_bit)
        
    return np.array(bob_results)

def sift_keys(A_bases: np.ndarray, B_bases: np.ndarray, A_key: np.ndarray, B_key: np.ndarray) -> Tuple[np.ndarray, np.ndarray, float]:
    """Alice and Bob publicly compare bases and calculate QBER."""
    sifted_A = []
    sifted_B = []
    
    for i in range(len(A_bases)):
        if A_bases[i] == B_bases[i]:
            sifted_A.append(A_key[i])
            sifted_B.append(B_key[i])
            
    sifted_A = np.array(sifted_A)
    sifted_B = np.array(sifted_B)

    if len(sifted_A) > 0:
        mismatches = np.sum(sifted_A != sifted_B)
        QBER = mismatches / len(sifted_A)
    else:
        QBER = 0.0

    return sifted_A, sifted_B, QBER

# --- Main Demonstration Runner ---

def run_demonstration(eve_active: bool):
    print(f"\n======== SCENARIO: EAVESDROPPER {'ACTIVE (Eve is listening!)' if eve_active else 'INACTIVE (Secure Channel)'} ========")
    
    # 1. Alice's Preparation
    alice_key, alice_bases = generate_random_strings(KEY_LENGTH)
    
    # 2. Transmission (The quantum channel is simulated here)
    alice_circuits = create_alice_circuits(alice_key, alice_bases)
    circuits_after_eve = simulate_eve_attack(alice_circuits, eve_active)

    # 3. Bob's Measurement
    _, bob_bases = generate_random_strings(KEY_LENGTH)
    bob_key_measured = get_bob_results(circuits_after_eve, bob_bases)

    # 4. Basis Sifting & QBER Calculation (The classical post-processing)
    sifted_A, sifted_B, QBER = sift_keys(alice_bases, bob_bases, alice_key, bob_key_measured)

    # --- Output Analysis ---
    print(f"Total Qubits Sent: {KEY_LENGTH}")
    print(f"Qubits Kept (Sifted Key Length): {len(sifted_A)}")
    print(f"Key Mismatches: {np.sum(sifted_A != sifted_B)}")
    print(f"Calculated QBER: {QBER:.4f}")
    
    # Validation Logic (The Alarm)
    if QBER < QBER_THRESHOLD:
        print("\n✅ VALIDATION SUCCESSFUL: QBER is below the 11% threshold.")
        print(f"   Key is considered **SECURE** and can be used for encryption.")
        print(f"   Shared Secret (Sample): {''.join(map(str, sifted_A[:10]))}...")
    else:
        print("\n❌ VALIDATION FAILED: QBER exceeds the 11% threshold!")
        print(f"   **ALARM TRIGGERED**: Eavesdropping attempt detected.")
        print(f"   Key must be **DISCARDED** immediately.")


# --- Run Both Scenarios for Demonstration ---
if __name__ == "__main__":
    run_demonstration(eve_active=False) # Ideal Case
    run_demonstration(eve_active=True)  # Compromised Case
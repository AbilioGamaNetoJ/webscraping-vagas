import time
import random

# Em utils/delays.py

def delay_humano(min_s=3, max_s=7):
    """Delay aleatório que imita comportamento humano."""
    espera = random.uniform(min_s, max_s)
    print(f"[~] Aguardando {espera:.1f}s...")
    time.sleep(espera)

def exponential_backoff(tentativa: int, base=2, max_espera=60):
    """Aumenta o delay exponencialmente após erros (429, 503)."""
    espera = min(base ** tentativa, max_espera)
    jitter = random.uniform(0, 1)  # Ruído extra para não ser previsível
    time.sleep(espera + jitter)
